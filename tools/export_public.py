"""İzin listeli (allowlist) Public sürüm doğrulayıcı, SHA-256 manifest üretici ve sızıntı tarayıcı.
Dosyaları ve Git geçmişinin tamamını tarar. Bulguda sözcüğün kendisini değil yalnızca yerini raporlar."""
from __future__ import annotations
import contextlib, getpass, hashlib, json, os, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(1, str(ROOT / 'src'))
import platform_runtime

MANIFEST = 'tools/export_manifest.json'
ALLOWLIST = {
    '.gitattributes',
    '.github/workflows/app.yml',
    '.github/workflows/test.yml',
    '.gitignore',
    'Baslat.cmd',
    'Baslat.command',
    'LICENSE',
    'README.md',
    'docs/CONTRIBUTING.md',
    'docs/SECURITY.md',
    'docs/SURUMLER.md',
    'docs/kalite/01-internet-kod-inceleme.md',
    'docs/kalite/01-internet-qa.md',
    'docs/kalite/02-calistir-kod-inceleme.md',
    'docs/kalite/02-calistir-qa.md',
    'docs/kalite/03-ajan-yetkisi-kod-inceleme.md',
    'docs/kalite/03-ajan-yetkisi-qa.md',
    'docs/kalite/04-suren-konusma-kod-inceleme.md',
    'docs/kalite/04-suren-konusma-qa.md',
    'docs/kalite/05-hizli-gorev-kod-inceleme.md',
    'docs/kalite/05-hizli-gorev-qa.md',
    'docs/kalite/06-araya-girme-ve-sira-kod-inceleme.md',
    'docs/kalite/06-araya-girme-ve-sira-qa.md',
    'docs/kalite/07-satir-yorumu-ve-surumler-kod-inceleme.md',
    'docs/kalite/07-satir-yorumu-ve-surumler-qa.md',
    'docs/kalite/08-paralel-is-kod-inceleme.md',
    'docs/kalite/08-paralel-is-qa.md',
    'docs/kalite/09-canli-adimlar-kod-inceleme.md',
    'docs/kalite/09-canli-adimlar-qa.md',
    'docs/kalite/10-token-sayaci-kod-inceleme.md',
    'docs/kalite/10-token-sayaci-qa.md',
    'docs/kalite/11-terminal-kod-inceleme.md',
    'docs/kalite/11-terminal-qa.md',
    'docs/kalite/12-onizleme-kod-inceleme.md',
    'docs/kalite/12-onizleme-qa.md',
    'docs/kalite/13-telefon-kod-inceleme.md',
    'docs/kalite/13-telefon-qa.md',
    'docs/kalite/14-menu-ve-takilan-test-kod-inceleme.md',
    'docs/kalite/14-menu-ve-takilan-test-qa.md',
    'docs/kalite/15-proje-karti-kod-inceleme.md',
    'docs/kalite/15-proje-karti-qa.md',
    'docs/kalite/16-sag-panel-kod-inceleme.md',
    'docs/kalite/16-sag-panel-qa.md',
    'docs/kalite/17-bildirim-ve-uyanik-tutma-kod-inceleme.md',
    'docs/kalite/17-bildirim-ve-uyanik-tutma-qa.md',
    'docs/kalite/18-ayarlar-ve-karar-izi-kod-inceleme.md',
    'docs/kalite/18-ayarlar-ve-karar-izi-qa.md',
    'docs/kalite/19-kaldigim-yer-ve-karar-izi-kod-inceleme.md',
    'docs/kalite/19-kaldigim-yer-ve-karar-izi-qa.md',
    'docs/kalite/20-gercek-is-denemesi-kod-inceleme.md',
    'docs/kalite/20-gercek-is-denemesi-qa.md',
    'docs/kalite/21-tasarim-sadelestirme-kod-inceleme.md',
    'docs/kalite/21-tasarim-sadelestirme-qa.md',
    'docs/kalite/README.md',
    'src/autopilot.py',
    'src/runner.py',
    'src/terminal.py',
    'src/board.py',
    'src/awake.py',
    'src/trail.py',
    'src/card.py',
    'src/notify.py',
    'src/checks.py',
    'src/config.py',
    'src/crew.py',
    'src/desktop.py',
    'src/doctor.py',
    'src/drift.py',
    'src/guard.py',
    'src/hub.py',
    'src/ideas.py',
    'src/jobs.py',
    'src/kit.py',
    'src/later.py',
    'src/ledger.py',
    'src/phone.py',
    'src/platform_runtime.py',
    'src/project.py',
    'src/providers.py',
    'src/recall.py',
    'src/review.py',
    'src/roles.py',
    'src/rounds.py',
    'src/sense.py',
    'src/shell.py',
    'src/shots.py',
    'src/speech.py',
    'src/studio.py',
    'src/updates.py',
    'studio.py',
    'tests/test_public_clean.py',
    'tests/test_runtime_and_providers.py',
    'tools/build_app.py',
    'tools/export_manifest.json',
    'tools/export_public.py',
    'tools/requirements-app.txt',
    'web/app.css',
    'web/app.js',
    'web/panel.html',
}

