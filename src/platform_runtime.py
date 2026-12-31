"""Çapraz platform çalışma katmanı (Windows, macOS, Linux).
Süreç ağacı yönetimi, Finder/Explorer PATH keşfi, yetim süreç temizliği ve güvenli yerel dosya izinleri."""
from __future__ import annotations
import contextlib, getpass, hashlib, json, os, platform, re, shutil, signal, ssl, stat, subprocess, sys, tempfile, threading, time
from pathlib import Path

APP_ID = 'ai-studio-public'
IS_WIN = os.name == 'nt'
IS_MAC = sys.platform == 'darwin'
SYSTEM_NAME = 'Windows' if IS_WIN else ('macOS' if IS_MAC else platform.system() or 'Linux')


def code_home() -> Path:
    """Projenin ana klasörü (web/, docs/ ve README'nin yanı); indirilen uygulamada paketin açıldığı yer."""
    return Path(getattr(sys, '_MEIPASS', '') or Path(__file__).resolve().parent.parent)


def data_home() -> Path:
    """Kullanıcı verisi ve yerel anahtarların tutulduğu yalıtılmış klasör.
    Kod deposunun ve varsa özel geliştirme kurulumunun (~/.ai-studio) dışındadır."""
    override = os.environ.get('AI_STUDIO_HOME', '').strip()
    base = Path(override).expanduser().absolute() if override else (Path.home() / '.ai-studio-public')
    base.mkdir(parents=True, exist_ok=True)
    return base


def unseen() -> None:
    """Windows'ta alt süreçlerin konsol penceresi açmasını engeller; macOS/Linux'ta değişiklik yapmaz."""
    if not IS_WIN:
        return
    if getattr(subprocess.Popen, '_studio_unseen', False):
        return
    base_init = subprocess.Popen.__init__
    own = getattr(subprocess, 'DETACHED_PROCESS', 0) | getattr(subprocess, 'CREATE_NEW_CONSOLE', 0)
    no_win = getattr(subprocess, 'CREATE_NO_WINDOW', 0)

    def init(self, *a, creationflags=0, **k):
        flags = creationflags if (creationflags & own) else (creationflags | no_win)
        base_init(self, *a, creationflags=flags, **k)

    init._studio_unseen = True
    subprocess.Popen.__init__ = init


def extra_search_dirs() -> list[Path]:
    """macOS Finder (.command) ve Windows masaüstü başlatıcılarında eksik kalabilen CLI dizinleri."""
    home = Path.home()
    candidates: list[Path] = []
    if IS_WIN:
        local = Path(os.environ.get('LOCALAPPDATA', '') or (home / 'AppData/Local'))
        roaming = Path(os.environ.get('APPDATA', '') or (home / 'AppData/Roaming'))
        candidates.extend([
            roaming / 'npm',
            local / 'Programs/claude',
            local / 'AnthropicClaude',
            local / 'agy/bin',
            home / '.local/bin',
            home / '.cargo/bin',
            home / '.volta/bin',
        ])
        candidates.extend(_newest_first(local.glob('OpenAI/Codex/bin/*')))
    else:
        candidates.extend([
            Path('/opt/homebrew/bin'),
            Path('/usr/local/bin'),
            home / '.local/bin',
            home / '.npm-global/bin',
            home / 'Library/pnpm',
            home / '.bun/bin',
            home / '.cargo/bin',
            home / '.volta/bin',
            home / '.claude/local',
            Path('/opt/local/bin'),
        ])
        candidates.extend(_newest_first((home / '.nvm/versions/node').glob('*/bin'))[:3])
    return [d for d in candidates if d.is_dir()]


def _newest_first(folders) -> list[Path]:
    def changed(p: Path) -> float:
        try:
            return p.stat().st_mtime
        except OSError:
            return 0.0
    return sorted(folders, key=changed, reverse=True)


