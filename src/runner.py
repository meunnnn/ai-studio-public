"""Çalıştır düğmesi: kullanıcının gerçek kod klasöründeki uygulamayı açar, günlüğünü tutar, kapatır.
Komutları yalnızca kullanıcı başlatır. Ajanlar bu komutları ne değiştirebilir ne çalıştırabilir."""
from studio import *
import collections, urllib.error, urllib.request
import config, platform_runtime, project, rounds, shots

METRO = f'http://127.0.0.1:{shots.PORT_JS}'
LINES = 400  # Uygulama başına tutulan günlük satırı
runs: dict[str, dict] = {}
guard = threading.RLock()
web = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # Yerel adres vekil sunucuya gitmez


class Halt(Exception):
    """Kullanıcı durdurdu."""


def scripts(folder: Path) -> dict:
    try:
        x = json.loads((folder / 'package.json').read_text('utf8'))
        return x if isinstance(x, dict) else {}
    except (OSError, ValueError):
        return {}


def guess(p: str) -> list[dict]:
    """Klasöre bakıp uygulamanın nasıl açıldığını bulur."""
    src = project.source(p)
    if not src:
        return []
    out = []
    pick = lambda x, names: next((n for n in names if isinstance((x.get('scripts') or {}).get(n), str)), '')
    for sub in ('server', 'sunucu', 'backend', 'api'):
        name = pick(scripts(src / sub), ('local', 'dev', 'start'))
        if name:
            out.append(dict(name='Sunucu', dir=sub, cmd='npm run ' + name))
            break
    top = scripts(src)
    if shots.package(src) and 'react-native' in (top.get('dependencies') or {}):
        out.append(dict(name='Metro', dir='', cmd='npx react-native start --no-interactive --max-workers 4'))
    elif pick(top, ('dev', 'start')):
        out.append(dict(name='Uygulama', dir='', cmd='npm run ' + pick(top, ('dev', 'start'))))
    elif (src / 'manage.py').is_file():
        out.append(dict(name='Uygulama', dir='', cmd='python manage.py runserver'))
    return out


def plan(p: str) -> list[dict]:
    return config.load()['project_runs'].get(p) or guess(p)


def android(p: str) -> bool:
    """Metro adımı varsa uygulama emülatörde açılır."""
    return any('react-native' in s['cmd'] or 'expo' in s['cmd'] for s in plan(p)) and bool(shots.package(project.source(p)))


def checked(p: str, steps, most: int = 4) -> list[dict]:
    src, out = project.source(p), []
    if not src:
        raise ValueError('Önce projeye kod klasörü bağla')
    for s in steps if isinstance(steps, list) else []:
        cmd, sub = str(s.get('cmd') or '').strip(), str(s.get('dir') or '').strip().strip('/\\')
        if not cmd:
            continue
        if len(cmd) > 500 or re.search(r'[\r\n\0]', cmd):
            raise ValueError('Komut tek satır ve en çok 500 karakter olmalı')
        spot = (src / sub).resolve()
        if not spot.is_dir() or not spot.is_relative_to(src.resolve()):
            raise ValueError('Klasör projenin içinde bulunamadı: ' + sub[:80])
        out.append(dict(name=str(s.get('name') or '').strip()[:30] or 'Uygulama', dir=sub, cmd=cmd))
    if len(out) > most:
        raise ValueError(f'En çok {most} komut eklenebilir')
    return out


def save(p: str, steps) -> list[dict]:
    """Boş liste kaydı siler; komutlar yeniden kendiliğinden bulunur."""
    config.set_project_run(p, checked(p, steps))
    record('Kullanıcı', 'Kontrol', p + ' projesinin çalıştırma komutları kaydedildi')
    return plan(p)


def active(p: str = '') -> bool:
    return any(r['state'] in ('açılıyor', 'açık') for k, r in list(runs.items()) if not p or k == p)


