"""Kod değişince olanlar: bekleyen değişikliği güncel koda uyarlama, paketten dosya seçme, panel dışındaki değişiklikleri görme."""
from studio import *
import hashlib, shutil, uuid
import checks, platform_runtime, project
from project import KIND, MANY, changes, compare, contents, inside, packs, place, prepare, propose, source, text_of, walk, write

digest = lambda raw: hashlib.sha256(raw).hexdigest()
splitting = project.splitting  # Seçilen dosyaları ayrılan paketler
busy = project.busy            # Şu an uyarlanan paketler
adapting = threading.Lock()
tried: set = set()


def decided(key: str) -> bool:
    return any(x.get('ref') == key for x in rows())


def order_of(e: dict) -> dict | None:
    return next((x for x in rows() if x.get('job') == e['job'] and x.get('phase') == 'Sırada'), None)


def merge(old: bytes | None, here: bytes | None, new: bytes | None) -> bytes | None:
    """Aynı dosyada ayrı yerlere dokunan iki değişikliği birleştirir. Aynı yere dokunuyorlarsa None."""
    if here == old:
        return new
    git = shutil.which('git')
    if None in (old, here, new) or any(text_of(x) is None for x in (old, here, new)) or not git:
        return None
    with tempfile.TemporaryDirectory() as tmp:
        names = [Path(tmp) / n for n in ('gercek', 'eski', 'yeni')]
        for f, raw in zip(names, (here, old, new)):
            f.write_bytes(raw)
        r = subprocess.run([git, 'merge-file', '-p', '--quiet', *map(str, names)], stdin=subprocess.DEVNULL, capture_output=True, timeout=30)
    return r.stdout if r.returncode == 0 else None


def put_into(base: Path, name: str, raw: bytes | None) -> None:
    if raw is None:
        (base / 'kod' / name).unlink(missing_ok=True)
    else:
        write(base / 'kod' / name, raw)


def after(e: dict, f: dict) -> bytes | None:
    return (packs() / e['proposal'] / 'sonra' / f['path']).read_bytes() if f['after'] else None


# ---- dosya seçerek onaylama ----
def split(e: dict, names: set, decide) -> None:
    """Seçilen dosyaları ayrı paket yapar, tek başına denetler, sorun yoksa uygular. Kalanlar ayrı öneri olarak bekler."""
    import guard
    try:
        j = order_of(e)
        if not j:
            raise ValueError('İşin kaydı bulunamadı')
        bases = []
        for mine in (True, False):
            base = prepare(e['project'], e['job'], ('secim' if mine else 'kalan') + uuid.uuid4().hex[:6], None)
            for f in contents(e)['files']:
                if (f['path'] in names) == mine:
                    put_into(base, f['path'], after(e, f))
            bases.append(base)
        # Testler dosya üretebilir: denetim ayrı kopyada yapılır, uygulanan yalnızca seçilenlerdir
        trial = prepare(e['project'], e['job'], 'deneme' + uuid.uuid4().hex[:6], None)
        for name, (_, new) in changes(bases[0]).items():
            put_into(trial, name, new)
        seen = checks.check(e['project'], trial, e['job'])
        bad = checks.broken(seen)
        keep = {k: e[k] for k in ('screens',) if e.get(k)}
        mine, others = ({**guard.carry(e, b, 'dosyalar birlikteyken'), **keep} for b in bases)
        why = 'Seçtiğin dosyalar tek başına kontrolden geçmedi, bu yüzden uygulanmadı:\n' + bad if bad else ''
        if not why and (e.get('guard') or {}).get('items') and guard.sensitive(changes(bases[0])):
            why = 'Bu seçim üyelik, sunucu veya kişisel veriye dokunuyor. Güvenlik listesine dosyalar birlikteyken bakılmıştı, bu yüzden kendiliğinden uygulanmadı. İstersen önce başka ajana incelet.'
        if not why and any(x['block'] for x in (mine.get('guard') or {}).get('scan', [])):
            why = 'Seçtiğin dosyalarda güvenlik uyarısı var, bu yüzden kendiliğinden uygulanmadı.'
        slot = e.get('slot', 'ekip')
        with lock:
            if decided(e['proposal']):
                return
            if project.clash(e):
                raise ValueError('Kod bu arada değişti, seçim uygulanmadı')
            first = propose(j, e['who'], bases[0], slot, seen, '\n'.join(x for x in (e.get('warn'), why) if x), e['body'], instead=e, part=True, **mine)
            propose(j, e['who'], bases[1], slot + '-kalan', (), e.get('warn', ''), e['body'], instead=dict(proposal='', title='', job=e['job']), part=True, split=e['proposal'], **others)
            if not why:
                decide(first)
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as err:
        record('Studio', 'Geliştirme', 'Seçilen dosyalar ayrılamadı', str(err)[:300], project=e['project'], split_of=e['proposal'])
    finally:
        splitting.discard(e['proposal'])


