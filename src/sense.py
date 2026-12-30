"""Anlamına göre arama ve günlük yedek. Dil modeli bu bilgisayarda ayrı bir süreçte çalışır (llama.cpp), vektörler yerel SQLite dosyasında durur.
Aynı metin bir kez işlenir. Arama yalnızca çağıranın verdiği kayıtların içinde yapılır. Model kurulu değilse arama kelimelerle sürer."""
from studio import *
import array, contextlib, hashlib, http.client, math, operator, secrets, socket, sqlite3, zipfile
import kit, platform_runtime, rounds

MODEL = 'nomic-v2-moe-q4-400'  # Model veya parça boyu değişirse ad da değişir, kayıtlar yeniden işlenir
STEP, WIDE, MOST = 330, 400, 120  # Parça aralığı, parça boyu (karakter) ve bir metnin en çok parçası
SIZE = 256   # Vektörün saklanan boyu
IDLE = 600   # Kullanılmayan model bu kadar saniye sonra bellekten çıkar
KEEP = 7     # Saklanan günlük yedek
gate = threading.Lock()
own = dict(p=None, port=0, key='', used=0.0)
_sum = getattr(math, 'sumprod', None) or (lambda a, b: sum(map(operator.mul, a, b)))


def program() -> Path:
    return kit.home() / 'anlam/llama' / ('llama-server.exe' if platform_runtime.IS_WIN else 'llama-server')


def model() -> Path:
    return kit.home() / 'anlam/model.gguf'


def ready() -> bool:
    return program().is_file() and model().is_file()


def key(text: str) -> str:
    return hashlib.sha256(text.encode('utf8', 'replace')).hexdigest()


def pieces(text: str) -> list[str]:
    """İlk parça her zaman var. Yalnızca önceki parçanın sonunu yineleyen kuyruk ayrı parça olmaz."""
    return [text[a:a + WIDE] for a in range(0, max(1, min(len(text) - (WIDE - STEP), STEP * MOST)), STEP)]


def close() -> None:
    p, own['p'] = own['p'], None
    if p:
        platform_runtime.kill_contained(p)
        platform_runtime.release_contained(p)


def ask(method: str, path: str, body=None, limit: float = 60) -> tuple[int, bytes]:
    c = http.client.HTTPConnection('127.0.0.1', own['port'], timeout=limit)
    try:
        c.request(method, path, json.dumps(body) if body is not None else None, {'Content-Type': 'application/json', 'Authorization': 'Bearer ' + own['key']})
        r = c.getresponse()
        return r.status, r.read()
    finally:
        c.close()