def on_phone() -> bool:
    """Emülatör şu an kullanıcının uygulaması için mi kullanılıyor?"""
    return any(r['android'] and r['state'] in ('açılıyor', 'açık') for r in list(runs.values()))


def say(r: dict, text: str) -> None:
    text = re.sub(r'\x1b\[[0-9;?]*[A-Za-z]', '', text).rstrip()[:600]
    if text.strip() and not re.search('[░▒▓]', text):  # Metro'nun logosu ve ilerleme çubuğu günlüğü doldurmasın
        r['log'].append(text)


def shell(r: dict, s: dict, where: Path) -> dict:
    """Komutu kabukta başlatır, çıktısını günlüğe akıtır."""
    if platform_runtime.IS_WIN:  # Tırnaklar dosyada olduğu gibi kalır, komut satırında bozulmaz
        f = platform_runtime.data_home() / 'calistir' / (uuid_of() + '.cmd')
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text('@echo off\r\nchcp 65001>nul\r\n' + s['cmd'] + '\r\n', 'utf8', newline='')
        cmd, more = ['cmd', '/d', '/c', str(f)], dict(creationflags=subprocess.CREATE_NO_WINDOW)
    else:
        f, cmd, more = None, ['/bin/sh', '-c', s['cmd']], {}
    say(r, f"{s['name']} > {s['cmd']}")
    q = rounds.start(cmd, env=platform_runtime.isolated_cli_env({'BROWSER': 'none', 'FORCE_COLOR': '0'}), cwd=where, stdin=subprocess.DEVNULL,
                     stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding='utf8', errors='replace', **more)
    item = dict(name=s['name'], p=q, said=collections.deque(maxlen=60), file=f)
    with guard:
        r['procs'].append(item)
        late = r['halt'].is_set()
    if late:  # Durdur tam bu sırada geldi
        platform_runtime.kill_contained(q)

    def read():
        for line in q.stdout:
            item['said'].append(line)
            say(r, line)
            m = re.search(r'https?://(?:localhost|127\.0\.0\.1|0\.0\.0\.0|\[::1?\]):\d+[^\s"\'<>\x1b]*', line)
            if m and s['name'] != 'Sunucu' and not r['android'] and not r['url']:
                r['url'] = re.sub(r'0\.0\.0\.0|\[::1?\]', 'localhost', m[0]).rstrip('.,)')
        q.stdout.close()
    item['reader'] = threading.Thread(target=read, daemon=True)
    item['reader'].start()
    return item


def uuid_of() -> str:
    return os.urandom(6).hex()


def pause(r: dict, seconds: float) -> None:
    if r['halt'].wait(seconds):
        raise Halt


def ended(item: dict) -> bool:
    return item['p'].poll() is not None


def said(item: dict) -> str:
    item['reader'].join(2)
    return ''.join(item['said'])


def install(r: dict, src: Path, sub: str) -> None:
    """Paketleri eksik klasöre kilit dosyasındaki paketleri kurar."""
    spot = src / sub
    x = scripts(spot)
    if (spot / 'node_modules').is_dir() or not (x.get('dependencies') or x.get('devDependencies')):
        return
    r['doing'] = 'Paketler kuruluyor' + (f' ({sub})' if sub else '')
    item = shell(r, dict(name='Paketler', cmd='npm ci' if (spot / 'package-lock.json').is_file() else 'npm install'), spot)
    item['setup'] = True
    end = time.monotonic() + 1200
    while not ended(item):
        if time.monotonic() > end:
            raise ValueError('Paketler 20 dakikada kurulamadı')
        pause(r, 0.5)
    if item['p'].returncode:
        raise ValueError('Paketler kurulamadı. Ayrıntı günlükte')