def ensure_search_path() -> str:
    """Bilinen CLI kurulum yollarını PATH'in sonuna ekler; kullanıcının kendi PATH sırası hep önce gelir."""
    current = os.environ.get('PATH', '')
    parts = [p for p in current.split(os.pathsep) if p]
    seen = {os.path.normcase(os.path.normpath(p)) for p in parts}
    for folder in extra_search_dirs():
        norm = os.path.normcase(os.path.normpath(str(folder)))
        if norm not in seen:
            parts.append(str(folder))
            seen.add(norm)
    os.environ['PATH'] = os.pathsep.join(parts)
    return os.environ['PATH']


CLI_CANDIDATES = {
    'Claude': ['claude'],
    'Codex': ['codex'],
    'Gemini': ['agy', 'gemini'],  # Antigravity CLI; eski Gemini CLI yalnızca kurumsal hesaplarda çalışır
}
_found: dict = {}


def find_cli(agent: str, custom_path: str = '') -> str | None:
    """Ajanın yerel CLI dosyasını bulur. Panel saniyede bir sorduğu için sonuç 5 saniye saklanır."""
    key = (agent, custom_path)
    hit = _found.get(key)
    if hit and time.monotonic() - hit[0] < 5 and (hit[1] is None or os.path.isfile(hit[1])):
        return hit[1]
    path = _locate_cli(agent, custom_path)
    _found[key] = (time.monotonic(), path)
    return path


def _locate_cli(agent: str, custom_path: str) -> str | None:
    ensure_search_path()
    if custom_path:
        p = Path(custom_path).expanduser()
        if p.is_file():
            return str(p.absolute())
        found = shutil.which(custom_path)
        if found:
            return found
        return None
    for binary in CLI_CANDIDATES.get(agent, [agent.lower()]):
        found = shutil.which(binary)
        if found:
            return found
    return None


def is_agy(binary: str) -> bool:
    """Bulunan Gemini aracı Antigravity CLI mı, yoksa eski Gemini CLI mı?"""
    return Path(binary).stem.lower().startswith(('agy', 'antigravity'))


def probe_cli_version(binary_path: str, timeout: float = 6.0) -> str:
    """Bulunan CLI aracının sürüm satırını salt-okunur olarak doğrular."""
    if not binary_path:
        return ''
    try:
        r = subprocess.run(
            [binary_path, '--version'],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            encoding='utf8',
            errors='replace',
            timeout=timeout,
            env=isolated_cli_env(),
        )
        line = ' '.join(((r.stdout or '') + ' ' + (r.stderr or '')).strip().splitlines()[:1]).strip()
        return line[:120] if r.returncode == 0 and line else ''
    except (OSError, subprocess.SubprocessError):
        return ''


API_ENV_PATTERN = re.compile(
    r'^(?:OPENAI_|ANTHROPIC_|GEMINI_API_KEY|GOOGLE_API_KEY|GOOGLE_GENAI_USE_|CLAUDE_CODE_USE_|CODEX_API_KEY)',
    re.I,
)
# Panel bir Claude Code oturumundan başlatılırsa o oturumun değişkenleri alt sürece geçmemeli.
# Kullanıcının kalıcı ayarları (yapılandırma klasörü, abonelik belirteci, Git Bash yolu) korunur.
# _PYI_: paketlenmiş uygulamanın kendi değişkenleri; Python ile yazılmış CLI'leri şaşırtır.
NESTED_ENV_PATTERN = re.compile(r'^(?:CLAUDE(?!_CONFIG_DIR$|_CODE_OAUTH_TOKEN$|_CODE_GIT_BASH_PATH$)|_PYI_|_MEI)', re.I)


def used_model(agent: str, session: str) -> str:
    """CLI'nin bu oturumda gerçekten kullandığı model. Codex ve Antigravity bunu yanıtta değil kendi oturum kaydında yazar."""
    if not re.fullmatch(r'[\w-]{8,64}', session or ''):
        return ''
    try:
        if agent == 'Codex':
            home = Path(os.environ.get('CODEX_HOME') or Path.home() / '.codex') / 'sessions'
            days = sorted(home.glob('*/*/*'), reverse=True)[:2]  # Gece yarısını aşan iş dünkü klasörde kalır
            logs = [f for d in days for f in d.glob(f'*{session}.jsonl')]
            found = [json.loads(x)['payload'].get('model') for f in logs for x in f.read_text('utf8', 'replace').splitlines() if '"turn_context"' in x[:200]]
        elif agent == 'Gemini':
            logs = sorted((Path.home() / '.gemini/antigravity-cli/log').glob('cli-*.log'), reverse=True)[:12]
            text = next((t for f in logs for t in [f.read_text('utf8', 'replace')] if session in t), '')
            found = re.findall(r'Resolving model ([\w.-]+)', text)
        else:
            return ''
        return str(found[-1] or '')[:80] if found else ''
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return ''


