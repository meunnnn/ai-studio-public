"""Değişikliğin ekrana etkisi: React Native uygulamasında aynı ekranın önceki ve sonraki hali, Android emülatöründen.
Uygulama yeniden derlenmez. İki sürümün JavaScript paketi hazırlanır, emülatördeki hata ayıklama sürümü ikisini de sırayla açar."""
from studio import *
from http.server import BaseHTTPRequestHandler as Page, ThreadingHTTPServer as Host
import contextlib, html, shutil, uuid
import checks, platform_runtime, project, rounds

REST = 600   # Panelin açtığı emülatör bu kadar saniye boş kalınca kapanır
PORT_JS = 8081  # Hata ayıklama sürümü paketi bu kapıdan ister
WAY = re.compile(r'^[\s>*#\-]*EKRAN\s*[:：][\s*]*(\S.*?)[\s*]*$')
RULE = (' Görünen bir ekranı değiştirdiysen yanıta tek satır ekle: EKRAN: ve o ekrana gelmek için açılıştan sonra sırayla dokunulacak yazılar, '
        'örnek EKRAN: Ayarlar > Profil. Açılış ekranıysa EKRAN: açılış.')


def sdk() -> Path:
    """Android geliştirme araçlarının klasörü."""
    for name in ('ANDROID_HOME', 'ANDROID_SDK_ROOT'):
        if os.environ.get(name) and Path(os.environ[name]).is_dir():
            return Path(os.environ[name])
    if platform_runtime.IS_WIN:
        return Path(os.environ.get('LOCALAPPDATA', '')) / 'Android' / 'Sdk'
    return Path.home() / ('Library/Android/sdk' if platform_runtime.IS_MAC else 'Android/Sdk')


def tool(folder: str, name: str) -> Path:
    return sdk() / folder / (name + ('.exe' if platform_runtime.IS_WIN else ''))


def route(text: str) -> tuple[str, list]:
    """Yanıttaki EKRAN satırlarını ayırır: (yanıt, dokunma yolları)."""
    keep, ways = [], []
    for row in text.splitlines():
        m = WAY.match(row)
        if m:
            steps = [w.strip(' "\'“”').rstrip('.') for w in re.split(r'[>›→]', m[1])]
            way = [w for w in steps if w][:6]
            ways.append([] if len(way) == 1 and way[0].casefold().startswith('açılış') else way)
        else:
            keep.append(row)
    return '\n'.join(keep).strip(), [w for i, w in enumerate(ways) if w not in ways[:i]][:3]


def adb(*args, timeout: float = 25, raw: bool = False):
    r = subprocess.run([str(tool('platform-tools', 'adb')), *map(str, args)], stdin=subprocess.DEVNULL, capture_output=True, timeout=timeout)
    return r.stdout if raw else r.stdout.decode('utf8', 'replace')


def device() -> str:
    """Açık emülatör veya ''. Fiziksel telefona dokunulmaz."""
    if not tool('platform-tools', 'adb').is_file():
        return ''
    try:
        rows_ = [x.split() for x in adb('devices', timeout=8).splitlines()[1:] if x.startswith('emulator-')]
        return next((x[0] for x in rows_ if x[-1] == 'device'), '')
    except (OSError, subprocess.SubprocessError):
        return ''


def package(src: Path | None) -> str:
    """Uygulamanın Android adı."""
    for name in ('build.gradle', 'build.gradle.kts'):
        try:
            return re.search(r'applicationId\s*=?\s*["\']([\w.]+)["\']', (src / 'android/app' / name).read_text('utf8'))[1]
        except (OSError, TypeError):
            continue
    return ''


def native(e: dict) -> bool:
    """Paket veya Android dosyası değiştiyse uygulama yeniden derlenmeden görünmez."""
    return any(f['path'] in ('package.json', 'app.json') or f['path'].startswith(('android/', 'ios/')) for f in e['files'])


def visible(e: dict) -> bool:
    return any(
        re.search(r'\.(?:tsx|jsx)$|(?:^|/)(?:App|index|theme|styles?)\.[jt]s$', f['path'])
        and not re.search(r'__tests__|\.test\.|^(?:server|sunucu|backend|api)/', f['path']) for f in e['files']
    )


CONFIG = """const path=require('path');const root=process.cwd(),mods=%s;
let own={};try{own=require(path.join(root,'metro.config.js'))}catch(e){own=require(require.resolve('@react-native/metro-config',{paths:[mods]})).getDefaultConfig(root)}
module.exports={...own,projectRoot:root,watchFolders:[...(own.watchFolders||[]),mods],maxWorkers:4,resolver:{...own.resolver,nodeModulesPaths:[mods]}};
"""


