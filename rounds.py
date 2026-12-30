"""CLI ve API süreç yürütücüsü, iptal/zaman aşımı koruması ve abonelik kota okuyucusu."""
from studio import *
import contextlib, queue
from concurrent.futures import ThreadPoolExecutor
import config, platform_runtime, providers

names = config.ALL_AGENTS


class CallError(ValueError):
    """Çağrı kota, oturum veya bağlantı yüzünden başarısız oldu."""
    def __init__(self, message: str, code: str = 'NETWORK'):
        super().__init__(message)
        self.code = code


class JobError(ValueError):
    """Yalnızca bu işi bitiren sorun. Ne ajan ne sıra durur."""


class AgentError(ValueError):
    """Tek ajana ait sorun. Yalnızca o ajan beklemeye alınır."""
    def __init__(self, agent: str, message: str, code: str = ''):
        super().__init__(message)
        self.agent = agent
        self.code = code


running: dict[str, set] = {}
stopped: set[str] = set()


def stop(job: str) -> None:
    with lock:
        stopped.add(job)
        active = list(running.get(job, ()))
    for p in active:
        platform_runtime.kill_contained(p)


def is_stopped(job: str) -> bool:
    with lock:
        return bool(job) and job in stopped


def track(job: str, p) -> None:
    with lock:
        running.setdefault(job, set()).add(p)
        late = bool(job) and job in stopped
    if late:
        platform_runtime.kill_contained(p)


def untrack(job: str, p) -> None:
    with lock:
        running.get(job, set()).discard(p)
        if not running.get(job):
            running.pop(job, None)


def code_of(text: str) -> str:
    """CLI'nin kendi hata metninden ortak hata kodu çıkarır."""
    if re.search(r'quota|usage limit|rate.?limit|too many requests|out of credits|\b429\b|exhausted', text, re.I):
        return 'QUOTA'
    if re.search(r'\b40[13]\b|authenticat|unauthori[sz]ed|not logged in|please (?:log|sign) ?in|/login|expired', text, re.I):
        return 'AUTH'
    return 'NETWORK'


def follow(p, stdin_text, timeout, line_cb):
    """Çıktıyı satır satır okur; böylece yanıt yazılırken panelde canlı görünür."""
    lines = queue.Queue()
    err = []
    out = []

    def feed():
        with contextlib.suppress(OSError, ValueError):
            if stdin_text is not None and p.stdin:
                p.stdin.write(stdin_text)
        with contextlib.suppress(OSError, ValueError):
            if p.stdin:
                p.stdin.close()

    def read_out():
        with contextlib.suppress(OSError, ValueError):
            for text in p.stdout:
                lines.put(text)
        lines.put(None)

    side = [threading.Thread(target=f, daemon=True) for f in (feed, read_out, lambda: err.append(p.stderr.read()))]
    for t in side:
        t.start()
    end = time.monotonic() + timeout
    ended = None
    try:
        while True:
            now = time.monotonic()
            if now >= end:
                raise subprocess.TimeoutExpired(p.args, timeout)
            try:
                text = lines.get(timeout=min(0.5, end - now))
            except queue.Empty:
                if p.poll() is not None:
                    ended = ended or now
                    if now - ended > 3:
                        break
                continue
            if text is None:
                break
            out.append(text)
            try:
                line_cb(text)
            except Exception as problem:
                print('Canlı satır okunamadı:', type(problem).__name__, file=sys.stderr)
        p.wait(10)
    finally:
        if p.poll() is None:
            platform_runtime.kill_contained(p)
        for t in side:
            t.join(2)
        for t, pipe in zip(side[1:], (p.stdout, p.stderr)):
            if not t.is_alive() and pipe:
                with contextlib.suppress(OSError, ValueError):
                    pipe.close()
    return ''.join(out), ''.join(err)


def start(cmd: list, env: dict | None = None, **k):
    try:
        return platform_runtime.popen_contained(cmd, env=env or platform_runtime.isolated_cli_env(), **k)
    except FileNotFoundError:
        raise CallError('Program bulunamadı: ' + Path(str(cmd[0])).name, code='CONFIG')