def isolated_cli_env(extra: dict[str, str] | None = None) -> dict[str, str]:
    """CLI abonelik modunda ortamda unutulmuş API anahtarlarının ücretli çağrı tetiklemesini önler."""
    ensure_search_path()
    clean = {k: v for k, v in os.environ.items() if not API_ENV_PATTERN.match(k) and not NESTED_ENV_PATTERN.match(k)}
    if extra:
        clean.update(extra)
    return clean


def has_ambient_api_env() -> list[str]:
    """Ortam değişkenlerinde tanımlı olan sağlayıcı anahtarlarının yalnızca adlarını döndürür (değerleri değil)."""
    return sorted(k for k, v in os.environ.items() if v and API_ENV_PATTERN.match(k))


# ---- Süreç Ağacı ve Yetim Süreç Koruması ----
if IS_WIN:
    import ctypes
    from ctypes import wintypes
    _kernel = ctypes.WinDLL('kernel32')
    _kernel.CreateJobObjectW.restype = wintypes.HANDLE
    _kernel.CreateJobObjectW.argtypes = [wintypes.LPVOID, wintypes.LPCWSTR]
    _kernel.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    _kernel.TerminateJobObject.argtypes = [wintypes.HANDLE, wintypes.UINT]
    _kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    _kernel.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, wintypes.LPVOID, wintypes.DWORD]
    _kernel.OpenProcess.restype = _kernel.GetCurrentProcess.restype = wintypes.HANDLE
    _kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    _security, _net = ctypes.WinDLL('advapi32'), ctypes.WinDLL('iphlpapi')
    _security.OpenProcessToken.argtypes = [wintypes.HANDLE, wintypes.DWORD, ctypes.POINTER(wintypes.HANDLE)]
    _security.GetTokenInformation.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)]
    _security.GetLengthSid.argtypes = [ctypes.c_void_p]
    _security.IsTokenRestricted.argtypes = [wintypes.HANDLE]
    _net.GetExtendedTcpTable.argtypes = [ctypes.c_void_p, ctypes.POINTER(wintypes.DWORD), wintypes.BOOL, wintypes.ULONG, ctypes.c_int, wintypes.ULONG]


def _identity(handle) -> tuple[bytes, bool] | None:
    """Sürecin kullanıcı kimliği (SID) ve kısıtlı olup olmadığı."""
    token = wintypes.HANDLE()
    if not _security.OpenProcessToken(handle, 8, ctypes.byref(token)):  # TOKEN_QUERY
        return None
    try:
        raw, size = ctypes.create_string_buffer(256), wintypes.DWORD()
        if not _security.GetTokenInformation(token, 1, raw, len(raw), ctypes.byref(size)):  # TokenUser
            return None
        sid = ctypes.c_void_p.from_buffer(raw).value
        return ctypes.string_at(sid, _security.GetLengthSid(sid)), bool(_security.IsTokenRestricted(token))
    finally:
        _kernel.CloseHandle(token)


def _client_pid(port: int, server: int) -> int:
    """127.0.0.1:port adresinden server kapısına bağlanan süreç."""
    size = wintypes.DWORD(0)
    table = None
    for _ in range(5):  # Tablo okunurken büyüyebilir
        code = _net.GetExtendedTcpTable(table, ctypes.byref(size), False, 2, 4, 0)  # AF_INET, OWNER_PID_CONNECTIONS
        if code == 0 and table is not None:
            break
        if code not in (0, 122):
            return 0
        size.value += 4096
        table = ctypes.create_string_buffer(size.value)
    else:
        return 0
    order = lambda n: ((n & 0xff) << 8) | ((n >> 8) & 0xff)
    cells = memoryview(table).cast('B').cast('I')
    for i in range(cells[0]):
        _, _, here, _, there, pid = cells[1 + i * 6:7 + i * 6]
        if order(here) == port and order(there) == server:
            return pid
    return 0