def bundle(p: str, where: Path, job: str = '') -> bytes:
    """Klasördeki uygulamanın JavaScript paketi. Korumalı alanda çalışır, yalnızca bu klasöre yazabilir."""
    spot, program, guard = checks.modules(p), checks.node(), checks.shield()
    if not spot or not (spot / 'react-native/cli.js').is_file() or not program:
        raise ValueError('Uygulamanın paketleri kurulu değil')
    if not guard:
        raise ValueError('Ekran görüntüsü için Codex CLI kurulu olmalı: paket onun korumalı alanında hazırlanır')
    out, conf = where / 'ekran.paket.js', where / 'ekran.metro.js'
    conf.write_text(CONFIG % json.dumps(str(spot)), 'utf8')
    entry = 'index.js' if (where / 'index.js').is_file() else 'index.ts'
    cmd = [*guard, program, str(spot / 'react-native/cli.js'), 'bundle', '--platform', 'android', '--dev', 'false', '--entry-file', entry,
           '--bundle-output', str(out), '--config', str(conf), '--assets-dest', str(where / 'ekran.varlik')]
    try:
        q = rounds.start(cmd, cwd=where, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding='utf8', errors='replace')
        rounds.track(job, q)
        try:
            said, err = q.communicate(timeout=240)
        except subprocess.TimeoutExpired:
            platform_runtime.kill_contained(q)
            raise ValueError('Paket zamanında hazırlanamadı')
        finally:
            rounds.untrack(job, q)
            platform_runtime.release_contained(q)
        if not out.is_file():
            raise ValueError('Paket hazırlanamadı: ' + checks.clean(err + said)[:160])
        return out.read_bytes()
    finally:
        for f in (out, conf):
            f.unlink(missing_ok=True)
        shutil.rmtree(where / 'ekran.varlik', ignore_errors=True)


@contextlib.contextmanager
def serve(code: bytes):
    """Emülatördeki uygulamaya paketi veren küçük yerel sunucu."""
    asked = threading.Event()

    class Answer(Page):
        protocol_version = 'HTTP/1.1'  # Bağlantı hemen kapanırsa emülatörün ağı büyük paketin sonunu düşürüyor

        def do_GET(self):
            data, kind = b'', 'text/plain'
            if self.path.startswith('/status'):
                data = b'packager-status:running'
            elif '.bundle' in self.path:
                data, kind = code, 'application/javascript; charset=UTF-8'
                asked.set()
            self.send_response(200)
            self.send_header('Content-Type', kind)
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *a):
            pass

    class Quiet(Host):
        allow_reuse_address = False
        daemon_threads = True

        def handle_error(self, *a):
            pass

    try:
        server = Quiet(('127.0.0.1', PORT_JS), Answer)
    except OSError:
        raise ValueError(f'{PORT_JS} kapısı kullanımda. Metro açıksa kapatıp yeniden dene')
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield asked
    finally:
        server.shutdown()
        server.server_close()