SECRET_PATTERNS = [
    ('özel anahtar bloğu', re.compile(r'-----BEGIN (?:[A-Z]+ )*PRIVATE KEY')),
    ('API veya erişim anahtarı', re.compile(
        r'\bAKIA[0-9A-Z]{16}\b|\bgh[pousr]_\w{30,}|\bgithub_pat_\w{30,}|'
        r'\bsk-(?:proj-|ant-)?[\w-]{24,}|\bAIza[\w-]{30,}|\bxox[baprs]-[\w-]{10,}|'
        r'\beyJ[\w-]{10,}\.eyJ[\w-]{10,}\.[\w-]{10,}'
    )),
    ('kişisel mutlak kullanıcı yolu', re.compile(r'(?i)[a-z]:[\\/]+users[\\/]+[\w.-]+|/users/[\w.-]+|/home/[\w.-]+')),
    ('OneDrive klasör yolu', re.compile(r'(?i)onedrive[\\/]+\w+')),
    ('e-posta adresi', re.compile(r'[\w.+-]+@[\w-]+(?:\.[\w-]+)*\.[a-z]{2,}', re.I)),
]
# Yalnızca bu yer tutucular çıkarılır; satırın kalanı yine taranır.
PLACEHOLDERS = re.compile(r'(?:\d+\+)?[\w-]+@users\.noreply\.github\.com|\bnoreply@github\.com', re.I)
GENERIC_NAMES = {
    'admin', 'administrator', 'agent', 'claude', 'codex', 'default', 'gemini', 'github', 'guest', 'home', 'maintainer',
    'public', 'root', 'runner', 'runneradmin', 'studio', 'test', 'ubuntu', 'user', 'users', 'vagrant', 'python',
}


def _git(root: Path, *args: str, stdin: bytes | None = None) -> bytes:
    """Git çıktısı. Git yoksa veya klasör depo değilse hata verir; tarama sessizce atlanmaz."""
    r = subprocess.run(['git', '-C', str(root), *args], input=stdin, stdin=None if stdin is not None else subprocess.DEVNULL,
                       capture_output=True, timeout=60)
    if r.returncode:
        raise OSError(r.stderr.decode('utf8', 'replace').strip()[:200])
    return r.stdout


def forbidden_words(root: Path = ROOT) -> list[re.Pattern]:
    """Aranacak kişisel sözcükler. Depoya hiçbir biçimde yazılmaz (kısa adların özeti bile kaba kuvvetle çözülür):
    .git/info/forbidden-words dosyasından ve bu bilgisayarın kullanıcı/Git kimliğinden okunur."""
    words, own = set(), {Path.home().name}
    with contextlib.suppress(OSError, KeyError, ImportError):
        own.add(getpass.getuser())
    if (root / '.git').exists():
        for key in ('user.name', 'user.email'):
            with contextlib.suppress(OSError, subprocess.SubprocessError):
                own.add(_git(root, 'config', '--get', key).decode('utf8', 'replace').strip())
        with contextlib.suppress(OSError):
            words |= set((root / '.git/info/forbidden-words').read_text('utf8').split())
    parts = {p for w in own if 'noreply' not in w for p in (w, w.split('@')[0])}
    own = {w for w in parts if len(w) >= 4 and w.casefold() not in GENERIC_NAMES and w != 'AI Studio Maintainer'}
    return [re.compile(re.escape(w), re.I) for w in sorted(words)] + [
        re.compile(rf'(?<!\w){re.escape(w)}(?!\w)', re.I) for w in sorted(own)]


def scan_text(text: str, words: list[re.Pattern]) -> list[tuple[int, str]]:
    """(satır, sorun) listesi. Bulunan sözcüğün kendisi raporlanmaz."""
    found = []
    for idx, line in enumerate(text.splitlines(), 1):
        if any(w.search(line) for w in words):
            found.append((idx, 'yasaklı kişisel sözcük'))
        clean = PLACEHOLDERS.sub('', line)
        found += [(idx, label) for label, pattern in SECRET_PATTERNS if pattern.search(clean)]
    return found


