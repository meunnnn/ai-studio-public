"""Gerçek proje kodu: bağlı klasör, işe özel çalışma kopyası, kontroller ve onaylı değişiklik paketi.
Ajanlar yalnızca kopyada çalışır. Gerçek klasör, kullanıcı Onaylar bölümünde onaylayınca değişir."""
from studio import *
import collections, contextlib, difflib, fnmatch, hashlib, uuid
import config, platform_runtime, rounds

SKIP = {'node_modules', 'build', '.gradle', '.cxx', '.kotlin', '.idea', '.git', '.vs', 'Pods', 'DerivedData', 'dist', 'coverage', '.expo', '.next', '.dart_tool', 'venv', '.venv', '__pycache__', '.claude', '.codex', '.gemini', '.antigravity', '.agents', '.bundle'}
SECRET = ['.env', '.env.*', '*.jks', '*.keystore', '*.p12', '*.pfx', '*.pem', '*.key', '*.mobileprovision', 'google-services.json', 'GoogleService-Info.plist', 'credentials*.json', 'service-account*.json', 'secrets.*', 'id_rsa*', '.npmrc', '.netrc', 'auth.json', 'local.properties']
OPEN = ['debug.keystore', '.env.example']
JUNK = ['*.apk', '*.aab', '*.exe', '*.log', '*.jsbundle', '*.hprof', '*.zip', '*.pyc', '.DS_Store', 'Thumbs.db', 'desktop.ini', '~$*', '*.tmp', 'studio-*.png', 'studio-*.jpeg', 'studio-*.webp', 'istem-*.md']
BIG = 3_000_000
MANY = 80

splitting: set[str] = set()
busy: set[str] = set()


def work_dir() -> Path:
    p = platform_runtime.data_home() / 'calisma'
    p.mkdir(parents=True, exist_ok=True)
    return p


def packs() -> Path:
    p = config.history_dir() / 'degisiklik'
    p.mkdir(parents=True, exist_ok=True)
    return p


def source(p: str) -> Path | None:
    text = config.load().get('project_paths', {}).get(p) or ''
    path = Path(text) if text else None
    return path if path and path.is_dir() else None


def link(p: str, text: str, via: str = '') -> str:
    import jobs
    if p not in jobs.projects():
        raise ValueError('Proje bulunamadı')
    text = str(text or '').strip().strip('"')
    if text:
        text = config.checked_code_path(text)
    with lock:
        config.set_project_code_path(p, text)
        record(
            'Kullanıcı', 'Kontrol',
            p + (' projesine kod klasörü bağlandı: ' + Path(text).name if text else ' projesinin kod klasörü ayrıldı'),
            **({'via': str(via)[:60]} if via else {}),
        )
    return text


def secret(name: str) -> bool:
    low = name.lower()
    return not any(fnmatch.fnmatch(low, x.lower()) for x in OPEN) and any(fnmatch.fnmatch(low, x.lower()) for x in SECRET)


def wanted(name: str) -> bool:
    return not secret(name) and not any(fnmatch.fnmatch(name.lower(), x.lower()) for x in JUNK)


def walk(root: Path):
    todo = [root]
    while todo:
        try:
            items = sorted(os.scandir(todo.pop()), key=lambda e: e.name)
        except PermissionError:
            continue  # macOS gizlilik izni verilmemiş alt klasör
        for item in items:
            p = Path(item.path)
            if platform_runtime.is_link_or_junction(p):
                continue
            if item.is_dir(follow_symlinks=False):
                if item.name not in SKIP:
                    todo.append(p)
            elif wanted(item.name) and item.stat(follow_symlinks=False).st_size <= BIG:
                yield p.relative_to(root).as_posix(), p


digest = lambda raw: hashlib.sha256(raw).hexdigest()


def place(p: str) -> Path:
    slug = re.sub(r'[^a-z0-9]+', '-', p.lower()).strip('-') or 'proje'
    return work_dir() / (slug + '-' + hashlib.sha256(p.encode('utf8')).hexdigest()[:6])


def room(p: str, job: str, slot: str = 'ekip') -> Path:
    return place(p) / job / slot.lower()


