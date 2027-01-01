"""Panelin kendi kontrolleri: tür denetimi, kod kuralları ve testler. Yalnızca değişikliğin getirdiği hatalar yeni sayılır.
Projede kurulu araçlar kullanılır; proje kodunu çalıştıranlar Codex'in korumalı alanında açılır. Kota harcamaz."""
from studio import *
import collections, contextlib, hashlib, shutil
import platform_runtime, project, rounds

digest = lambda raw: hashlib.sha256(raw).hexdigest()


def locked(src: Path) -> str:
    for name in ('package-lock.json', 'yarn.lock', 'pnpm-lock.yaml', 'package.json'):
        if (src / name).is_file():
            return digest((src / name).read_bytes())
    return ''


gate = threading.Condition()
readers = 0  # Kontroller paketleri okurken klasör yenilenmez


@contextlib.contextmanager
def reading():
    global readers
    with gate:
        readers += 1
    try:
        yield
    finally:
        with gate:
            readers -= 1
            gate.notify_all()


def modules(p: str) -> Path | None:
    """Kurulu paketlerin kopyası. Ajanın yazabildiği klasörün dışında, gerçek klasöre bağlantısız durur."""
    src = project.source(p)
    if not src or not (src / 'node_modules').is_dir():
        return None
    spot, mark = project.place(p) / 'node_modules', project.place(p) / 'paketler.txt'
    with gate:
        want = locked(src)
        if spot.is_dir() and mark.is_file() and mark.read_text('utf8') == want:
            return spot
        while readers:
            gate.wait()
        project.place(p).mkdir(parents=True, exist_ok=True)
        mark.unlink(missing_ok=True)
        quiet = dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=900)
        if platform_runtime.IS_WIN:
            r = subprocess.run(['robocopy', str(src / 'node_modules'), str(spot), '/MIR', '/MT:16', '/XJ', '/R:1', '/W:1', '/NFL', '/NDL', '/NP', '/NJH', '/NJS'], **quiet)
            if r.returncode >= 8:
                raise OSError('Paketler kopyalanamadı')
        else:
            shutil.rmtree(spot, ignore_errors=True)
            # APFS'te -c kopyayı anında ve yer harcamadan alır
            if not platform_runtime.IS_MAC or subprocess.run(['cp', '-cR', str(src / 'node_modules'), str(spot)], **quiet).returncode:
                shutil.rmtree(spot, ignore_errors=True)
                shutil.copytree(src / 'node_modules', spot, symlinks=True)
        mark.write_text(want, 'utf8')
    return spot


def clean(text: str) -> str:
    lines = [x.strip() for x in re.sub(r'\x1b\[[\d;]*m', '', text).splitlines()]
    plain = [x for x in lines if x and '●' not in x]
    return next((x for x in plain if re.search(r'Error|Expected|failed|bulunamadı', x)), plain[0] if plain else '')[:260]


def tsc(out: str) -> list:
    return [(f'{f} {code} {msg}', f'{f}:{line} {msg}') for f, line, code, msg in re.findall(r'(?m)^(.+?)\((\d+),\d+\): error (TS\d+): (.*)$', out)]


def eslint(out: str) -> list:
    found = []
    for f in json.loads(out[out.index('['):]):
        name = Path(f['filePath']).name
        found += [(f"{name} {m.get('ruleId')} {m['message']}", f"{name}:{m.get('line', 0)} {m['message']}") for m in f['messages'] if m.get('severity') == 2]
    return found


NO_TESTS = 'test yok'  # Araç kurulu ama çalışacak test yok: geçti sayılmaz
WAIT = {'Tür denetimi': 150, 'Kod kuralları': 150, 'Testler': 400}  # saniye
STUCK = 'süre doldu'  # Bitmeyen araç: testler geçmiş olsa da süreç kapanmadıysa geçti sayılmaz


def jest(out: str) -> list | str:
    found = []
    if 'No tests found' in out:
        return NO_TESTS
    said_ = json.loads(out[out.index('{'):])
    if not said_['testResults']:
        return NO_TESTS
    for f in said_['testResults']:
        name = Path(f['name']).name
        bad = [a for a in f.get('assertionResults', []) if a.get('status') == 'failed']
        for a in bad:
            found.append((f"{name} {a['fullName']}", f"{name} · {a['fullName']}: {clean((a.get('failureMessages') or [''])[0])}"))
        if f.get('status') == 'failed' and not bad:
            said = clean(f.get('message', ''))
            found.append((name + ' açılmadı ' + said[:90], f'{name} açılmadı: {said}'))
    return found


TOOLS = [
    ('Tür denetimi', 'typescript/bin/tsc', ['--noEmit', '--pretty', 'false', '-p', '.'], tsc, lambda k: (k / 'tsconfig.json').is_file()),
    ('Kod kuralları', 'eslint/bin/eslint.js', ['.', '--quiet', '-f', 'json'], eslint, lambda k: any(k.glob('.eslintrc*')) or any(k.glob('eslint.config.*'))),
    ('Testler', 'jest/bin/jest.js', ['--ci', '--json', '--passWithNoTests', '--testTimeout=30000'], jest, lambda k: True),
]