def metro_root() -> str | None:
    """8081 kapısındaki Metro'nun klasörü. Kapı boşsa None, başka bir programsa ''."""
    try:
        with web.open(METRO + '/status', timeout=2) as a:
            return a.headers.get('X-React-Native-Project-Root') or ''
    except urllib.error.HTTPError:
        return ''
    except (OSError, ValueError, http.client.HTTPException):
        with socket.socket() as c:
            c.settimeout(1)
            return '' if c.connect_ex(('127.0.0.1', shots.PORT_JS)) == 0 else None


def same(a: str, b: Path) -> bool:
    return bool(a) and os.path.normcase(os.path.realpath(a)) == os.path.normcase(os.path.realpath(b))


def warm(r: dict, item: dict | None, app: str) -> None:
    """İlk paketi önceden hazırlatır: uygulama beklerken zaman aşımına düşmez, kod hatası da burada görünür."""
    r['doing'] = 'Uygulama paketi hazırlanıyor'
    out = {}

    def fetch():
        try:
            with web.open(METRO + f'/index.bundle?platform=android&dev=true&lazy=true&minify=false&app={app}&modulesOnly=false&runModule=true', timeout=420) as a:
                while a.read(1 << 16):
                    pass
            out['ok'] = True
        except urllib.error.HTTPError as err:
            raw = err.read(20000).decode('utf8', 'replace')
            try:
                raw = str(json.loads(raw).get('message') or raw)
            except (ValueError, AttributeError):
                pass
            out['bad'] = raw
        except (OSError, ValueError, http.client.HTTPException) as err:
            out['bad'] = type(err).__name__
    t = threading.Thread(target=fetch, daemon=True)
    t.start()
    while t.is_alive():
        if item and ended(item):
            raise ValueError('Metro kapandı. Ayrıntı günlükte')
        pause(r, 0.4)
    if out.get('bad'):
        for line in out['bad'].splitlines()[:40]:
            say(r, line)
        raise ValueError('Uygulama paketi hazırlanamadı, kodda hata olabilir. Ayrıntı günlükte')