def home(p: str, job: str, thread: str, slot: str, after: str = '') -> str:
    """Konuşmanın klasörü: ajan oturumunu sürdürebilsin diye sonraki işler de aynı yolda çalışır. Kullanılamıyorsa işin kendi klasörü."""
    base = room(p, thread, slot)
    try:
        owner = (base / 'is.txt').read_text('utf8') if (base / 'is.txt').is_file() else thread
        if owner == after != '' and (base / 'taban.json').is_file():
            pass  # Kullanıcı araya girdi: yarım kalan düzenlemeler klasörde durur, iş üstünden sürer
        elif owner != job and base.exists():
            if not any(e.get('job') == owner and e.get('phase') == 'Bitti' for e in rows()):
                return job
            shutil.rmtree(base)
        base.mkdir(parents=True, exist_ok=True)
        (base / 'is.txt').write_text(job, 'utf8')
        return thread
    except OSError:
        return job


def write(path: Path, raw: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)


copying = threading.Lock()


def prepare(p: str, job: str, slot: str = 'ekip', start=None) -> Path:
    with copying:
        return lay(p, job, slot, start)


def lay(p: str, job: str, slot: str, start) -> Path:
    src = source(p)
    base = room(p, job, slot)
    if (base / 'taban.json').is_file():
        return base
    if not src:
        raise ValueError(p + ' projesinin kod klasörü bulunamadı')
    if base.exists() and any(x.name != 'is.txt' for x in base.iterdir()):
        mark = (base / 'is.txt').read_bytes() if (base / 'is.txt').is_file() else None
        shutil.rmtree(base)
        if mark:
            write(base / 'is.txt', mark)
    marks = {}
    for name, path in walk(src):
        raw = path.read_bytes()
        marks[name] = digest(raw)
        for part in ('taban', 'kod'):
            write(base / part / name, raw)
            if not platform_runtime.IS_WIN:
                shutil.copymode(path, base / part / name)
    if not marks:
        raise ValueError('Kod klasöründe okunabilir dosya yok')
    write(base / 'kaynak.txt', str(src).encode('utf8'))
    if start and fresh(start):
        for f in contents(start)['files']:
            if f['after']:
                write(base / 'kod' / f['path'], (packs() / start['proposal'] / 'sonra' / f['path']).read_bytes())
            else:
                (base / 'kod' / f['path']).unlink(missing_ok=True)
        write(base / 'onceki.txt', start['proposal'].encode('utf8'))
    write(base / 'taban.json', json.dumps(marks, ensure_ascii=False).encode('utf8'))
    return base


def sweep(closed_jobs: set) -> None:
    w = work_dir()
    if not w.is_dir():
        return
    solid = lambda d: d.is_dir() and not platform_runtime.is_link_or_junction(d)
    for proj in w.iterdir():
        for job in (proj.iterdir() if solid(proj) else []):
            if re.fullmatch('[a-f0-9]{10}', job.name) and job.name in closed_jobs and solid(job) and time.time() - job.stat().st_mtime > 172800:
                shutil.rmtree(job, ignore_errors=True)


def text_of(raw: bytes | None) -> str | None:
    if raw is None:
        return ''
    if b'\0' in raw[:8000]:
        return None
    try:
        return raw.decode('utf8')
    except UnicodeDecodeError:
        return None


def compare(old, new) -> dict:
    a, b = text_of(old), text_of(new)
    if a is None or b is None:
        return dict(binary=True, add=0, cut=0, diff='')
    lines = list(difflib.unified_diff(a.splitlines(), b.splitlines(), lineterm=''))[2:]
    return dict(binary=False, add=sum(l[0] == '+' for l in lines), cut=sum(l[0] == '-' for l in lines), diff='\n'.join(lines) or 'Satır sonu değişikliği')


def keep_form(old: bytes, raw: bytes) -> bytes:
    if b'\0' in raw[:8000] or b'\0' in old[:8000]:
        return raw
    mark = b'\xef\xbb\xbf'
    if raw.startswith(mark) and not old.startswith(mark):
        raw = raw[3:]
    lines, windows = old.count(b'\n'), old.count(b'\r\n')
    if lines and windows in (0, lines):
        raw = raw.replace(b'\r\n', b'\n')
        raw = raw.replace(b'\n', b'\r\n') if windows else raw
    return raw


