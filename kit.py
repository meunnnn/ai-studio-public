"""İsteğe bağlı ek paketler: yalnızca kullanıcı isteyince indirilen yerel modeller ve araçlar.
Her dosyanın adresi ve SHA-256 özeti burada sabittir; özeti tutmayan dosya kullanılmaz."""
from __future__ import annotations
import hashlib, os, platform, shutil, threading, urllib.request, zipfile
from pathlib import Path
import platform_runtime

HUB = 'https://huggingface.co/'
WHISPER = ('https://github.com/ggml-org/whisper.cpp/releases/download/b5907/whisper-blas-bin-x64.zip',
           '98a4691eb23a3a2afe91b0773bea5b2b4bcd5e7432a49e588724e84268711f11', 21955392)
FILES = {
    'ses': {
        'ses/model.bin': (HUB + 'ggerganov/whisper.cpp/resolve/5359861c739e955e79d9a303bcbc70fb988958b1/ggml-large-v3-turbo-q5_0.bin',
                          '394221709cd5ad1f40c46e6031ca61bce88931e6e088c188294c6d5a55ffa7e2', 574041195),
    },
}
state: dict[str, dict] = {}
_lock = threading.Lock()


def home() -> Path:
    return platform_runtime.data_home() / 'ekler'


def files(name: str) -> dict:
    need = dict(FILES[name])
    if name == 'ses' and platform_runtime.IS_WIN and platform.machine().upper() in ('AMD64', 'X86_64'):
        need['ses/whisper.zip'] = WHISPER
    return need


def size(name: str) -> int:
    return sum(f[2] for f in files(name).values())


def start(name: str) -> bool:
    """Eksik dosyaları arka planda indirir."""
    if name not in FILES:
        raise ValueError('Bilinmeyen ek paket')
    with _lock:
        if state.get(name, {}).get('busy'):
            raise ValueError('Bu paket zaten indiriliyor')
        state[name] = {'busy': True, 'percent': 0, 'error': ''}
    threading.Thread(target=_run, args=(name,), daemon=True).start()
    return True


def _run(name: str) -> None:
    try:
        need = files(name)
        total, done = size(name), 0
        if shutil.disk_usage(platform_runtime.data_home()).free < total * 1.3:
            raise ValueError(f'Diskte yeterli yer yok ({total // 1_000_000} MB gerekiyor)')
        for spot, (url, digest, length) in need.items():
            dest = home() / spot
            mark = dest.with_suffix('.tamam')
            if not mark.is_file():
                fetch(url, digest, length, dest, lambda n: state[name].update(percent=min(99, (done + n) * 100 // total)))
                if dest.suffix == '.zip':
                    unzip(dest, dest.with_suffix(''))
                    dest.unlink()
                mark.write_text(digest, 'utf8')
            done += length
        state[name] = {'busy': False, 'percent': 100, 'error': ''}
    except (OSError, ValueError, zipfile.BadZipFile) as err:
        state[name] = {'busy': False, 'percent': 0, 'error': str(err)[:200] or type(err).__name__}


def fetch(url: str, digest: str, length: int, dest: Path, told) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    part, seen, sha = dest.with_suffix('.yarim'), 0, hashlib.sha256()
    req = urllib.request.Request(url, headers={'User-Agent': 'AI-Studio'})
    try:
        with (urllib.request.urlopen(req, timeout=60, context=platform_runtime.tls_context() if url.startswith('https:') else None) as r,
              part.open('wb') as out):
            while chunk := r.read(1 << 20):
                seen += len(chunk)
                if seen > length:
                    break
                sha.update(chunk)
                out.write(chunk)
                told(seen)
        if seen != length or sha.hexdigest() != digest:
            raise ValueError('İndirilen dosya doğrulanamadı')
        os.replace(part, dest)
    finally:
        part.unlink(missing_ok=True)


def unzip(file: Path, folder: Path) -> None:
    """Arşivdeki dosyaları alt klasörsüz çıkarır; arşivdeki yollar klasörün dışına çıkamaz."""
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    with zipfile.ZipFile(file) as z:
        for item in z.infolist():
            name = Path(item.filename.replace('\\', '/')).name
            if not item.is_dir() and name:
                with z.open(item) as src, (folder / name).open('wb') as out:
                    shutil.copyfileobj(src, out)


def view() -> dict:
    import speech
    return {'ses': {'ready': speech.ready(), 'size': size('ses'), 'need': speech.missing_tool(), **state.get('ses', {})}}