def nodes(dev: str) -> list[tuple]:
    """Ekranda görünen yazılar: [(yazı, x, y)]."""
    text = ''
    for _ in range(3):
        adb('-s', dev, 'shell', 'uiautomator', 'dump', '/sdcard/studio.xml', timeout=40)
        text = adb('-s', dev, 'exec-out', 'cat', '/sdcard/studio.xml')
        if '<node' in text:
            break
        time.sleep(1)
    out = []
    for tag in re.findall(r'<node [^>]*>', text):
        get = lambda k: (re.search(rf' {k}="([^"]*)"', tag) or ['', ''])[1]
        box = [int(x) for x in re.findall(r'\d+', get('bounds'))]
        if len(box) == 4:
            for said in dict.fromkeys(filter(None, (get('text'), get('content-desc')))):
                out.append((html.unescape(said), (box[0] + box[2]) // 2, (box[1] + box[3]) // 2))
    return out


# Ekran çekimi veri değiştiren düğmeye basmaz
ACT = re.compile(r'(?i)\b(?:sil|gönder|kaydet|paylaş|yayınla|çıkış|onayla|yanıtla|ekle|kaldır|engelle|bildir|öde|satın|sıfırla|delete|send|save|share|post|submit|confirm|pay|buy|reset|log ?out|sign ?out|remove)')


def tap(dev: str, want: str, wait: float = 0) -> bool:
    if ACT.search(want):
        return False
    w, end = want.casefold(), time.monotonic() + wait
    while True:  # Bilgisayar yoğunken uygulama geç açılır
        seen = nodes(dev)
        hit = next((n for n in seen if n[0].casefold() == w), None) or next((n for n in seen if w in n[0].casefold() and not ACT.search(n[0])), None)
        if hit or time.monotonic() >= end:
            break
        time.sleep(1)
    if not hit:
        return False
    adb('-s', dev, 'shell', 'input', 'tap', hit[1], hit[2])
    time.sleep(1.6)
    return True


def open_app(dev: str, app: str) -> None:
    adb('-s', dev, 'shell', 'monkey', '-p', app, '-c', 'android.intent.category.LAUNCHER', '1')


def snap(dev: str, app: str, code: bytes, ways: list, wait: float = 7) -> list:
    """Uygulamayı bu paketle açar, her yolun sonundaki ekranı çeker: [(görüntü, bulunamayan adım)]."""
    out = []
    was_open = bool(adb('-s', dev, 'shell', 'pidof', app).strip())
    try:
        with serve(code) as asked:
            for way in ways:
                adb('-s', dev, 'shell', 'am', 'force-stop', app)
                adb('-s', dev, 'shell', 'cmd', 'statusbar', 'collapse')  # Açık kalan bildirim perdesi uygulamayı örter
                asked.clear()
                open_app(dev, app)
                if not asked.wait(40):
                    raise ValueError('Uygulama paketi istemedi. Emülatörde hata ayıklama sürümü kurulu olmalı')
                time.sleep(wait)
                lost = next((step for i, step in enumerate(way) if not tap(dev, step, 0 if i else 20)), '')
                out.append((adb('-s', dev, 'exec-out', 'screencap', '-p', raw=True, timeout=40), lost))
    finally:  # Çekim yarıda kalsa da kullanıcının açık uygulaması geri gelir
        with contextlib.suppress(OSError, ValueError, subprocess.SubprocessError):
            adb('-s', dev, 'shell', 'am', 'force-stop', app)
            if was_open:
                open_app(dev, app)
    return out


busy: set[str] = set()
tried: set[str] = set()
one = threading.Lock()
own = dict(p=None, used=0.0)


def ready(p: str) -> bool:
    """Bu projede önce ve sonra görüntüsü alınabilir mi?"""
    return bool(package(project.source(p)) and tool('platform-tools', 'adb').is_file())


def able(dev: str, app: str) -> bool:
    return f'package:{app}' in adb('-s', dev, 'shell', 'pm', 'list', 'packages', app).split()


def boot() -> str:
    """Kapalıysa emülatörü penceresiz açar."""
    dev = device()
    if dev:
        return dev
    program = tool('emulator', 'emulator')
    names = []
    if program.is_file():
        said = subprocess.run([str(program), '-list-avds'], stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=30).stdout
        names = [x.strip() for x in said.splitlines() if re.fullmatch(r'[\w.\-]+', x.strip())]
    if not names:
        raise ValueError('Bu bilgisayarda emülatör yok')
    own['p'] = rounds.start([str(program), '-avd', names[0], '-no-window', '-no-audio', '-no-snapshot-save', '-no-boot-anim'],
                            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    end = time.monotonic() + 180
    while time.monotonic() < end:
        time.sleep(3)
        dev = device()
        if dev and adb('-s', dev, 'shell', 'getprop', 'sys.boot_completed').strip() == '1':
            return dev
    close()
    raise ValueError('Emülatör zamanında açılmadı')


def close() -> None:
    """Yalnızca panelin açtığı emülatörü kapatır. Kullanıcının açtığına dokunmaz."""
    q, own['p'] = own['p'], None
    if q:
        if q.poll() is None:
            platform_runtime.kill_contained(q)
        platform_runtime.release_contained(q)


def decided(key: str) -> bool:
    return any(x.get('ref') == key for x in rows())


def capture(e: dict, start: bool = False) -> None:
    """Bekleyen değişikliğin önceki ve sonraki ekranını çeker, kayda ekler."""
    import review
    key, p = e['proposal'], e['project']
    base = None
    with one:
        try:
            if decided(key):
                return  # Sırada beklerken karar verilmiş
            app = package(project.source(p))
            if not app:
                raise ValueError('Bu projede Android uygulaması yok')
            if not project.fresh(e):
                raise ValueError('Kod değişti. Değişiklik güncel koda uyarlanınca yeniden dene')
            dev = boot() if start else device()
            if not dev:
                raise ValueError('Emülatör kapalı')
            if not able(dev, app):
                raise ValueError('Uygulama emülatörde kurulu değil')
            base = project.prepare(p, e['job'], 'ekran' + key[:6], e)
            ways = e.get('screens') or [[]]
            codes = [bundle(p, base / part, e['job']) for part in ('taban', 'kod')]
            before, after = (snap(dev, app, code, ways) for code in codes)
            done = []
            for way, (a, lost), (b, gone) in zip(ways, before, after):
                if not gone:  # Yeni halinde de bulunmayan ekran gösterilmez
                    done.append(dict(name=' › '.join(way) or 'Açılış', before='' if lost else review.keep_image(a), after=review.keep_image(b)))
            if not done:
                raise ValueError('Ajanın yazdığı ekrana ulaşılamadı: ' + ' › '.join(ways[0]))
            record('Studio', 'Pano', p + ' · Ekran görüntüleri hazır', project=p, entry='ekran', screen_of=key, shots=done)
        except (OSError, ValueError, rounds.JobError, subprocess.SubprocessError) as err:
            why = str(err)[:300] if isinstance(err, (ValueError, rounds.JobError)) else type(err).__name__
            record('Studio', 'Pano', p + ' · Ekran görüntüsü alınamadı', project=p, entry='ekran', screen_of=key, shots=[], why=why)
        finally:
            busy.discard(key)
            own['used'] = time.monotonic()


def ask(key: str) -> str:
    """Kullanıcı istedi: emülatör kapalıysa açılır."""
    e = next((e for e in rows() if e.get('pack') and e['proposal'] == key), None)
    if not e or decided(key):
        raise ValueError('Bekleyen değişiklik bulunamadı')
    if native(e):
        raise ValueError('Bu değişiklik yeni paket veya Android ayarı içeriyor. Ekranı görmek için uygulama yeniden derlenmeli')
    import runner
    if runner.on_phone():
        raise ValueError('Emülatörde uygulaman açık. Ekran görüntüsü için önce Çalıştır bölümünden durdur')
    begin(e, True)
    return key


def begin(e: dict, start: bool = False) -> None:
    with lock:
        if e['proposal'] in busy:
            raise ValueError('Görüntüler zaten hazırlanıyor')
        busy.add(e['proposal'])
        tried.add(e['proposal'])
    threading.Thread(target=safely, args=(capture, e, start), daemon=True).start()


last = 0.0


def tick() -> None:
    """Emülatör açıksa yeni değişikliklerin ekranı kendiliğinden çekilir."""
    global last
    if own['p'] and not one.locked() and not busy and time.monotonic() - own['used'] > REST:
        close()
    if time.monotonic() - last < 6 or one.locked():
        return
    last = time.monotonic()
    import runner
    if runner.on_phone():
        return  # Kullanıcı uygulamayı kullanırken ekran elinden alınmaz
    items = rows()
    seen = {e['screen_of'] for e in items if e.get('screen_of')} | {e['ref'] for e in items if e.get('ref')} | tried
    recent = lambda e: time.time() - datetime.fromisoformat(e['at']).timestamp() < 3600
    e = next((e for e in reversed(items) if e.get('pack') and e['proposal'] not in seen and recent(e) and visible(e) and not native(e)), None)
    if not e or not ready(e['project']):
        return
    dev = device()
    if dev and able(dev, package(project.source(e['project']))):
        begin(e)


# ---- Android Studio ----
def studio_app() -> Path | None:
    if platform_runtime.IS_MAC:
        spots = [Path('/Applications/Android Studio.app'), Path.home() / 'Applications/Android Studio.app']
    else:
        roots = [Path(os.environ.get('ProgramFiles', 'C:/Program Files')), Path(os.environ.get('LOCALAPPDATA', '')) / 'Programs']
        spots = [r / 'Android/Android Studio/bin/studio64.exe' for r in roots]
    return next((f for f in spots if f.exists()), None)


def launch(p: str) -> str:
    """Gerçek projeyi Android Studio'da açar."""
    src, app = project.source(p), studio_app()
    if not src or not (src / 'android').is_dir():
        raise ValueError('Bu projede Android klasörü yok')
    if not app:
        raise ValueError('Android Studio bu bilgisayarda bulunamadı')
    cmd = ['open', '-a', str(app), str(src / 'android')] if platform_runtime.IS_MAC else [str(app), str(src / 'android')]
    flags = getattr(subprocess, 'DETACHED_PROCESS', 0) | getattr(subprocess, 'CREATE_NEW_PROCESS_GROUP', 0)
    subprocess.Popen(cmd, cwd=src, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=flags)
    return p
