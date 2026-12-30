"""Masaüstü paketini derler: Windows'ta tek .exe, macOS'ta .app içeren .dmg.
Kullanım: pip install -r tools/requirements-app.txt && python tools/build_app.py
Çıktı `dist` klasörüne yazılır, açılarak denenir ve içinde kişisel bilgi aranır."""
from __future__ import annotations
import importlib.metadata, json, os, platform, plistlib, re, shutil, subprocess, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(1, str(ROOT / 'src'))
import export_public, platform_runtime
from updates import VERSION

DIST = ROOT / 'dist'
PANEL_FILES = ('web/panel.html', 'web/app.css', 'web/app.js', 'LICENSE')
MODULES = ('autopilot', 'board', 'config', 'crew', 'doctor', 'guard', 'hub', 'ideas', 'jobs', 'kit', 'ledger', 'platform_runtime',
           'project', 'providers', 'recall', 'review', 'rounds', 'checks', 'drift', 'sense', 'shots', 'speech', 'studio', 'updates')


def draw_icon(path: Path) -> None:
    from PIL import Image, ImageDraw
    k = 1024 / 24
    img = Image.new('RGBA', (1024, 1024))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((1.5 * k, 1.5 * k, 22.5 * k, 22.5 * k), 5 * k, '#1d1f23')
    for x, color in ((7, '#8fd6a8'), (12, '#f0a07c'), (17, '#8db8f5')):
        d.ellipse(((x - 2.1) * k, 9.9 * k, (x + 2.1) * k, 14.1 * k), color)
    img.save(path)


def third_party_notices() -> str:
    """Pakete giren kitaplıkların lisans metinleri."""
    out = ['AI Studio uygulamasının içinde bulunan üçüncü taraf yazılımlar\n']
    for dist in sorted(importlib.metadata.distributions(), key=lambda d: d.metadata['Name'].lower()):
        name = dist.metadata['Name']
        if not name.lower().replace('_', '-').startswith(('pywebview', 'pythonnet', 'clr-loader', 'cffi', 'pycparser', 'bottle', 'proxy-tools', 'typing-extensions', 'pyobjc', 'pyinstaller')):
            continue
        out.append(f"\n===== {name} {dist.version} · {dist.metadata.get('License-Expression') or (dist.metadata.get('License') or '').splitlines()[:1]}")
        for f in dist.files or []:
            if f.name.upper().startswith(('LICENSE', 'COPYING', 'NOTICE')) and f.locate().is_file():
                out.append(f.locate().read_text('utf8', 'replace'))
    out.append(f'\n===== Python {platform.python_version()} · PSF-2.0 · https://docs.python.org/3/license.html')
    for place in (Path(sys.base_prefix) / 'LICENSE.txt', Path(os.__file__).parent / 'LICENSE.txt'):
        if place.is_file():
            out.append(place.read_text('utf8', 'replace'))
            break
    return '\n'.join(out)


