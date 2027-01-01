"""Sürüm denetimi, güncelleme ve önceki sürüme dönüş.
Sürümler deponun GitHub Releases sayfasından okunur; istekte kullanıcıya ait hiçbir bilgi yer almaz.
Yalnızca indirilen uygulama kendini değiştirebilir. Kaynaktan çalışan panel indirme sayfasını gösterir.
Yeni paket SHA-256 özetiyle doğrulanır ve yerine konmadan önce bir kez çalıştırılıp denenir."""
from __future__ import annotations
import hashlib, json, os, platform, re, shutil, subprocess, sys, threading, time, urllib.request
from pathlib import Path
import config, platform_runtime

VERSION = '1.3.0'
RELEASES = 'https://api.github.com/repositories/1518322202/releases?per_page=50'
DOWNLOAD_HOST = 'https://github.com/'
NUMBER = re.compile(r'v?(\d{1,4})\.(\d{1,4})\.(\d{1,4})')
REQUIRED = re.compile(r'^\W*zorunlu güncelleme\b', re.I | re.M)
EVERY = 12 * 3600
LIMIT = 400_000_000

_lock = threading.Lock()
_wake = threading.Event()
state: dict = {'versions': [], 'checked': '', 'error': '', 'job': None}


def number(text: str) -> tuple[int, ...]:
    m = NUMBER.fullmatch(str(text or '').strip())
    return tuple(map(int, m.groups())) if m else ()


def source_url() -> str:
    """Testler yerel bir sahte sürüm sunucusu gösterebilir; başka adres kabul edilmez. 'off' denetimi kapatır."""
    other = os.environ.get('AI_STUDIO_RELEASES', '')
    return other if other == 'off' or other.startswith('http://127.0.0.1:') else RELEASES


def allowed(url: str) -> bool:
    source = source_url()
    return url.startswith('/'.join(source.split('/')[:3]) + '/' if source.startswith('http://127.') else DOWNLOAD_HOST)


def package_name() -> str:
    """Bu bilgisayara uygun paket. Kaynaktan çalışırken veya başka sistemde boş."""
    if not getattr(sys, 'frozen', False):
        return ''
    if platform_runtime.IS_WIN:
        return 'AI-Studio-Windows.exe'
    if platform_runtime.IS_MAC:
        return f"AI-Studio-Mac-{'Apple-Silicon' if platform.machine() == 'arm64' else 'Intel'}.dmg"
    return ''


def read_releases(raw: list) -> list[dict]:
    """GitHub yanıtından yayımlanmış sürümler, yeniden eskiye."""
    out, wanted = [], package_name()
    for r in raw if isinstance(raw, list) else []:
        if not isinstance(r, dict) or r.get('draft') or r.get('prerelease') or not number(r.get('tag_name')):
            continue
        notes = str(r.get('body') or '').replace('\r', '')
        page = str(r.get('html_url') or '')
        item = {
            'version': '.'.join(map(str, number(r['tag_name']))),
            'date': str(r.get('published_at') or '')[:10],
            'required': bool(REQUIRED.search(notes)),
            'notes': notes.strip()[:3000],
            'page': page if allowed(page) else '',
            'package': None,
        }
        for a in r.get('assets') or []:
            digest = str(a.get('digest') or '')
            if wanted and a.get('name') == wanted and allowed(str(a.get('browser_download_url'))) and re.fullmatch(r'sha256:[0-9a-f]{64}', digest):
                item['package'] = {'url': a['browser_download_url'], 'sha256': digest[7:], 'size': int(a.get('size') or 0)}
        out.append(item)
    return sorted(out, key=lambda v: number(v['version']), reverse=True)


def fetch(url: str, timeout: float = 20):
    req = urllib.request.Request(url, headers={'User-Agent': 'AI-Studio', 'Accept': 'application/vnd.github+json'})
    return urllib.request.urlopen(req, timeout=timeout, context=platform_runtime.tls_context() if url.startswith('https:') else None)


def check() -> dict:
    """Sürüm listesini yeniler. Ağ yoksa son bilinen liste korunur."""
    url = source_url()
    if url != 'off':
        try:
            with fetch(url) as r:
                found = read_releases(json.loads(r.read(5_000_000)))
            state.update(versions=found, error='', checked=time.strftime('%Y-%m-%dT%H:%M:%S%z'))
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as err:
            state['error'] = 'Sürüm bilgisi alınamadı: ' + str(err)[:150]
    return view()


def floor() -> tuple[int, ...]:
    """Zorunlu ilan edilen en yeni sürüm; altına dönülemez."""
    return max((number(v['version']) for v in state['versions'] if v['required']), default=())