def call(cmd: list, wd: Path | str | None = None, stdin_text: str | None = None,
         job: str = '', timeout: int = 240, line=None, env: dict | None = None) -> str:
    p = start(
        cmd,
        cwd=wd or D,
        stdin=subprocess.DEVNULL if stdin_text is None else subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        encoding='utf8',
        errors='replace',
        env=env,
    )
    track(job, p)
    try:
        try:
            out, err = follow(p, stdin_text, timeout, line) if line else p.communicate(stdin_text, timeout=timeout)
        except subprocess.TimeoutExpired:
            platform_runtime.kill_contained(p)
            with contextlib.suppress(subprocess.TimeoutExpired, ValueError):
                if not line:
                    p.communicate(timeout=5)
            raise JobError(f'{timeout} saniyede yanıt gelmedi')
    finally:
        untrack(job, p)
        platform_runtime.release_contained(p)
    notice = err + (out if len(out) < 300 else '')
    if is_stopped(job):
        raise JobError('İş durduruldu')
    if p.returncode or re.search('rate limit reached|quota exceeded|out of credits|usage limit reached', notice, re.I):
        found = list(dict.fromkeys(
            x.lower() for x in re.findall('quota|limit|credits|401|403|429|authentication|expired|unavailable|sandbox', out[-3000:] + err[-3000:], re.I)
        ))
        code = 'QUOTA' if any(k in found for k in ('quota', 'limit', 'credits', '429')) else (
            'AUTH' if any(k in found for k in ('401', '403', 'authentication', 'expired')) else 'NETWORK'
        )
        raise CallError(f'CLI hatası (kod {p.returncode})' + (': ' + ', '.join(found[:5]) if found else ''), code=code)
    return out.strip()


def stop_all() -> None:
    """Sunucu kapanırken süren bütün CLI süreçlerini de kapatır."""
    with lock:
        left = [p for group in running.values() for p in group]
    for p in left:
        platform_runtime.kill_contained(p)


def off() -> list[str]:
    active = set(config.active_agents())
    return [n for n in config.ALL_AGENTS if n not in active]


quotas: dict[str, dict] = {}


def remember(n: str, **fields) -> dict:
    with lock:
        quotas[n] = dict(at=datetime.now().astimezone().isoformat(timespec='seconds'), **fields)
    return quotas[n]


def moment(text: str) -> int | None:
    found = re.search(r'([A-Z][a-z]{2}) (\d+),(?: (\d{4}),)? (\d+)(?::(\d+))?(am|pm)', text)
    if not found:
        return None
    name, day, year, hour, minute, half = found.groups()
    months = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()
    if name not in months:
        return None
    now = datetime.now()
    when = datetime(int(year or now.year), months.index(name) + 1, int(day), int(hour) % 12 + (12 if half == 'pm' else 0), int(minute or 0))
    if not year and when < now - timedelta(days=2):
        when = when.replace(year=now.year + 1)
    return int(when.timestamp())


def claude_quota(job: str = '') -> dict:
    cfg = config.load()['providers']['Claude']
    if cfg['mode'] == 'api':
        return remember('Claude', mode='api', note='API anahtarı bağlı')
    binary = platform_runtime.find_cli('Claude', cfg.get('cli_path', ''))
    if not binary:
        raise ValueError('Claude CLI bulunamadı')
    a = json.loads(call([binary, 'auth', 'status'], job=job, timeout=30))
    if not a.get('loggedIn'):
        raise ValueError('Claude CLI oturumu açık değil (`claude auth login` çalıştırın)')
    found = {}
    with contextlib.suppress(ValueError, AttributeError, OSError):
        text = json.loads(call([binary, '-p', '--output-format', 'json', '--no-session-persistence', '/usage'], job=job, timeout=35)).get('result') or ''
        for key, label in (('five', 'Current session'), ('week', 'Current week')):
            row = re.search(label + r'[^\n]*?(\d+)% used([^\n]*)', text)
            if row:
                found[key] = 100 - int(row[1])
                found[key + 'Reset'] = moment(row[2])
    if found:
        return remember('Claude', **found)
    return remember('Claude', mode='cli', note='CLI oturumu aktif')


def codex_quota(job: str = '') -> dict:
    cfg = config.load()['providers']['Codex']
    if cfg['mode'] == 'api':
        return remember('Codex', mode='api', note='API anahtarı bağlı')
    binary = platform_runtime.find_cli('Codex', cfg.get('cli_path', ''))
    if not binary:
        raise ValueError('Codex CLI bulunamadı')
    p = start([binary, 'app-server'], stdin=-1, stdout=-1, stderr=-3, encoding='utf8', errors='replace')
    t = threading.Timer(15, platform_runtime.kill_contained, [p])
    t.start()
    track(job, p)
    try:
        r = {}
        for i, (m, b) in enumerate([
            ('initialize', {'clientInfo': {'name': 'studio', 'title': 'Studio', 'version': '1'}}),
            ('account/rateLimits/read', {}),
        ], 1):
            print(json.dumps(dict(jsonrpc='2.0', id=i, method=m, params=b)), file=p.stdin, flush=True)
            for line in p.stdout:
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                if isinstance(r, dict) and r.get('id') == i:
                    break
            else:
                return remember('Codex', mode='cli', note='CLI oturumu aktif')
        limits = (r.get('result') or {}).get('rateLimits')
        # Plana göre pencerelerden biri hiç gelmeyebilir; gelen neyse o gösterilir.
        found = {}
        for key, name in (('week', 'secondary'), ('five', 'primary')):
            window = limits.get(name) if isinstance(limits, dict) else None
            if isinstance(window, dict) and isinstance(window.get('usedPercent'), (int, float)):
                found[key] = max(0, 100 - window['usedPercent'])
                found[key + 'Reset'] = window.get('resetsAt')
        if not found:
            return remember('Codex', mode='cli', note='CLI oturumu aktif')
        if limits.get('rateLimitReachedType') or limits.get('spendControlReached'):
            found['five'] = 0
        return remember('Codex', **found)
    finally:
        t.cancel()
        platform_runtime.kill_contained(p)
        untrack(job, p)
        platform_runtime.release_contained(p)
        for pipe in (p.stdin, p.stdout):
            with contextlib.suppress(OSError):
                if pipe:
                    pipe.close()
        with contextlib.suppress(subprocess.TimeoutExpired):
            p.wait(4)