def changes(base: Path) -> dict:
    marks = json.loads((base / 'taban.json').read_text('utf8'))
    now_files = dict(walk(base / 'kod'))
    out = {}
    for name, path in now_files.items():
        raw = path.read_bytes()
        old = (base / 'taban' / name).read_bytes() if name in marks else None
        if old is not None:
            raw = keep_form(old, raw)
        if raw != old:
            out[name] = (old, raw)
    for name in marks:
        if name not in now_files and not (base / 'kod' / name).exists():
            out[name] = ((base / 'taban' / name).read_bytes(), None)
    return dict(sorted(out.items()))


KIND = lambda old, new: 'yeni' if old is None else ('silindi' if new is None else 'değişti')


def brief(base: Path, limit: int = 9000) -> str:
    out = []
    left = limit
    for name, (old, new) in changes(base).items():
        d = compare(old, new)
        body = d['diff'] if len(d['diff']) <= left else d['diff'][:max(0, left)] + f'\n[AÇIK ATLAMA: farkın kalanı sığmadı, dosyanın son hali klasörde {name} içinde.]'
        out.append(f"--- {name} · {KIND(old, new)} · +{d['add']} −{d['cut']}\n{'(ikili dosya)' if d['binary'] else body}")
        left = max(0, left - len(body))
    return '\n'.join(out)


def plain(txt: str, room_path: str) -> str:
    txt = re.sub(r'\[([^\]\n]+)\]\(file:[^)\s#]*(?:#L(\d+)(?:-L?(\d+))?)?\)',
                 lambda m: m[1] + (f" (satır {m[2]}{'-' + m[3] if m[3] else ''})" if m[2] and not re.search(r'\d$', m[1]) else ''), txt)
    here = Path(room_path)
    return txt.replace(str(here) + '\\', '').replace(here.as_posix() + '/', '').replace(str(here), 'kod klasörü').replace(here.as_posix(), 'kod klasörü')


def tree(base: Path, limit: int = 70) -> str:
    names = [n for n, _ in walk(base / 'kod') if not re.search(r'\.(png|jpe?g|webp|ttf|otf|jar|pbxproj|storyboard)$|(^|/)(package-lock\.json|gradlew(\.bat)?)$', n)]
    names.sort(key=lambda n: (n.count('/'), n))
    return ', '.join(names[:limit]) + (f' … ve {len(names) - limit} dosya daha' if len(names) > limit else '')


def rules(j: dict, base: Path, write_allowed: bool, tools: bool = True, commands: bool = False, listing: bool = True) -> str:
    if not tools:
        return (
            f"Konu {j['code']} uygulamasının gerçek kodu. API ile bağlısın, dosyaları açamaz veya değiştiremezsin. "
            'Elindeki bilgi aşağıdaki dosya listesi ve sana verilen farktır. Görmediğin dosyanın içeriğini uydurma, gerekiyorsa hangi dosyaya bakılması gerektiğini söyle.'
            '\nKlasördeki dosyalar: ' + tree(base)
        )
    txt = f"Bulunduğun klasör {j['code']} uygulamasının gerçek kodunun çalışma kopyası. Görevle ilgili dosyaları araçlarınla oku, tahmin yürütme. Klasörün dışına çıkma."
    if write_allowed:
        txt += ' Görev kod değişikliği istiyorsa dosyaları doğrudan bu klasörde düzenle, istemiyorsa hiçbir dosyayı değiştirme ve yalnızca yanıtla.' + ('' if commands else ' Paket kurma, derleme çalıştırma; tür denetimi, kod kuralları ve testleri panel çalıştırır.') + ' Değişikliklerin kullanıcı onayından sonra gerçek klasöre geçer. Bitince en çok 150 kelimeyle ne yaptığını ve nasıl deneneceğini yaz.'
        import shots
        if shots.package(source(j['project'])):
            txt += shots.RULE
    else:
        txt += ' Dosyaları yalnızca oku, hiçbirini değiştirme.'
    if commands:
        import terminal
        txt += terminal.rule()
    return txt + ('\nKlasördeki dosyalar: ' + tree(base) if listing else '')