def emulator(r: dict) -> str:
    dev = shots.device()
    if dev and not shots.own['p']:
        return dev  # Kullanıcının açtığı emülatör
    if shots.one.locked():
        raise ValueError('Panel şu an ekran görüntüsü çekiyor. Birazdan yeniden dene')
    if shots.own['p']:  # Panelin penceresiz emülatörü yerine görüneni açılır
        shots.close()
        pause(r, 4)
    program, names = shots.tool('emulator', 'emulator'), []
    if program.is_file():
        out = subprocess.run([str(program), '-list-avds'], stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=30).stdout
        names = [x.strip() for x in out.splitlines() if re.fullmatch(r'[\w.\-]+', x.strip())]
    if not names:
        raise ValueError('Bu bilgisayarda emülatör yok. Android Studio > Device Manager bölümünden bir tane oluştur')
    r['doing'] = 'Emülatör açılıyor'
    say(r, 'Emülatör > ' + names[0])
    q = rounds.start([str(program), '-avd', names[0], '-gpu', os.environ.get('AI_STUDIO_GPU') or 'host', '-no-boot-anim', '-no-snapshot-save'],
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    with guard:
        r['phone'] = q
    end = time.monotonic() + 240
    while time.monotonic() < end:
        pause(r, 2)
        if q.poll() is not None:
            raise ValueError('Emülatör açılırken kapandı')
        dev = shots.device()
        if dev and shots.adb('-s', dev, 'shell', 'getprop', 'sys.boot_completed').strip() == '1':
            return dev
    raise ValueError('Emülatör 4 dakikada açılmadı')


def work(p: str, r: dict, steps: list) -> None:
    src, metro = project.source(p), None
    app = shots.package(src) if r['android'] else ''
    try:
        if app and not shots.tool('platform-tools', 'adb').is_file():
            raise ValueError('Android geliştirme araçları bulunamadı. Android Studio kurulu olmalı')
        for s in steps:
            install(r, src, s['dir'])
        for s in steps:
            r['doing'] = s['name'] + ' başlatılıyor'
            is_metro = bool(app) and ('react-native' in s['cmd'] or 'expo' in s['cmd'])
            if is_metro:
                root = metro_root()
                if root is not None:
                    if not same(root, src):
                        raise ValueError(f'{shots.PORT_JS} kapısını başka bir program kullanıyor' + (': ' + root if root else '') + '. Onu kapatıp yeniden dene')
                    say(r, 'Metro zaten açık, o kullanılıyor')
                    continue
            item = shell(r, s, src / s['dir'])
            end = time.monotonic() + (120 if is_metro else 6)
            while time.monotonic() < end:
                pause(r, 0.4)
                if ended(item):
                    if 'EADDRINUSE' in said(item) and s['name'] == 'Sunucu':
                        say(r, 'Sunucunun kapısı dolu. Zaten açık olduğu varsayıldı')
                        with guard:
                            r['procs'].remove(item)
                        free(item)
                        break
                    raise ValueError(s['name'] + ' açılmadan kapandı. Ayrıntı günlükte')
                if is_metro and metro_root() is not None:
                    metro = item
                    break
                if r['url'] and not is_metro:
                    break
            else:
                if is_metro:
                    raise ValueError('Metro 2 dakikada açılmadı. Ayrıntı günlükte')
        if not app and not any(not i.get('setup') for i in r['procs']):
            raise ValueError('Sunucunun kapısı dolu. Uygulama başka bir yerde açık olabilir, onu kapatıp yeniden dene')
        if app:
            dev = emulator(r)
            r['dev'] = dev
            if not shots.able(dev, app):
                raise ValueError('Uygulama emülatörde kurulu değil. Proje menüsünden Android Studio\'da açıp bir kez çalıştır')
            shots.adb('-s', dev, 'reverse', f'tcp:{shots.PORT_JS}', f'tcp:{shots.PORT_JS}')
            warm(r, metro, app)
            r['doing'] = 'Uygulama açılıyor'
            shots.adb('-s', dev, 'shell', 'am', 'force-stop', app)
            shots.adb('-s', dev, 'logcat', '-c')
            shots.open_app(dev, app)
            for _ in range(20):
                pause(r, 1)
                if shots.adb('-s', dev, 'shell', 'pidof', app).strip():
                    break
            else:
                raise ValueError('Uygulama emülatörde açılmadı')
        r.update(state='açık', doing='Emülatörde açık' if app else 'Çalışıyor')
        say(r, 'Uygulama açık')
        while True:
            pause(r, 1.5)
            gone = next((i for i in r['procs'] if not i.get('setup') and ended(i)), None)
            if gone:
                raise ValueError(gone['name'] + ' kapandı. Ayrıntı günlükte')
            if r['phone'] and r['phone'].poll() is not None:
                break  # Kullanıcı emülatör penceresini kapattı
        end_run(r, 'durdu', 'Emülatör kapatıldı')
    except Halt:
        end_run(r, 'durdu', '')
    except (OSError, ValueError, rounds.CallError, subprocess.SubprocessError) as err:
        why = str(err)[:300] if isinstance(err, (ValueError, rounds.CallError)) else 'Beklenmeyen hata: ' + type(err).__name__
        say(r, why)
        crash = phone_log(r)  # Emülatör kapanmadan okunur
        for line in crash:
            say(r, line)
        end_run(r, 'hata', why)


def free(item: dict) -> None:
    platform_runtime.kill_contained(item['p'])
    platform_runtime.release_contained(item['p'])
    if item['file']:
        with contextlib.suppress(OSError):
            item['file'].unlink(missing_ok=True)


def end_run(r: dict, state: str, why: str) -> None:
    """Yalnızca bu çalıştırmanın açtıklarını kapatır."""
    with guard:
        procs, r['procs'] = r['procs'], []
        phone, r['phone'] = r['phone'], None
    for item in procs:
        free(item)
    if phone and state == 'hata' and phone.poll() is None:
        with guard:
            r['phone'] = phone  # Hata düzeltilip yeniden denenirken emülatör baştan açılmasın
    elif phone:
        if phone.poll() is None:
            with contextlib.suppress(OSError, subprocess.SubprocessError):
                shots.adb('-s', r['dev'] or shots.device(), 'emu', 'kill', timeout=8)
                phone.wait(12)
        platform_runtime.kill_contained(phone)
        platform_runtime.release_contained(phone)
    r.update(state=state, doing='', why=why, url='')


def start(p: str) -> str:
    if not project.source(p):
        raise ValueError('Önce projeye kod klasörü bağla')
    steps = checked(p, plan(p))
    if not steps:
        raise ValueError('Bu projenin nasıl açıldığı bulunamadı. Komutu bir kez yaz')
    with guard:
        if active(p):
            raise ValueError('Uygulama zaten açık')
        if android(p) and on_phone():
            raise ValueError('Emülatörde başka bir projen açık. Önce onu durdur')
        kept = next((r for r in runs.values() if r['phone'] and r['state'] == 'hata'), None) if android(p) else None
        r = dict(state='açılıyor', doing='Hazırlanıyor', why='', url='', dev='', android=android(p), log=collections.deque(maxlen=LINES),
                 procs=[], phone=None, halt=threading.Event())
        if kept:
            r['phone'], kept['phone'] = kept['phone'], None
        if not active():  # Bilgisayar aniden kapandıysa önceki komut dosyaları arkada kalmıştır
            for f in (platform_runtime.data_home() / 'calistir').glob('*.cmd'):
                with contextlib.suppress(OSError):
                    f.unlink()
        runs[p] = r
    record('Kullanıcı', 'Kontrol', p + ' uygulaması çalıştırıldı')
    threading.Thread(target=work, args=(p, r, steps), daemon=True).start()
    return p


def stop(p: str) -> str:
    r = runs.get(p)
    if not r:
        raise ValueError('Uygulama açık değil')
    if r['state'] in ('açılıyor', 'açık'):
        r['doing'] = 'Kapatılıyor'
        r['halt'].set()
    elif r['phone']:
        threading.Thread(target=end_run, args=(r, 'durdu', ''), daemon=True).start()
    return p


def close() -> None:
    """Panel kapanırken açtığı uygulamalar arkada kalmaz."""
    for r in list(runs.values()):
        r['halt'].set()
        with guard:
            procs, phone = list(r['procs']), r['phone']
        for item in procs:
            platform_runtime.kill_contained(item['p'])
        if phone:
            platform_runtime.kill_contained(phone)


def phone_log(r: dict) -> list[str]:
    """Uygulamanın emülatördeki kendi hata satırları."""
    if not r['dev']:
        return []
    try:
        text = shots.adb('-s', r['dev'], 'logcat', '-d', '-v', 'brief', '-t', '60', 'ReactNativeJS:W', 'AndroidRuntime:E', '*:S', timeout=8)
    except (OSError, subprocess.SubprocessError):
        return []
    return [x for x in text.splitlines() if x and not x.startswith('---')][-60:]


def state(p: str) -> dict | None:
    r = runs.get(p)
    return dict(state=r['state'], doing=r['doing'], why=r['why'], url=r['url'], phone=bool(r['phone'])) if r else None


def detail(p: str) -> dict:
    r = runs.get(p)
    log = list(r['log']) if r else []
    if r and r['state'] == 'açık' and r['android']:
        log += phone_log(r)
    return dict(steps=plan(p), saved=p in config.load()['project_runs'], linked=bool(project.source(p)), android=android(p), log=log)


def act(x: dict):
    p, do = x['project'], x['do']
    if p not in config.load()['projects']:
        raise ValueError('Proje bulunamadı')
    if do == 'save':
        return save(p, x.get('steps'))
    if do not in ('start', 'stop'):
        raise ValueError('Bilinmeyen işlem')
    return start(p) if do == 'start' else stop(p)