# ---- bekleyen değişikliğin önceki sürümüne dönme ----
def step_back(key: str) -> str:
    """Konuşmada sonraki mesajla yenilenmiş bir değişikliği yeniden bekleyen değişiklik yapar. Gerçek kod etkilenmez."""
    import jobs

    def pair():
        items = rows()
        packs_ = {e['proposal']: e for e in items if e.get('pack')}
        e, nexts = packs_.get(key), {r['ref']: r.get('next') for r in items if r.get('ref') and r.get('next')}
        last = key
        while last in nexts:
            last = nexts[last]
        now_ = packs_.get(last)
        if not e or not now_ or last == key or decided(last) or e.get('part') or now_.get('part'):
            raise ValueError('Bu sürüme artık dönülemez')
        j = order_of(now_)
        if not j or any(x['thread'] == j['thread'] for x in jobs.active()):
            raise ValueError('Bu konuşmadaki iş henüz bitmedi.')
        if last in busy or last in splitting:
            raise ValueError('Değişiklik şu an güncelleniyor, birazdan yeniden dene')
        if not project.fresh(e):
            raise ValueError('Kod bu sürümden sonra değişti, artık dönülemez')
        return e, now_, j

    e, now_, j = pair()
    base = prepare(e['project'], j['job'], 'geri' + uuid.uuid4().hex[:6], e)
    with lock:
        if pair()[1]['proposal'] != now_['proposal']:
            raise ValueError('Değişiklik bu arada yenilendi, yeniden dene')
        return propose(
            j, e['who'], base, now_.get('slot', 'ekip'), e.get('checks') or (), e.get('warn', ''), e['body'],
            instead=now_, back=key, **{k: e[k] for k in ('guard', 'screens') if e.get(k)},
        )


# ---- bekleyen değişikliği güncel koda uyarlama ----
def adapt(e: dict) -> bool:
    """Başka bir değişiklik onaylanınca bekleyen paket boşa gitmez. Uyarlanamazsa False."""
    with adapting:
        if decided(e['proposal']):
            return False
        if project.fresh(e):
            return True
        src, j = source(e['project']), order_of(e)
        if not src or not j or project.moved(e, src):
            return False
        state = (e['proposal'], *[project.now(inside(src, f['path'])) for f in contents(e)['files']])
        if state in tried:
            return False  # Aynı durumda bir kez denenir
        if len(tried) > 500:
            tried.clear()
        tried.add(state)
        busy.add(e['proposal'])
        try:
            return blend(e, src, j)
        finally:
            busy.discard(e['proposal'])


