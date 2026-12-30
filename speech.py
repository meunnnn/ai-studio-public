"""Sesle yazma. Ses bu bilgisayarda metne çevrilir (whisper.cpp), dışarı gönderilmez."""
from __future__ import annotations
import array, io, math, os, re, shutil, subprocess, sys, tempfile, threading, wave
from pathlib import Path
import kit, platform_runtime

busy = threading.Lock()
HINT = 'AI Studio için Türkçe istek: düğme, arka plan, koyu gri, renk, görsel, video, ekran, dosya, arayüz, Claude, Codex, Gemini.'
# Model sessizlikte eğitim verisinden kalma altyazı imzaları uydurabilir.
INVENTED = re.compile(r'^\W*(altyaz[ıi]\s*(m\.?\s*k\.?)?|izlediğiniz için teşekkür(ler| ederim)|abone ol(un|mayı unutmayın)?)\W*$', re.I)


def program() -> str:
    own = kit.home() / 'ses/whisper' / ('whisper-cli.exe' if platform_runtime.IS_WIN else 'whisper-cli')
    if own.is_file():
        return str(own)
    platform_runtime.ensure_search_path()  # Finder'dan açılan uygulama Homebrew klasörünü görmez
    return shutil.which('whisper-cli') or ''


def model() -> Path:
    return kit.home() / 'ses/model.bin'


def ready() -> bool:
    return bool(program()) and model().is_file()


def missing_tool() -> str:
    """Panelin kendisinin kuramadığı araç için yapılacak iş."""
    if program() or platform_runtime.IS_WIN:
        return ''
    return 'brew install whisper-cpp' if platform_runtime.IS_MAC else 'whisper.cpp (whisper-cli) kur'


def loud(samples) -> float:
    """En gürültülü 0,1 saniyenin gücü. Sessiz kayıt modele hiç gitmez."""
    return max((math.sqrt(sum(v * v for v in samples[i:i + 1600:4]) / 400) for i in range(0, max(1, len(samples) - 1599), 1600)), default=0)


def write(raw: bytes) -> str:
    if not ready():
        raise ValueError('Sesle yazma kurulu değil')
    try:
        with wave.open(io.BytesIO(raw)) as w:
            shape = (w.getnchannels(), w.getsampwidth(), w.getframerate())
            seconds = w.getnframes() / w.getframerate()
            data = w.readframes(w.getnframes())
    except (wave.Error, EOFError, ZeroDivisionError):
        raise ValueError('Ses kaydı okunamadı')
    if shape != (1, 2, 16000):
        raise ValueError('Ses kaydı biçimi uygun değil')
    if len(data) < round(seconds * 16000) * 2:
        raise ValueError('Ses kaydı yarım kaldı')
    if not 0.3 <= seconds <= 300:
        raise ValueError('Kayıt 5 dakikayı geçemez' if seconds > 300 else 'Kayıt çok kısa')
    samples = array.array('h', data)
    if sys.byteorder == 'big':
        samples.byteswap()
    if loud(samples) < 120:
        return ''
    if not busy.acquire(timeout=60):
        raise ValueError('Önceki ses kaydı hâlâ işleniyor')
    try:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:  # Kayıt iş bitince silinir
            sound = Path(tmp) / 'ses.wav'
            with wave.open(str(sound), 'wb') as w:  # Kısa sessizlik, son kelimenin kesilmesini önler
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(16000)
                w.writeframes(bytes(6400) + data + bytes(19200))
            tool = program()
            cmd = [tool, '-m', str(model()), '-f', str(sound), '-l', 'tr', '-t', str(max(4, (os.cpu_count() or 8) // 2)),
                   '-nt', '-np', '-sns', '--prompt', HINT]
            if seconds < 22:  # Kısa kayıtta 30 saniyelik pencereyi bekletmez. Pencere darsa model aynı cümleyi yineler
                cmd += ['-ac', str(max(768, int(seconds * 50) + 400))]
            quiet = getattr(subprocess, 'CREATE_NO_WINDOW', 0) | getattr(subprocess, 'BELOW_NORMAL_PRIORITY_CLASS', 0)
            try:
                p = subprocess.run(cmd, cwd=Path(tool).parent, stdin=subprocess.DEVNULL, capture_output=True, timeout=max(90, seconds * 4), creationflags=quiet)
            except subprocess.TimeoutExpired:
                raise ValueError('Ses zamanında çevrilemedi, daha kısa kaydet')
        if p.returncode:
            raise ValueError(f'Ses çevrilemedi (kod {p.returncode})')
        text = ' '.join(p.stdout.decode('utf8', 'replace').split())
        return '' if INVENTED.match(text) else text
    finally:
        busy.release()