def build() -> Path:
    shutil.rmtree(DIST, ignore_errors=True)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        work = Path(tmp)
        draw_icon(work / 'simge.png')
        (work / 'UCUNCU-TARAF.txt').write_text(third_party_notices(), 'utf8')
        cmd = [
            sys.executable, '-m', 'PyInstaller', '--noconfirm', '--clean', '--log-level', 'WARN', '--windowed',
            '--name', 'AI Studio', '--icon', str(work / 'simge.png'), '--distpath', str(DIST), '--workpath', str(work / 'is'),
            '--specpath', tmp, '--paths', str(ROOT / 'src'),
            *(x for f in PANEL_FILES for x in ('--add-data', f'{ROOT / f}{os.pathsep}{Path(f).parent}')),
            '--add-data', f"{work / 'UCUNCU-TARAF.txt'}{os.pathsep}.",
            *(x for m in MODULES for x in ('--hidden-import', m)),
            *(['--onefile'] if platform_runtime.IS_WIN else ['--osx-bundle-identifier', 'io.github.aistudio.public']),
            str(ROOT / 'src/desktop.py'),
        ]
        subprocess.run(cmd, check=True, cwd=tmp)
        if platform_runtime.IS_WIN:
            target = DIST / 'AI-Studio-Windows.exe'
            os.replace(DIST / 'AI Studio.exe', target)
            return target
        app = DIST / 'AI Studio.app'
        info = app / 'Contents/Info.plist'
        data = plistlib.loads(info.read_bytes())
        data.update(CFBundleShortVersionString=VERSION, CFBundleVersion=VERSION, NSHighResolutionCapable=True,
                    NSMicrophoneUsageDescription='Sesle yazma için. Ses bu bilgisayarda yazıya çevrilir, dışarı gönderilmez.',
                    NSAppTransportSecurity={'NSAllowsLocalNetworking': True})
        info.write_bytes(plistlib.dumps(data))
        # Info.plist değiştiği için geçici (ad-hoc) imza yenilenir; imzasız uygulama Apple Silicon'da açılmaz.
        subprocess.run(['codesign', '--force', '--deep', '--sign', '-', str(app)], check=True)
        subprocess.run(['codesign', '--verify', '--deep', '--strict', str(app)], check=True)
        stage = work / 'dmg'
        stage.mkdir()
        subprocess.run(['ditto', str(app), str(stage / app.name)], check=True)
        (stage / 'Applications').symlink_to('/Applications')
        kind = 'Apple-Silicon' if platform.machine() == 'arm64' else 'Intel'
        target = DIST / f'AI-Studio-Mac-{kind}.dmg'
        subprocess.run(['hdiutil', 'create', '-volname', 'AI Studio', '-srcfolder', str(stage), '-format', 'UDZO', '-ov', str(target)], check=True)
        return target


def scan(target: Path) -> list[str]:
    """Paketin açılmış içeriğinde kişisel sözcük ve derleyen kişinin klasör yolunu arar."""
    words = export_public.forbidden_words(ROOT)
    found = []

    def look(name: str, raw: bytes):
        # Windows dosyaları metni UTF-16 da saklar: harflerin arasındaki sıfır baytı kaldırılarak ikinci kez bakılır.
        if any(w.search(text) for text in (raw.decode('latin-1'), re.sub(rb'([\x20-\x7e])\x00', rb'\1', raw).decode('latin-1')) for w in words):
            found.append(name)
    if platform_runtime.IS_WIN:
        from PyInstaller.archive.readers import CArchiveReader
        look(target.name, target.read_bytes())
        box = CArchiveReader(str(target))
        for name in box.toc:
            look(name, box.extract(name))
            if name.endswith('.pyz'):
                inner = box.open_embedded_archive(name)
                import marshal
                for mod in inner.toc:
                    code = inner.extract(mod)
                    look(mod, marshal.dumps(code) if code else b'')
    else:
        for f in (DIST / 'AI Studio.app').rglob('*'):
            if f.is_file() and not f.is_symlink():
                look(f.name, f.read_bytes())
    return found


def try_out(target: Path) -> dict:
    """Paketi temiz bir veri klasörüyle gerçekten açar."""
    program = target if platform_runtime.IS_WIN else DIST / 'AI Studio.app/Contents/MacOS/AI Studio'
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        result = Path(tmp) / 'sonuc.json'
        env = {**os.environ, 'AI_STUDIO_HOME': str(Path(tmp) / 'veri')}
        shot = os.environ.get('AI_STUDIO_SCREENSHOT')
        if shot and platform_runtime.IS_MAC:
            env['AI_STUDIO_TEST_HOLD'] = '6'
        p = subprocess.Popen([str(program), '--self-test', str(result)], env=env)
        try:
            if 'AI_STUDIO_TEST_HOLD' in env:
                subprocess.run(['sleep', '20'])
                subprocess.run(['screencapture', '-x', shot])
            p.wait(120)
        finally:
            if p.poll() is None:
                p.kill()
        log = Path(tmp) / 'veri/uygulama.log'
        if not result.is_file():
            return {'ok': False, 'log': log.read_text('utf8', 'replace')[-3000:] if log.is_file() else 'günlük yok'}
        return json.loads(result.read_text('utf8'))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    made = build()
    leaks = scan(made)
    print('Paket:', made.name, f'{made.stat().st_size / 1e6:.1f} MB')
    print('Kişisel bilgi taraması:', leaks or 'temiz')
    outcome = try_out(made)
    print(json.dumps(outcome, ensure_ascii=False, indent=1))
    raise SystemExit(0 if outcome['ok'] and not leaks else 1)