def blend(e: dict, src: Path, j: dict) -> bool:
    import guard
    made = {}
    base = prepare(e['project'], e['job'], 'uyar' + uuid.uuid4().hex[:6])  # Bu arada gelen değişiklik ezilmesin diye kopyadan birleştirilir
    for f in contents(e)['files']:
        inside(src, f['path'])
        path = base / 'taban' / f['path']
        here = path.read_bytes() if path.is_file() else None
        old = (packs() / e['proposal'] / 'once' / f['path']).read_bytes() if f['before'] else None
        new = after(e, f)
        if here == new:
            continue  # Bu dosya zaten istenen halde
        made[f['path']] = new if here == old else merge(old, here, new)
        if made[f['path']] is None and here != old:
            return False
    for name, raw in made.items():
        put_into(base, name, raw)
    seen = checks.check(e['project'], base, e['job'])
    bad = checks.broken(seen)
    with lock:
        if decided(e['proposal']):
            return False
        return bool(propose(
            j, e['who'], base, e.get('slot', 'ekip'), seen, '\n'.join(x for x in (e.get('warn'), bad) if x), e['body'],
            instead=e, adapted=True, **guard.carry(e, base, 'kod birleştirilmeden önce'), **{k: e[k] for k in ('screens', 'part') if e.get(k)},
        ))


following: dict[str, bool] = {}  # proje -> bir tur daha gerekiyor mu


def follow(p: str) -> None:
    """Kod değişince projede bekleyen paketler arka planda uyarlanır. Aynı anda tek tur çalışır."""
    with lock:
        if p in following:
            following[p] = True
            return
        following[p] = False
    while True:
        try:
            done = {x['ref'] for x in rows() if x.get('ref')}
            for e in [x for x in rows() if x.get('pack') and x['project'] == p and x['proposal'] not in done]:
                try:
                    adapt(e)
                except (OSError, ValueError, subprocess.SubprocessError) as err:
                    print('Değişiklik uyarlanamadı:', type(err).__name__, err, file=sys.stderr)
        except BaseException:
            with lock:
                following.pop(p, None)
            raise
        with lock:
            if not following[p]:
                del following[p]
                return
            following[p] = False


def follow_later(p: str) -> None:
    threading.Thread(target=safely, args=(follow, p), daemon=True).start()


# ---- panel dışındaki değişiklikler ----
QUIET = 45  # Değişiklik bu kadar saniye durulunca bildirilir
watching = threading.Lock()
moving: dict[str, tuple] = {}
book_of = lambda p: place(p) / 'bilinen.json'
mirror = lambda p: place(p) / 'bilinen'  # Son bilinen halin içeriği: dış değişikliğin farkı buradan çıkar


def mark_of(f: Path) -> list:
    info = f.stat()
    return [info.st_size, info.st_mtime_ns, digest(f.read_bytes())]


def peek(src: Path, n: str, gone=()) -> bytes | None:
    """Klasördeki dosyanın içeriği. Bağlantı izlenmez, taramanın görmediği dosya yok sayılır."""
    if n in gone:
        return None
    try:
        f = inside(src, n)
        return f.read_bytes() if f.is_file() else None
    except ValueError:
        return None


def reflect(p: str, src: Path, names=None, gone=()) -> None:
    """Aynayı gerçek klasöre eşitler. names verilmezse bütün klasör."""
    here = mirror(p)
    if names is None:
        shutil.rmtree(here, ignore_errors=True)
        names = [n for n, _ in walk(src)]
    for n in names:
        try:
            raw = peek(src, n, gone)
            if raw is not None:
                write(here / n, raw)
            else:
                (here / n).unlink(missing_ok=True)
        except OSError as err:
            print('Ayna yazılamadı:', n, type(err).__name__, file=sys.stderr)


def outside(p: str, src: Path, names: list, gone=()):
    """Panel dışındaki değişikliği paket olarak saklar: panel farkını onaylanmış bir değişiklik gibi gösterir."""
    key, files, found, here = uuid.uuid4().hex, [], {}, mirror(p)
    for n in names[:MANY]:
        old = (here / n).read_bytes() if (here / n).is_file() else None
        new = peek(src, n, gone)
        if old == new:
            continue
        d = compare(old, new)
        found[n] = (old, new)
        files.append(dict(path=n, kind=KIND(old, new), before=digest(old) if old is not None else '', after=digest(new) if new is not None else '',
                          add=d['add'], cut=d['cut'], binary=d['binary']))
        for part, raw in (('once', old), ('sonra', new)):
            if raw is not None:
                write(packs() / key / part / n, raw)
    if files:
        write(packs() / key / 'paket.json', json.dumps(dict(files=files), ensure_ascii=False).encode('utf8'))
    return (key if files else ''), files, found