def shield() -> list[str]:
    """Komutu yalnızca bulunduğu klasöre yazabilecek biçimde açan önek. Codex yoksa boş."""
    import config, jobs
    codex = platform_runtime.find_cli('Codex', config.load()['providers']['Codex'].get('cli_path') or '')
    return [codex, 'sandbox', '-c', 'sandbox_mode="workspace-write"', *jobs.codex_windows_sandbox(), '--'] if codex else []


def node() -> str:
    platform_runtime.ensure_search_path()
    return shutil.which('node') or ''


def probe(where: Path, spot: Path, job: str = '') -> dict:
    """Kontrolleri aynı anda çalıştırır: ad -> bulunan hatalar, çalışmadıysa None, bitmediyse STUCK."""
    program, guard = node(), shield()
    if not program:
        return {}
    result = {}

    def one(name, file, args, parse, fits):
        # Kod kuralları ve testler projenin kendi kodunu çalıştırır: koruma yoksa açılmaz. Tür denetimi yalnızca okur.
        if not (spot / file).is_file() or not fits(where) or not guard and name != 'Tür denetimi':
            return
        result[name] = None
        try:
            p = rounds.start([*guard, program, str(spot / file), *args], cwd=where, stdin=subprocess.DEVNULL,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding='utf8', errors='replace')
            rounds.track(job, p)
            try:
                out, _ = p.communicate(timeout=WAIT[name])
            except subprocess.TimeoutExpired:
                platform_runtime.kill_contained(p)
                result[name] = STUCK
                return
            finally:
                rounds.untrack(job, p)
                platform_runtime.release_contained(p)
            found = parse(out)
            result[name] = found if found or p.returncode == 0 else None
        except (OSError, ValueError, KeyError, subprocess.SubprocessError):
            pass

    threads = [threading.Thread(target=one, args=t, daemon=True) for t in TOOLS]
    with reading():
        for t in threads:
            t.start()
        for t in threads:
            t.join()
    return {t[0]: result[t[0]] for t in TOOLS if t[0] in result}


known: dict[str, dict] = {}
measuring = threading.Lock()


def baseline(p: str, base: Path, job: str = '') -> dict:
    """Değişiklikten önceki hatalar. Aynı kod için bir kez ölçülür."""
    spot = modules(p)
    if not spot:
        return {}
    with measuring:
        key = digest((base / 'taban.json').read_bytes()) + locked(base / 'taban')
        file = project.place(p) / 'olcum' / (digest(key.encode())[:24] + '.json')
        if len(known) > 20:
            known.clear()  # Ölçümler diskte de duruyor
        if key not in known:
            try:
                known[key] = json.loads(file.read_text('utf8'))
            except (OSError, ValueError):
                found = probe(base / 'taban', spot, job)
                if not found or None in found.values() or STUCK in found.values():
                    return found  # Eksik ölçüm saklanmaz, sonraki kontrolde yinelenir
                known[key] = found
                project.write(file, json.dumps(found, ensure_ascii=False).encode('utf8'))
        return known[key]


def check(p: str, base: Path, job: str = '') -> list:
    """Kopyayı denetler: [{name, state, new, old}]."""
    try:
        spot = modules(p)
    except (OSError, subprocess.SubprocessError) as err:
        print('Paketler kopyalanamadı:', err, file=sys.stderr)
        spot = None
    if not spot:
        return []
    before = baseline(p, base, job)
    out = []
    for name, found in probe(base / 'kod', spot, job).items():
        if found == NO_TESTS:
            continue
        old = [] if before.get(name) == NO_TESTS else None if before.get(name) == STUCK else before.get(name)
        if found == STUCK:
            out.append(dict(name=name, state='bitmedi', new=[], old=len(old or [])))
            continue
        if found is None or found and old is None:  # Önceki hali ölçülemeyen kontrol hata saymaz
            out.append(dict(name=name, state='çalışmadı', new=[], old=len(old or [])))
            continue
        left = collections.Counter(k for k, _ in old or [])
        new = []
        for k, text in found:
            if left[k] > 0:
                left[k] -= 1
            else:
                new.append(text)
        out.append(dict(name=name, state='hata' if new else 'önceden' if found else 'geçti', new=new[:12], old=len(found) - len(new)))
    return out


def broken(checks: list) -> str:
    return '\n'.join(f"{c['name']}: " + '\n  '.join(c['new']) for c in checks if c['new'])


def report_of(checks: list) -> str:
    say = {
        'geçti': lambda c: 'geçti',
        'önceden': lambda c: f"yeni hata yok, önceden kalan {c['old']}",
        'hata': lambda c: f"{len(c['new'])} yeni hata",
        'çalışmadı': lambda c: 'çalışmadı',
        'bitmedi': lambda c: 'süresi doldu, bitmedi',
    }
    return ' · '.join(f"{c['name']}: {say[c['state']](c)}" for c in checks) or 'Bu proje için otomatik kontrol yok'