def trusted_client(port: int, server: int) -> bool:
    """Panele bağlanan program kullanıcının kendi programı mı?
    Windows'ta Codex'in korumalı alanı interneti keser ama 127.0.0.1'i kesmez. Orada çalışan komut ayrı bir kullanıcıyla
    veya kısıtlı kimlikle çalışır; böylece ayırt edilir. macOS ve Linux'ta korumalı alan yerel adresi de kapatır."""
    if not IS_WIN:
        return True
    pid = _client_pid(port, server)
    if pid == os.getpid():
        return True
    handle = _kernel.OpenProcess(0x1000, False, pid) if pid else None  # PROCESS_QUERY_LIMITED_INFORMATION
    if not handle:
        return False
    try:
        who, me = _identity(handle), _identity(_kernel.GetCurrentProcess())
        return bool(who and me and who[0] == me[0] and not who[1])
    finally:
        _kernel.CloseHandle(handle)


def _pid_file() -> Path:
    return data_home() / 'active_pids.json'


def _process_birth_marker(pid: int) -> str:
    """PID yeniden kullanımında yanlış süreci kapatmamak için sürecin başlangıç imzasını okur."""
    if pid <= 0:
        return ''
    try:
        if IS_WIN:
            r = subprocess.run(
                ['powershell', '-NoProfile', '-Command',
                 f"$p=Get-Process -Id {int(pid)} -ErrorAction SilentlyContinue; if($p){{$p.StartTime.ToUniversalTime().ToString('o')}}"],
                stdin=subprocess.DEVNULL, capture_output=True, encoding='utf8', timeout=4,
            )
            return r.stdout.strip()
        r = subprocess.run(
            ['ps', '-p', str(int(pid)), '-o', 'lstart='],
            stdin=subprocess.DEVNULL, capture_output=True, encoding='utf8', timeout=3,
            env={**os.environ, 'LC_ALL': 'C', 'TZ': 'UTC'},
        )
        return ' '.join(r.stdout.split())
    except (OSError, subprocess.SubprocessError):
        return ''


_pids = threading.Lock()


def _record_pid(pid: int, pgid: int, birth: str) -> None:
    if not birth:
        return
    path = _pid_file()
    with _pids, contextlib.suppress(OSError, ValueError):
        items = json.loads(path.read_text('utf8')) if path.is_file() else {}
        items[str(pid)] = {'pgid': pgid, 'birth': birth, 'at': time.time()}
        atomic_write(path, json.dumps(items).encode('utf8'))


def _forget_pid(pid: int) -> None:
    path = _pid_file()
    if not path.is_file():
        return
    with _pids, contextlib.suppress(OSError, ValueError):
        items = json.loads(path.read_text('utf8'))
        if items.pop(str(pid), None) is not None:
            atomic_write(path, json.dumps(items).encode('utf8'))


def reap_orphans() -> int:
    """Önceki çökmeden kalan yetim alt süreçleri başlangıç zamanı eşleşiyorsa temizler."""
    path = _pid_file()
    if not path.is_file():
        return 0
    reaped = 0
    try:
        items = json.loads(path.read_text('utf8'))
    except (OSError, ValueError):
        with contextlib.suppress(OSError):
            path.unlink(missing_ok=True)
        return 0
    for pid_str, meta in list(items.items()):
        try:
            pid = int(pid_str)
            expected = meta.get('birth') or ''
            current = _process_birth_marker(pid)
            if expected and current and expected == current:
                if IS_WIN:
                    subprocess.run(['taskkill', '/F', '/T', '/PID', str(pid)],
                                   stdin=subprocess.DEVNULL, capture_output=True, timeout=5)
                else:
                    _end_group(int(meta.get('pgid') or pid))
                reaped += 1
        except (ValueError, OSError, subprocess.SubprocessError):
            pass
    with contextlib.suppress(OSError):
        path.unlink(missing_ok=True)
    return reaped