def view() -> dict:
    """Panelin gösterdiği durum."""
    mine, low, blocked = number(VERSION), floor(), cannot_install()
    newest = state['versions'][0] if state['versions'] and number(state['versions'][0]['version']) > mine else None
    return {
        'version': VERSION,
        'latest': newest,
        'required': bool(newest and low > mine),
        'versions': [{**{k: v[k] for k in ('version', 'date', 'required', 'notes', 'page')},
                      'current': number(v['version']) == mine,
                      'tooOld': number(v['version']) < low,
                      'installable': not blocked and bool(v['package'])} for v in state['versions']],
        'auto': config.load()['check_updates'],
        'blocked': blocked,
        'checked': state['checked'],
        'error': state['error'],
        'job': state['job'],
    }


def worker() -> None:
    while True:
        if config.load()['check_updates']:
            check()
        _wake.wait(EVERY)
        _wake.clear()


def set_auto(on: bool) -> bool:
    config.switch('check_updates', on)
    if on:
        _wake.set()
    return bool(on)


# ---- Kurulum ----
def target() -> Path:
    """Değiştirilecek dosya: Windows'ta .exe, macOS'ta .app klasörü."""
    here = Path(sys.executable).resolve()
    return here.parents[2] if platform_runtime.IS_MAC else here


def cannot_install() -> str:
    if not package_name():
        return 'Kaynaktan çalışan panel kendini güncelleyemez; indirme sayfasını kullan.'
    place = target()
    if platform_runtime.IS_MAC and (place.suffix != '.app' or '/AppTranslocation/' in str(place) or str(place).startswith('/Volumes/')):
        return "Güncelleyebilmek için AI Studio'yu Applications klasörüne taşıyıp oradan aç."
    if not os.access(place.parent, os.W_OK):
        return f'{place.parent} klasörüne yazma izni yok; indirme sayfasını kullan.'
    return ''


def start(version: str, finish) -> bool:
    """Kullanıcının seçtiği sürümü arka planda indirip kurar. `finish` bu uygulamayı kapatır."""
    import jobs
    blocked = cannot_install()
    if blocked:
        raise ValueError(blocked)
    item = next((v for v in state['versions'] if v['version'] == version), None)
    if not item or not item['package']:
        raise ValueError('Bu sürümün bu bilgisayara uygun paketi yok')
    if number(version) == number(VERSION):
        raise ValueError('Bu sürüm zaten açık')
    if number(version) < floor():
        raise ValueError('Zorunlu güncellemeden önceki sürümlere dönülemez')
    if jobs.active():
        raise ValueError('Süren iş var. Bitmesini bekle veya iptal et, sonra sürümü değiştir')
    with _lock:
        if state['job'] and not state['job'].get('error'):
            raise ValueError('Sürüm değişikliği zaten sürüyor')
        state['job'] = {'version': version, 'step': 'İndiriliyor', 'percent': 0, 'error': ''}
    threading.Thread(target=_run, args=(item, finish), daemon=True).start()
    return True


def _run(item: dict, finish) -> None:
    folder = platform_runtime.data_home() / 'guncelleme'
    try:
        shutil.rmtree(folder, ignore_errors=True)
        folder.mkdir(parents=True, exist_ok=True)
        file = download(item['package'], folder / package_name())
        state['job'].update(step='Deneniyor', percent=100)
        place = target()
        fresh = unpack(file, place)
        try:
            verify(fresh, item['version'], folder)
            state['job'].update(step='Yeniden açılıyor')
            swap(fresh, place)
        except BaseException:
            _delete(fresh)
            raise
        try:
            launch(place)
        except OSError:
            swap(old_copy(place), place)
            raise
    except Exception as err:
        state['job'] = {**state['job'], 'error': str(err)[:300] or type(err).__name__}
        return
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    time.sleep(1.5)  # Panel son durumu gösterebilsin
    finish()