def wake() -> None:
    """Modeli yalnızca bu bilgisayardan ve bu açılışın anahtarıyla ulaşılan bir kapıda açar."""
    if own['p'] and own['p'].poll() is None:
        return
    close()
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        own['port'] = s.getsockname()[1]
    own['key'] = secrets.token_hex(16)
    env = {**platform_runtime.isolated_cli_env(), 'LLAMA_API_KEY': own['key']}
    own['p'] = rounds.start([str(program()), '-m', str(model()), '--embeddings', '--pooling', 'mean', '-c', '2048', '-b', '2048', '-ub', '2048',
                             '-np', '1', '-t', '4', '--host', '127.0.0.1', '--port', str(own['port'])],
                            env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    end = time.monotonic() + 90
    while time.monotonic() < end and own['p'].poll() is None:
        with contextlib.suppress(OSError, http.client.HTTPException):
            if ask('GET', '/health', limit=3)[0] == 200:
                return
        time.sleep(.3)
    close()
    raise OSError('Dil modeli açılamadı')


def vectors(texts: list[str], limit: float = 120) -> list[bytes]:
    """Metinlerin uzunluğu 1 olan vektörleri."""
    with gate:
        try:
            wake()
            status, raw = ask('POST', '/v1/embeddings', {'input': texts}, limit)
            if status != 200:
                raise OSError(f'Dil modeli yanıt vermedi ({status})')
            found = sorted(json.loads(raw)['data'], key=lambda x: x['index'])
            if len(found) != len(texts):
                raise OSError('Dil modeli eksik yanıt verdi')
        except (OSError, ValueError, KeyError, TypeError, http.client.HTTPException, rounds.JobError) as err:
            close()
            raise err if isinstance(err, OSError) else OSError('Dil modeli: ' + type(err).__name__)
        own['used'] = time.monotonic()
    out = []
    for x in found:
        v = x['embedding'][:SIZE]
        long = math.sqrt(_sum(v, v)) or 1
        out.append(array.array('f', [n / long for n in v]).tobytes())
    return out


def rest() -> None:
    if own['p'] and time.monotonic() - own['used'] > IDLE:
        with gate:
            close()


@contextlib.contextmanager
def store():
    db = sqlite3.connect(platform_runtime.data_home() / 'anlam.db', timeout=20)
    try:
        db.execute('create table if not exists parca(ozet text, sira int, model text, vektor blob, primary key(ozet, model, sira)) without rowid')
        yield db
        db.commit()
    finally:
        db.close()


def index(texts: dict[str, str], most: int = 32) -> bool:
    """Vektörü olmayan metinlerden bir bölümünü işler, kalmayınca False döndürür. Bir metnin parçaları birlikte yazılır."""
    with store() as db:
        done = {r for r, in db.execute('select distinct ozet from parca where model=?', (MODEL,))}
    pick, count = [], 0
    for ref, text in texts.items():
        if ref in done:
            continue
        part = pieces(text)
        if pick and count + len(part) > most:
            break
        pick.append((ref, part))
        count += len(part)
    if not pick:
        with store() as db:  # Silinen kayıtların ve eski ayarın vektörleri kalmaz
            db.executemany('delete from parca where ozet=? and model=?', [(r, MODEL) for r in done - texts.keys()])
            db.execute('delete from parca where model<>?', (MODEL,))
        return False
    flat = vectors(['search_document: ' + x for _, p in pick for x in p])
    with store() as db:
        at = 0
        for ref, part in pick:
            db.executemany('insert or replace into parca values(?,?,?,?)', [(ref, n, MODEL, flat[at + n]) for n in range(len(part))])
            at += len(part)
    return True


def near(text: str, refs, most: int = 50) -> list[tuple[str, int]]:
    """Verilen kayıtlar içinde anlamca en yakınlar: [(özet, parça)], yakından uzağa."""
    if not refs or not ready():
        return []
    try:
        want = array.array('f', vectors(['search_query: ' + text], 30)[0])
        best = {}
        with store() as db:
            for ref, part, raw in db.execute('select ozet, sira, vektor from parca where model=?', (MODEL,)):
                if ref in refs:
                    close_ = _sum(want, array.array('f', raw))
                    if close_ > best.get(ref, (-2, 0))[0]:
                        best[ref] = (close_, part)
        return [(r, best[r][1]) for r in sorted(best, key=lambda r: -best[r][0])[:most]]
    except (OSError, ValueError, sqlite3.Error) as err:
        print('Anlam araması yapılamadı:', err, file=sys.stderr)
        return []


def material() -> dict[str, str]:
    """Aranabilecek bütün kayıtlar: özet -> metin."""
    import jobs, ledger
    texts = [e['body'] for e in rows() if e.get('phase') in ('Sırada', 'Yanıt', 'Not', 'Sonuç') and len(e['body']) > 30]
    texts += [x['text'] for p in jobs.projects() for x in ledger.book(p).values()]
    return {key(t): t for t in texts}


def backup() -> Path:
    """Konuşma ve kararları günde bir kez yedekler. API anahtarları yedeğe girmez. Yarım kalan yedek eskisinin yerini almaz."""
    spot = platform_runtime.data_home() / 'yedek'
    name = spot / f'{datetime.now():%Y-%m-%d}.zip'
    if name.is_file():
        return name
    spot.mkdir(parents=True, exist_ok=True)
    temp = name.with_suffix('.yarim')
    try:
        with lock:
            log = journal.read_bytes() if journal.is_file() else b''
        if not log:
            return name
        with zipfile.ZipFile(temp, 'w', zipfile.ZIP_DEFLATED) as z:
            z.writestr('history/events.jsonl', log)
            conf = platform_runtime.data_home() / 'config.json'
            if conf.is_file():
                z.write(conf, 'config.json')
        platform_runtime.restrict_permissions(temp)
        os.replace(temp, name)
    finally:
        temp.unlink(missing_ok=True)
    for old in sorted(spot.glob('????-??-??.zip'))[:-KEEP]:
        old.unlink()
    return name


def watch() -> None:
    seen = wait = None
    while True:
        time.sleep(wait or 5)
        wait = None
        try:
            backup()
            if ready() and seen != len(rows()):
                mark = len(rows())
                texts = material()
                while index(texts):
                    time.sleep(.2)
                seen = mark
            rest()
        except Exception as err:
            wait = 120
            print('Anlam dizini yazılamadı:', type(err).__name__, err, file=sys.stderr)