def scan_history(root: Path, words: list[re.Pattern]) -> list[str]:
    """Bütün dallardaki commit kimliklerini, mesajları, dosya adlarını ve eski dosya içeriklerini tarar."""
    issues = []
    for line in _git(root, 'log', '--all', '--format=%h%x09%an%x09%ae%x09%cn%x09%ce').decode('utf8', 'replace').splitlines():
        commit, *who = line.split('\t')
        if any(w.search(x) for x in who for w in words) or any(PLACEHOLDERS.sub('', x) for x in who[1::2]):
            issues.append(f'commit {commit}: yazar veya gönderen kişisel kimlik içeriyor')
    objects = dict((x + ' ').split(' ', 1) for x in _git(root, 'rev-list', '--all', '--objects').decode('utf8', 'replace').splitlines())
    raw = _git(root, 'cat-file', '--batch', stdin='\n'.join(objects).encode())
    at = 0
    while at < len(raw):
        end = raw.index(b'\n', at)
        oid, kind, size = raw[at:end].decode().split()
        body = raw[end + 1:end + 1 + int(size)]
        at = end + 2 + int(size)
        name = objects.get(oid, '').strip()
        if any(w.search(name) for w in words):
            issues.append(f'nesne {oid[:10]}: dosya adında yasaklı kişisel sözcük')
        if kind == 'tree':
            continue
        if b'\0' in body:
            issues.append(f'nesne {oid[:10]} ({name}): ikili dosya')
        issues += [f'{kind} {oid[:10]} ({name}):{idx}: {label}' for idx, label in scan_text(body.decode('utf8', 'replace'), words)]
    return issues


def scan_directory(root: Path = ROOT) -> list[str]:
    """Klasördeki tüm dosyaları ve Git geçmişini izin listesi, bağlantı ve sızıntı kurallarına göre denetler."""
    issues: list[str] = []
    seen: set[str] = set()
    words = forbidden_words(root)
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        base = Path(dirpath)
        for d in list(dirnames):
            if platform_runtime.is_link_or_junction(base / d):
                issues.append(f'{(base / d).relative_to(root).as_posix()}: sembolik bağlantı veya junction yasak')
                dirnames.remove(d)
            elif d == '__pycache__' or d in ('.git', 'dist') and base == root:
                dirnames.remove(d)
        for fname in filenames:
            path = base / fname
            rel = path.relative_to(root).as_posix()
            if rel == '.git':  # git worktree
                continue
            if platform_runtime.is_link_or_junction(path):
                issues.append(f'{rel}: sembolik bağlantı yasak')
                continue
            seen.add(rel)
            if rel not in ALLOWLIST:
                issues.append(f'{rel}: izin listesinde (ALLOWLIST) olmayan dosya')
                continue
            try:
                text = path.read_text('utf8')
            except UnicodeDecodeError:
                issues.append(f'{rel}: ikili (binary) veya UTF-8 olmayan dosya public depoya giremez')
                continue
            issues += [f'{rel}:{idx}: {label}' for idx, label in scan_text(text, words)]
    issues += [f'{m}: izin listesindeki zorunlu dosya eksik' for m in sorted(ALLOWLIST - seen - {MANIFEST})]
    if (root / '.git').exists():
        try:
            issues += scan_history(root, words)
        except (OSError, ValueError, subprocess.SubprocessError) as err:
            issues.append(f'Git geçmişi taranamadı: {err}')
    return issues


def write_manifest(root: Path = ROOT) -> Path:
    """Sızıntı taraması temizse tüm izinli dosyaların SHA-256 manifestini üretir."""
    issues = scan_directory(root)
    if issues:
        raise ValueError('Sızıntı veya izin listesi hatası:\n' + '\n'.join(issues))
    files_meta = {}
    for rel_path in sorted(ALLOWLIST - {MANIFEST}):
        p = root / rel_path
        raw = p.read_bytes()
        files_meta[rel_path] = {
            'sha256': hashlib.sha256(raw).hexdigest(),
            'bytes': len(raw),
        }
    manifest = {
        'package': 'ai-studio-public',
        'edition': 'V1.0-public',
        'file_count': len(files_meta),
        'files': files_meta,
    }
    out = root / MANIFEST
    platform_runtime.atomic_write(out, (json.dumps(manifest, indent=2, ensure_ascii=False) + '\n').encode('utf8'))
    return out


if __name__ == '__main__':
    if '--manifest' in sys.argv[1:]:
        target = write_manifest()
        print('Manifest güncellendi:', target.relative_to(ROOT).as_posix())
    else:
        found = scan_directory()
        if found:
            for item in found:
                print('HATA:', item, file=sys.stderr)
            raise SystemExit(1)
        print('Temiz: izin listesi ve gizlilik taraması geçti.')