def _end_group(pgid: int, grace: float = 0.4) -> None:
    """POSIX süreç grubunu önce nazikçe, kalan varsa zorla kapatır. Lider ölse de torun süreçler kalmaz."""
    if pgid <= 1 or pgid == os.getpgrp():
        return
    with contextlib.suppress(ProcessLookupError, PermissionError):
        os.killpg(pgid, signal.SIGTERM)
        end = time.monotonic() + grace
        while time.monotonic() < end:
            os.killpg(pgid, 0)
            time.sleep(0.05)
    with contextlib.suppress(ProcessLookupError, PermissionError):
        os.killpg(pgid, signal.SIGKILL)


def popen_contained(cmd: list, **kwargs) -> subprocess.Popen:
    """Alt süreci işletim sistemine uygun süreç grubu / Job Object içinde başlatır."""
    if not IS_WIN:
        kwargs.setdefault('start_new_session', True)
    p = subprocess.Popen([str(c) for c in cmd], **kwargs)
    p._studio_box = None
    p._studio_pgid = None
    if IS_WIN:
        box = _kernel.CreateJobObjectW(None, None)
        limits = (ctypes.c_byte * (144 if ctypes.sizeof(ctypes.c_void_p) == 8 else 112))()
        ctypes.c_uint32.from_buffer(limits, 16).value = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        if box:
            _kernel.SetInformationJobObject(box, 9, limits, len(limits))
        if box and _kernel.AssignProcessToJobObject(box, int(p._handle)):
            p._studio_box = box
        elif box:
            _kernel.CloseHandle(box)
    else:
        with contextlib.suppress(OSError):
            p._studio_pgid = os.getpgid(p.pid)
        birth = _process_birth_marker(p.pid)
        _record_pid(p.pid, p._studio_pgid or p.pid, birth)
    return p


def kill_contained(p: subprocess.Popen) -> None:
    """Süreci ve açtığı bütün alt süreç ağacını kapatır."""
    box = getattr(p, '_studio_box', None)
    if IS_WIN and box:
        with contextlib.suppress(OSError):
            _kernel.TerminateJobObject(box, 1)
    elif not IS_WIN:
        _end_group(getattr(p, '_studio_pgid', None) or p.pid)
    if p.poll() is None:
        with contextlib.suppress(OSError):
            p.kill()


def release_contained(p: subprocess.Popen) -> None:
    """Süreç bittiğinde tutulan işletim sistemi tutamaçlarını ve yetim kaydını serbest bırakır."""
    box = getattr(p, '_studio_box', None)
    if IS_WIN and box:
        with contextlib.suppress(OSError):
            _kernel.CloseHandle(box)
        p._studio_box = None
    elif not IS_WIN and getattr(p, 'pid', None):
        _forget_pid(p.pid)


# ---- Atomik ve Korumalı Dosya Yazımı ----
def is_link_or_junction(path: Path) -> bool:
    """Sembolik bağlantı veya Windows junction noktası kontrolü."""
    try:
        info = path.stat(follow_symlinks=False)
    except FileNotFoundError:
        return False
    return path.is_symlink() or getattr(info, 'st_reparse_tag', 0) in (
        getattr(stat, 'IO_REPARSE_TAG_MOUNT_POINT', 0xA0000003),
        getattr(stat, 'IO_REPARSE_TAG_SYMLINK', 0xA000000C),
    )


if IS_WIN:
    _new_file_mode = 0o666
else:
    _mask = os.umask(0)
    os.umask(_mask)
    _new_file_mode = 0o666 & ~_mask