def undecided(items, thread: str) -> list:
    done = {e['ref'] for e in items if e.get('ref')}
    mine = {e['job'] for e in items if e.get('thread') == thread and e.get('phase') == 'Sırada'}
    return [e for e in items if e.get('pack') and e['proposal'] not in done and e.get('job') in mine]


def earlier(j: dict, slot: str):
    found = [e for e in undecided(rows(), j['thread']) if e['job'] != j['job']]
    same = [e for e in found if e.get('slot') == slot]
    return (same or (found if len(found) == 1 else [None]))[-1]


def contents(e: dict) -> dict:
    return json.loads((packs() / e['proposal'] / 'paket.json').read_text('utf8'))


def settle(base: Path) -> None:
    mark = base / 'onceki.txt'
    if not mark.is_file():
        return
    key = mark.read_text('utf8')
    if [e['decision'] for e in rows() if e.get('ref') == key] != ['Onayla']:
        return
    marks = json.loads((base / 'taban.json').read_text('utf8'))
    for f in json.loads((packs() / key / 'paket.json').read_text('utf8'))['files']:
        if f['after']:
            raw = (packs() / key / 'sonra' / f['path']).read_bytes()
            write(base / 'taban' / f['path'], raw)
            marks[f['path']] = digest(raw)
        else:
            marks.pop(f['path'], None)
            (base / 'taban' / f['path']).unlink(missing_ok=True)
    write(base / 'taban.json', json.dumps(marks, ensure_ascii=False).encode('utf8'))
    mark.unlink()


def propose(j: dict, who: str, base: Path, slot: str = 'ekip', checks=(), warn: str = '', note: str = '', instead=None, **extra):
    settle(base)
    found = changes(base)
    if not found:
        return None
    if len(found) > MANY:
        raise ValueError(f'{len(found)} dosya değişmiş. Tek seferde en çok {MANY} dosya onaya sunulur')
    key = uuid.uuid4().hex
    files = []
    for name, (old, new) in found.items():
        d = compare(old, new)
        files.append(dict(
            path=name, kind=KIND(old, new),
            before=digest(old) if old is not None else '',
            after=digest(new) if new is not None else '',
            add=d['add'], cut=d['cut'], binary=d['binary'],
        ))
        for part, raw in (('once', old), ('sonra', new)):
            if raw is not None:
                write(packs() / key / part / name, raw)
    if (base / 'kaynak.txt').is_file():
        write(packs() / key / 'kaynak.txt', (base / 'kaynak.txt').read_bytes())
    write(packs() / key / 'paket.json', json.dumps(dict(files=files), ensure_ascii=False).encode('utf8'))
    with lock:
        before = earlier(j, slot)
        state_of = lambda l: {f['path']: f['after'] for f in l}
        if not instead and before and before.get('pack') and state_of(contents(before)['files']) == state_of(files):
            note = before['body']  # Sonraki mesaj dosyaları değiştirmediyse değişikliği anlatan ilk açıklama kalır
        for e in (([instead] if instead['proposal'] else []) if instead else undecided(rows(), j['thread'])):
            if instead or (e['job'] == j['job'] and e.get('slot') == slot) or (before and e['proposal'] == before['proposal']):
                record('Studio', 'Geliştirme', 'Yenilendi · ' + e['title'], project=j['project'], job=e['job'], ref=e['proposal'], decision='Yenilendi', next=key)
        import trail
        tied = [] if instead else trail.links(j, slot, [f['path'] for f in files])
        label = files[0]['path'].split('/')[-1] + (f' ve {len(files) - 1} dosya' if len(files) > 1 else '')
        record(
            who, 'Geliştirme', label + ' · Onay bekliyor', note,
            proposal=key, pack=True, slot=slot, file=label, project=j['project'], job=j['job'],
            files=[{k: f[k] for k in ('path', 'kind', 'add', 'cut')} for f in files],
            checks=list(checks), **({'warn': warn} if warn else {}), **({'links': tied} if tied else {}), **extra,
        )
    import review
    review.status(j['project'])
    return key