def learn(p: str, src: Path, tree: dict | None = None) -> None:
    """Panelin bildiği son hali yazar: ad -> [boyut, değişme anı, özet]."""
    if tree is None:
        tree = {n: mark_of(f) for n, f in walk(src)}
    place(p).mkdir(parents=True, exist_ok=True)
    platform_runtime.atomic_write(book_of(p), json.dumps(dict(root=str(src), tree=tree), ensure_ascii=False).encode('utf8'))


def recall_book(p: str) -> dict:
    try:
        data = json.loads(book_of(p).read_text('utf8'))
        return data if isinstance(data.get('tree'), dict) else {}
    except (OSError, ValueError, AttributeError):
        return {}


def wrote(p: str, src: Path, names: list) -> None:
    """Onaylanan değişiklik panel dışı sayılmaz."""
    with watching:
        known = recall_book(p)
        if known.get('root') != str(src):
            return
        for n in names:
            if (src / n).is_file():
                known['tree'][n] = mark_of(src / n)
            else:
                known['tree'].pop(n, None)
        learn(p, src, known['tree'])
        reflect(p, src, names)


def glance(p: str) -> list:
    """Gerçek klasörde panelin yapmadığı değişiklikler. Dosyalar duruluncaya kadar beklenir, sonra ekip defterine olay olarak yazılır."""
    src = source(p)
    if not src:
        return []
    with watching:
        before = recall_book(p)
        if before.get('root') != str(src) or not mirror(p).is_dir():  # İlk bakış
            learn(p, src)
            reflect(p, src)
            return []
        tree = before['tree']
        now = {n: (f.stat().st_size, f.stat().st_mtime_ns) for n, f in walk(src)}
        odd = {n: now.get(n) for n in {*tree, *now} if tuple((tree.get(n) or [None, None])[:2]) != now.get(n, (None, None))}
        if not odd:
            moving.pop(p, None)
            return []
        if not now:
            return []  # Klasör geçici olarak okunamıyor
        if moving.get(p, (None, 0))[0] != odd:
            moving[p] = (odd, time.monotonic())
            return []
        if time.monotonic() - moving[p][1] < QUIET:
            return []
        moving.pop(p, None)
        real = []
        for n in sorted(odd):
            if odd[n] is None:
                tree.pop(n)
                real.append(n)
                continue
            new, old = mark_of(src / n), tree.get(n)
            tree[n] = new
            if not old or old[2] != new[2]:
                real.append(n)  # Yalnızca tarihi değişen dosya sayılmaz
        gone = {n for n in odd if odd[n] is None}
        key, files, found = outside(p, src, real, gone) if real else ('', [], {})
        learn(p, src, tree)
        reflect(p, src, real, gone)
    if real:
        import guard, ledger
        parts = [{k: f[k] for k in ('path', 'kind', 'add', 'cut')} for f in files]
        record('Studio', 'Defter', p + ' · Panel dışında değişiklik', ', '.join(real[:12]) + (f' ve {len(real) - 12} dosya daha' if len(real) > 12 else ''),
               project=p, entry='olay', files=real[:40], **(dict(change=key, parts=parts) if key else {}))
        for x in [x for x in guard.scan(found) if x['block']][:4]:
            ledger.add(p, 'Studio', 'bulgu', f"{x['file']}:{x['line']} · {x['what']} (panel dışında yapılan değişiklikte)", level='önemli')
        safely(ledger.publish, p)
        follow_later(p)
    return real


def watch() -> None:
    import jobs
    while True:
        time.sleep(15)
        for p in jobs.projects():
            try:
                glance(p)
            except Exception as err:
                print('Kod klasörüne bakılamadı:', type(err).__name__, err, file=sys.stderr)