def download(package: dict, dest: Path) -> Path:
    seen, digest = 0, hashlib.sha256()
    if package['size'] > LIMIT:
        raise ValueError('Paket beklenenden büyük')
    with fetch(package['url'], 60) as r, dest.open('wb') as out:
        while chunk := r.read(1 << 18):
            seen += len(chunk)
            if seen > LIMIT:
                raise ValueError('Paket beklenenden büyük')
            digest.update(chunk)
            out.write(chunk)
            if package['size']:
                state['job']['percent'] = min(99, seen * 100 // package['size'])
    if digest.hexdigest() != package['sha256']:
        raise ValueError('İndirilen paket doğrulanamadı (SHA-256 uyuşmuyor). Hiçbir şey değiştirilmedi')
    return dest


def unpack(file: Path, place: Path) -> Path:
    """Yeni sürümü eskisinin yanına koyar; son adımda yalnızca ad değişir."""
    fresh = place.with_name(f'.{place.stem}.yeni{place.suffix}')
    _delete(fresh)
    if platform_runtime.IS_WIN:
        shutil.copyfile(file, fresh)
        return fresh
    mount = file.parent / 'dmg'
    mount.mkdir()
    subprocess.run(['hdiutil', 'attach', '-nobrowse', '-readonly', '-noautoopen', '-mountpoint', str(mount), str(file)],
                   check=True, capture_output=True, timeout=120)
    try:
        app = next(mount.glob('*.app'))
        subprocess.run(['ditto', str(app), str(fresh)], check=True, capture_output=True, timeout=180)
    finally:
        subprocess.run(['hdiutil', 'detach', '-force', str(mount)], capture_output=True, timeout=60)
    subprocess.run(['codesign', '--verify', '--deep', '--strict', str(fresh)], check=True, capture_output=True, timeout=120)
    return fresh


def program(place: Path) -> Path:
    if platform_runtime.IS_WIN:
        return place
    return next(p for p in (place / 'Contents/MacOS').iterdir() if p.is_file())


def clean_env() -> dict[str, str]:
    """Paketin kendi ortam değişkenleri yeni sürüme geçmesin; yoksa eski sürümün dosyalarını kullanır."""
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('_PYI_', '_MEI'))}
    return {**env, 'PYINSTALLER_RESET_ENVIRONMENT': '1'}


def verify(fresh: Path, version: str, folder: Path) -> None:
    """Yeni sürüm bu bilgisayarda gerçekten açılıyor mu? Açılmazsa eskisi yerinde kalır."""
    answer = folder / 'surum.txt'
    try:
        subprocess.run([str(program(fresh)), '--check', str(answer)], env=clean_env(), timeout=90, capture_output=True)
        said = answer.read_text('utf8').strip()
    except (OSError, subprocess.TimeoutExpired):
        said = ''
    if number(said) != number(version):
        raise ValueError('Yeni sürüm bu bilgisayarda çalışmadı. Eski sürüm yerinde kaldı')


def old_copy(place: Path) -> Path:
    return place.with_name(f'.{place.stem}.eski{place.suffix}')


def swap(fresh: Path, place: Path) -> None:
    old = old_copy(place)
    if fresh == old:  # Geri al: açılamayan yeni sürümü kaldırıp eskisini yerine koy
        _delete(place)
        os.replace(old, place)
        return
    _delete(old)
    os.rename(place, old)  # Çalışan .exe silinemez ama adı değiştirilebilir
    try:
        os.rename(fresh, place)
    except OSError:
        os.rename(old, place)
        raise


def launch(place: Path) -> None:
    own: dict = {'start_new_session': True}
    if platform_runtime.IS_WIN:
        own = {'creationflags': subprocess.CREATE_NEW_PROCESS_GROUP}
    p = subprocess.Popen([str(program(place)), '--after-update'], env=clean_env(), cwd=str(place.parent),
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **own)
    p.returncode = 0  # Bilerek açık bırakılıyor


def _delete(path: Path) -> None:
    if path.is_dir() and not path.is_symlink():
        shutil.rmtree(path, ignore_errors=True)
    else:
        path.unlink(missing_ok=True)


def wait_for_previous(seconds: float = 40) -> None:
    """Güncellemeden sonra açılan sürüm, eskisinin veri klasörünü bırakmasını bekler."""
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        held = platform_runtime.lock_home()
        if held:
            held.close()
            return
        time.sleep(0.3)


def sweep() -> None:
    """Önceki güncellemeden kalan eski kopyayı siler. Eski süreç tam kapanana kadar dosya kilitli olabilir."""
    if not package_name():
        return
    left = [old_copy(target())]
    for _ in range(20):
        for p in left:
            try:
                _delete(p)
            except OSError:
                pass
        if not any(p.exists() for p in left):
            return
        time.sleep(1)


# ---- Sürüm notları (yayın iş akışı kullanır) ----
def notes(version: str, text: str | None = None) -> str:
    """SURUMLER.md içindeki bölüm. Başlıkta 'zorunlu' yazıyorsa not, zorunlu güncelleme işaretiyle başlar."""
    if text is None:
        text = (platform_runtime.code_home() / 'docs/SURUMLER.md').read_text('utf8')
    for part in re.split(r'^## ', text, flags=re.M)[1:]:
        head, _, body = part.partition('\n')
        if number(head.split()[0]) == number(version):
            return ('Zorunlu güncelleme.\n\n' if 'zorunlu' in head.casefold() else '') + body.strip() + '\n'
    raise ValueError(f'SURUMLER.md içinde {version} bölümü yok')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    tag = sys.argv[sys.argv.index('--notes') + 1]
    if number(tag) != number(VERSION):
        sys.exit(f'Etiket {tag}, updates.VERSION ise {VERSION}')
    print(notes(tag), end='')