def atomic_write(path: Path, raw: bytes, waits: tuple[float, ...] = (0.05, 0.2, 0.5, 0.0), private: bool = False) -> None:
    """Dosyayı geçici dosya üzerinden atomik olarak günceller.
    Var olan dosyanın izinleri (ör. macOS'ta çalıştırma izni) korunur; private ise yalnızca kullanıcıya açılır."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if is_link_or_junction(path):
        raise ValueError('Sembolik bağlantı veya junction üzerine yazılamaz')
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        f.write(raw)
        tmp_name = f.name
    try:
        if private:
            restrict_permissions(Path(tmp_name))
        elif not IS_WIN:
            try:
                mode = stat.S_IMODE(path.stat().st_mode)
            except FileNotFoundError:
                mode = _new_file_mode
            os.chmod(tmp_name, mode)
        for wait in waits:
            try:
                os.replace(tmp_name, path)
                return
            except PermissionError:
                if not wait:
                    raise
                time.sleep(wait)
    finally:
        Path(tmp_name).unlink(missing_ok=True)


def restrict_permissions(path: Path) -> bool:
    """Gizli anahtar dosyasını yalnızca mevcut işletim sistemi kullanıcısının okuyabileceği biçimde kilitler."""
    try:
        if IS_WIN:
            user = os.environ.get('USERNAME') or getpass.getuser()
            domain = os.environ.get('USERDOMAIN', '')
            principal = f'{domain}\\{user}' if domain else user
            r = subprocess.run(
                ['icacls', str(path), '/inheritance:r', '/grant:r', f'{principal}:(F)',
                 # Devralınmamış SYSTEM, Administrators ve OWNER RIGHTS izinleri de kalkar
                 '/remove:g', '*S-1-5-18', '*S-1-5-32-544', '*S-1-3-4'],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                timeout=8,
            )
            return r.returncode == 0
        os.chmod(path, 0o600)
        return True
    except (OSError, subprocess.SubprocessError):
        return False


def secure_write_json(path: Path, payload: dict) -> None:
    """JSON verisini güvenli izinlerle (POSIX 0600 / Windows kullanıcı ACL) diske yazar."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if not IS_WIN:
        with contextlib.suppress(OSError):
            os.chmod(path.parent, 0o700)
    raw = json.dumps(payload, ensure_ascii=False, indent=2).encode('utf8')
    atomic_write(path, raw, private=True)


# ---- TLS ve Tek Sunucu Kilidi ----
def tls_context() -> ssl.SSLContext:
    """Doğrulamalı TLS. python.org'un macOS kurulumunda sertifika deposu boş gelebilir; o zaman sistemdekini yükler."""
    ctx = ssl.create_default_context()
    if not IS_WIN and not ctx.cert_store_stats().get('x509_ca'):
        for bundle in ('/etc/ssl/cert.pem', '/etc/ssl/certs/ca-certificates.crt'):
            if os.path.isfile(bundle):
                ctx.load_verify_locations(cafile=bundle)
                break
    return ctx


def lock_home():
    """Aynı veri klasörünü iki sunucu birden kullanamaz. Kilit süreç kapanınca işletim sistemince bırakılır."""
    f = (data_home() / 'studio.lock').open('a+b')
    try:
        if IS_WIN:
            import msvcrt
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        f.close()
        return None
    return f


def studio_at(port: int, timeout: float = 1.0) -> dict | None:
    """Verilen portta AI Studio çalışıyorsa kimlik bilgisini döndürür; başka bir programsa None."""
    import http.client
    link = http.client.HTTPConnection('127.0.0.1', port, timeout=timeout)
    try:
        link.request('GET', '/ping')
        info = json.loads(link.getresponse().read(2000))
        return info if isinstance(info, dict) and info.get('app') == APP_ID else None
    except (OSError, ValueError, http.client.HTTPException):
        return None
    finally:
        link.close()


def home_mark() -> str:
    """Veri klasörünü yolunu açığa vurmadan tanıtan kısa özet."""
    return hashlib.sha256(os.path.normcase(str(data_home().resolve())).encode('utf8')).hexdigest()[:16]


def saved_port() -> int:
    """Bu veri klasörünü kullanan son sunucunun portu; kayıt yoksa 0."""
    try:
        port = json.loads((data_home() / 'server.json').read_text('utf8')).get('port')
        return port if isinstance(port, int) and 0 < port < 65536 else 0
    except (OSError, ValueError, AttributeError):
        return 0
