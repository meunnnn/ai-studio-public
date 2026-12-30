"""İsteğe bağlı ek paketler: yalnızca kullanıcı isteyince indirilen yerel modeller ve araçlar.
Her dosyanın adresi ve SHA-256 özeti burada sabittir; özeti tutmayan dosya kullanılmaz."""
from __future__ import annotations
import hashlib, os, platform, shutil, tarfile, threading, urllib.request, zipfile
from pathlib import Path
import platform_runtime

HUB = 'https://huggingface.co/'
WHISPER = ('https://github.com/ggml-org/whisper.cpp/releases/download/b5907/whisper-blas-bin-x64.zip',
           '98a4691eb23a3a2afe91b0773bea5b2b4bcd5e7432a49e588724e84268711f11', 21955392)
LLAMA = 'https://github.com/ggml-org/llama.cpp/releases/download/b13837/llama-b13837-bin-'
SERVER = {  # Dil modelini çalıştıran program: (Windows mu, işlemci) -> dosya
    (True, 'x64'): ('anlam/llama.zip', LLAMA + 'win-cpu-x64.zip', '34849d991854bd5c1fe021415e14e872ff58152adc56b51ac91d1e5d3fbe7883', 27825826),
    (True, 'arm64'): ('anlam/llama.zip', LLAMA + 'win-cpu-arm64.zip', '7b337da3b8fe9fe7797983620bad1f10d8dd71469afa600f89c498cb49d77638', 15647341),
    (False, 'arm64'): ('anlam/llama.tgz', LLAMA + 'macos-arm64.tar.gz', 'b43bb212f0c573e2912521107c1ab6cabb42ea26773da54722c3e62f9c7b2814', 17971751),
}
FILES = {
    'ses': {
        'ses/model.bin': (HUB + 'ggerganov/whisper.cpp/resolve/5359861c739e955e79d9a303bcbc70fb988958b1/ggml-large-v3-turbo-q5_0.bin',
                          '394221709cd5ad1f40c46e6031ca61bce88931e6e088c188294c6d5a55ffa7e2', 574041195),
    },
    'anlam': {
        'anlam/model.gguf': (HUB + 'nomic-ai/nomic-embed-text-v2-moe-GGUF/resolve/ffbcf4c99e5d617dda10ec8c0e9f75754b0cbb80/nomic-embed-text-v2-moe.Q4_K_M.gguf',
                             'b5fb2811647b8ef461519a68a3bf67014a84a66a130c8a2af9413ff9f06d3f22', 344120288),
    },
}
state: dict[str, dict] = {}
_lock = threading.Lock()


def home() -> Path:
    return platform_runtime.data_home() / 'ekler'


def server() -> tuple | None:
    if not (platform_runtime.IS_WIN or platform_runtime.IS_MAC):
        return None
    chip = {'AMD64': 'x64', 'X86_64': 'x64', 'ARM64': 'arm64', 'AARCH64': 'arm64'}.get(platform.machine().upper())
    return SERVER.get((platform_runtime.IS_WIN, chip))


def files(name: str) -> dict:
    need = dict(FILES[name])
    if name == 'anlam' and server():
        need[server()[0]] = server()[1:]
    if name == 'ses' and platform_runtime.IS_WIN and platform.machine().upper() in ('AMD64', 'X86_64'):
        need['ses/whisper.zip'] = WHISPER
    return need


def size(name: str) -> int:
    return sum(f[2] for f in files(name).values())


def start(name: str) -> bool:
    """Eksik dosyaları arka planda indirir."""
    if name not in FILES:
        raise ValueError('Bilinmeyen ek paket')
    if name == 'anlam' and not server():
        raise ValueError('Anlamına göre arama bu bilgisayarda desteklenmiyor')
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
                if dest.suffix in ('.zip', '.tgz'):
                    unzip(dest, dest.with_suffix(''))
                    dest.unlink()
                mark.write_text(digest, 'utf8')
            done += length
        state[name] = {'busy': False, 'percent': 100, 'error': ''}
    except (OSError, ValueError, zipfile.BadZipFile, tarfile.TarError) as err:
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
    if file.suffix == '.tgz':
        with tarfile.open(file) as t:
            links = []
            for item in t:
                name = Path(item.name).name
                if item.isfile() and name:
                    with t.extractfile(item) as src, (folder / name).open('wb') as out:
                        shutil.copyfileobj(src, out)
                    (folder / name).chmod(0o755 if item.mode & 0o100 else 0o644)
                elif item.issym() and name:  # Kitaplık adları: yalnızca aynı klasördeki dosyaya
                    links.append((folder / name, Path(item.linkname).name))
            for spot, to in links:
                spot.symlink_to(to)
        return
    with zipfile.ZipFile(file) as z:
        for item in z.infolist():
            name = Path(item.filename.replace('\\', '/')).name
            if not item.is_dir() and name:
                with z.open(item) as src, (folder / name).open('wb') as out:
                    shutil.copyfileobj(src, out)


def view() -> dict:
    import sense, speech
    return {'ses': {'ready': speech.ready(), 'size': size('ses'), 'need': speech.missing_tool(), **state.get('ses', {})},
            'anlam': {'ready': sense.ready(), 'size': size('anlam'), 'need': '', 'able': server() is not None, **state.get('anlam', {})}}