def inside(src: Path, name: str) -> Path:
    parts = name.split('/')
    if not name or any(x in ('', '.', '..') or ':' in x or '\\' in x for x in parts) or any(x in SKIP for x in parts[:-1]) or not wanted(parts[-1]):
        raise ValueError('Geçersiz dosya yolu: ' + name)
    path = src.joinpath(*parts)
    spot = src
    for x in parts:
        spot = spot / x
        if platform_runtime.is_link_or_junction(spot):
            raise ValueError('Bağlantı kabul edilmez: ' + name)
    return path


def now(path: Path) -> str:
    return digest(path.read_bytes()) if path.is_file() else ''


def moved(e: dict, src: Path) -> str:
    mark = packs() / e['proposal'] / 'kaynak.txt'
    old = mark.read_text('utf8') if mark.is_file() else ''
    return old if old and os.path.normcase(old) != os.path.normcase(str(src)) else ''


def clash(e: dict, undo: bool = False) -> list[str]:
    src = source(e['project'])
    if not src:
        raise ValueError('Kod klasörü bulunamadı')
    if not undo and (old := moved(e, src)):
        raise ValueError(f'Bu değişiklik {old} klasörü için hazırlandı. Önce o klasörü projeye bağla')
    return [f['path'] for f in contents(e)['files'] if now(inside(src, f['path'])) != f['after' if undo else 'before']]


def fresh(e: dict) -> bool:
    try:
        return not clash(e)
    except (OSError, ValueError):
        return False


def put(path: Path, raw: bytes | None, src: Path) -> None:
    import review
    if raw is not None:
        path.parent.mkdir(parents=True, exist_ok=True)
        return review.replace(path, raw)
    path.unlink(missing_ok=True)
    for up in path.parents:
        if up == src or not up.is_relative_to(src) or any(up.iterdir()):
            break
        up.rmdir()


def apply(e: dict, undo: bool = False) -> None:
    bad = clash(e, undo)
    if bad:
        raise ValueError('Çakışma: ' + ', '.join(bad[:4]) + (' bu paketten sonra değişti.' if not undo else ' onaydan sonra değişti, geri alınamaz.'))
    src = source(e['project'])
    part = 'once' if undo else 'sonra'
    give, held = ('before', 'after') if undo else ('after', 'before')
    plan = []
    mark = packs() / e['proposal'] / 'klasor.txt'
    if undo and mark.is_file() and (old := Path(mark.read_text('utf8'))).is_dir() and old != src:
        raise ValueError(f'Bu paket {old} klasörüne uygulanmıştı.')
    for f in contents(e)['files']:
        raw = (packs() / e['proposal'] / part / f['path']).read_bytes() if f[give] else None
        if raw is not None and digest(raw) != f[give]:
            raise ValueError('Paket dosyası bozulmuş: ' + f['path'])
        plan.append((inside(src, f['path']), raw, f[held]))
    if not undo:
        write(mark, str(src).encode('utf8'))
    done = []
    try:
        for path, raw, want in plan:
            old = path.read_bytes() if path.is_file() else None
            if (digest(old) if old is not None else '') != want:
                raise OSError('Çakışma')
            done.append((path, old))
            put(path, raw, src)
    except OSError as err:
        for path, old in reversed(done):
            with contextlib.suppress(OSError):
                put(path, old, src)
        raise ValueError('Dosya yazılamadı, yapılanlar geri alındı: ' + ('bir dosya bu sırada değişti' if str(err) == 'Çakışma' else type(err).__name__))
    import drift
    safely(drift.wrote, e['project'], src, [path.relative_to(src).as_posix() for path, *_ in plan])


def view(e: dict) -> list[dict]:
    out = []
    if e.get('change'):
        e = {**e, 'proposal': e['change']}
    for f in contents(e)['files']:
        read_part = lambda part: (packs() / e['proposal'] / part / f['path']).read_bytes()
        d = compare(read_part('once') if f['before'] else None, read_part('sonra') if f['after'] else None)
        out.append(dict(
            path=f['path'],
            kind=f['kind'],
            **{**d, 'diff': d['diff'] if len(d['diff']) <= 200000 else d['diff'][:200000] + '\n[Fark çok uzun]'},
        ))
    return out