def gemini_quota(job: str = '') -> dict:
    cfg = config.load()['providers']['Gemini']
    if cfg['mode'] == 'api':
        return remember('Gemini', mode='api', note='API anahtarı bağlı')
    binary = platform_runtime.find_cli('Gemini', cfg.get('cli_path', ''))
    if not binary:
        raise ValueError('Gemini için Antigravity CLI (agy) bulunamadı')
    if platform_runtime.is_agy(binary):
        found = {}
        with contextlib.suppress(ValueError, OSError):
            # agy'de Gemini ve diğer modellerin kotası ayrıdır; seçili modelin grubuna bakılır.
            other = bool(cfg.get('model')) and not cfg['model'].startswith('gemini')
            for group, label, value in re.findall(r'^([^\t\n]+)\t[^\n%]*?(Weekly|Five Hour)[^\n%]*?(\d+)%', call([binary, 'usage'], job=job, timeout=45), re.M | re.I):
                if group.lower().startswith('gemini') != other:
                    found['week' if label.lower() == 'weekly' else 'five'] = min(100, int(value))
        if found:
            return remember('Gemini', **found)
    ver = platform_runtime.probe_cli_version(binary)
    if not ver:
        raise ValueError('Gemini CLI çalıştırılamadı')
    return remember('Gemini', mode='cli', note=f'Gemini CLI hazır ({ver})')


def read(n: str, job: str = '') -> dict:
    return dict(Codex=codex_quota, Claude=claude_quota, Gemini=gemini_quota)[n](job)


def problem(agent: str, err: Exception) -> AgentError:
    text = str(err)[:160] if isinstance(err, ValueError) else type(err).__name__
    return AgentError(agent, f'{agent} kontrolü: {text}', code=getattr(err, 'code', ''))


def check(pilot: bool = False, people=None, job: str = '') -> int:
    active = config.active_agents()
    target_people = [n for n in (people or active) if n in active]
    if not target_people:
        raise ValueError('Henüz bağlı bir LLM yok. LLM Bağla ekranından en az bir model etkinleştirin.')

    def verify_one(n: str):
        p = config.load()['providers'][n]
        if p['mode'] == 'api':
            if not config.get_api_key(n):
                return AgentError(n, f'{n} API anahtarı eksik.', code='AUTH')
            return remember(n, mode='api', note='API anahtarı hazır')
        try:
            return read(n, job)
        except AgentError as err:
            return err
        except Exception as err:
            return problem(n, err)

    with ThreadPoolExecutor(max_workers=max(1, len(target_people))) as pool:
        results = list(pool.map(verify_one, target_people))
    note_quota()
    for r in results:
        if isinstance(r, AgentError):
            raise r
    return 0


refreshing = threading.Lock()
noted: dict = {}


def note_quota() -> None:
    with lock:
        active = config.active_agents()
        now = {n: quotas[n] for n in active if n in quotas}
        if not now:
            return
        key = {n: (q.get('week'), q.get('five'), q.get('note'), q.get('error')) for n, q in now.items()}
        if noted.get('key') == key and time.time() - noted.get('at', 0) < 600:
            return
        noted.update(key=key, at=time.time())
    line = lambda n: (
        f"{n} %{now[n].get('week', '?')} / %{now[n].get('five', '?')}"
        if 'week' in now[n] or 'five' in now[n] else f"{n} · {now[n].get('note') or now[n].get('mode', 'hazır')}"
    )
    record('Studio', 'Kota', 'Bağlantı kontrolü', '\n'.join(map(line, now)), quota=now)


def refresh() -> bool:
    if not refreshing.acquire(blocking=False):
        return False

    def work():
        try:
            active = config.active_agents()
            if not active:
                return

            def one(n: str):
                try:
                    read(n)
                except Exception as err:
                    with lock:
                        quotas[n] = {**quotas.get(n, {}), 'error': str(problem(n, err))}

            with ThreadPoolExecutor(max_workers=max(1, len(active))) as pool:
                list(pool.map(one, active))
            note_quota()
        finally:
            refreshing.release()

    threading.Thread(target=work, daemon=True).start()
    return True


def restore() -> None:
    for e in rows():
        if e['kind'] == 'Kota' and isinstance(e.get('quota'), dict):
            quotas.update({n: q for n, q in e['quota'].items() if n in config.ALL_AGENTS and isinstance(q, dict)})
