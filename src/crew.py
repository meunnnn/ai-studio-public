"""Dinamik ajan kadrosu (1..N bağlı LLM): uygunluk, kota/hata durumu ve yetenek tabanlı güvenli görev devri."""
from studio import *
import contextlib
import config, providers, rounds

FLOOR = {'Codex': 4, 'Claude': 1, 'Gemini': 10}
PAIR = {'Codex': 'Claude', 'Claude': 'Codex'}
PATIENCE = 600
OF = {'Codex': "Codex'in", 'Claude': "Claude'un", 'Gemini': "Gemini'nin"}
LIMIT = re.compile(r'quota|limit|credit|429|exhaust|too many requests|kota', re.I)
LOGIN = re.compile(r'401|403|authenticat|expired|log ?in\b|sign ?in|oturum|API anahtarı|AUTH', re.I)

rest = {}
faults = {}
seats = {}  # (iş, adım) -> çalışan ajan
wants = {}
waiting = {}
bans = {}


class Cancelled(Exception):
    """İş kapandı. Süren adımlar sessizce biter."""


class Dropped(Exception):
    """Kullanıcı bu ajansız sürdürmek istedi, yerine geçecek ajan da yok."""


class Waiting(Exception):
    """Adımı şu an yapabilecek ajan yok ve çağıran beklemek istemedi."""
    def __init__(self, agent, why, until):
        super().__init__(f'{agent} · {why}')
        self.agent = agent
        self.why = why
        self.until = until


def hold_file(n: str) -> Path:
    return config.history_dir() / f'hold_{n}'


def pause_file() -> Path:
    return config.history_dir() / 'pause'


def heirs_of(n: str, require_workspace_tools: bool = False) -> list[str]:
    """Bağlı olan diğer ajanlara göre dinamik devralma listesi.
    Ücretli API'ye otomatik devir, kullanıcı açıkça izin vermediyse yapılmaz."""
    cfg = config.load()
    allow_paid = cfg.get('allow_paid_failover', False)
    preferred = {
        'Codex': ['Claude', 'Gemini'],
        'Claude': ['Codex', 'Gemini'],
        'Gemini': ['Claude', 'Codex'],
    }.get(n, [x for x in config.ALL_AGENTS if x != n])
    enabled = set(config.active_agents())
    out = []
    for candidate in preferred:
        if candidate not in enabled:
            continue
        caps = providers.capabilities(candidate)
        if require_workspace_tools and not caps['workspace_tools']:
            continue
        if caps['paid_api'] and not allow_paid:
            continue
        out.append(candidate)
    return out


def drained(n: str) -> int:
    q = rounds.quotas.get(n) or {}
    now = time.time()
    until = 0
    floor = FLOOR.get(n, 5)
    for k in ('week', 'five'):
        v, reset = q.get(k), q.get(k + 'Reset')
        if isinstance(v, (int, float)) and v < floor and not (reset and reset <= now):
            until = max(until, reset or int(now + 600))
    return until


def age(n: str) -> float:
    try:
        return max(0.0, time.time() - datetime.fromisoformat(rounds.quotas[n]['at']).timestamp())
    except (KeyError, TypeError, ValueError):
        return 1e9


def byhand(n: str) -> bool:
    try:
        return bool(hold_file(n).read_text('utf8'))
    except OSError:
        return False


def state(n: str) -> tuple[str, int]:
    if n not in config.active_agents():
        return 'bağlı değil', 0
    if hold_file(n).exists():
        return 'beklemede', 0
    until = drained(n)
    if until:
        return 'kotası bitti', until
    until, why = rest.get(n, (0, ''))
    return (why, until) if until > time.time() else ('', 0)


def when(until: float) -> str:
    if not until:
        return ''
    t = datetime.fromtimestamp(until)
    if until - time.time() < 72000:
        return t.strftime('%H:%M')
    months = 'Oca Şub Mar Nis May Haz Tem Ağu Eyl Eki Kas Ara'.split()
    return f'{t.day} {months[t.month - 1]} {t:%H:%M}'


def fault(n: str, err: Exception) -> tuple[str, float]:
    text = str(err)
    code = getattr(err, 'code', '')
    if age(n) > 15:
        with contextlib.suppress(Exception):
            rounds.read(n)
    until = drained(n)
    if until:
        faults.pop(n, None)
        return 'kota', until
    if code in ('AUTH', 'CONFIG') or LOGIN.search(text):
        hold_file(n).touch()
        faults.pop(n, None)
        return 'oturum', 0
    faults[n] = faults.get(n, 0) + 1
    limit = code == 'QUOTA' or bool(LIMIT.search(text))
    if faults[n] >= 4 and not limit:
        hold_file(n).touch()
        faults.pop(n, None)
        return 'beklemede', 0
    rest[n] = (time.time() + (600 if limit else 60 * faults[n]), 'sınıra takıldı' if limit else 'yanıt veremiyor')
    return ('kota' if limit else 'geçici'), rest[n][0]


def well(n: str) -> None:
    faults.pop(n, None)
    rest.pop(n, None)


def room_for(n: str, job: str) -> bool:
    """Ajan bu işe yeni adım alabilir mi? Ayrı konuşmalar ayrı çalışma kopyasında yan yana yürür, aynı işte ajan tek adım çalışır."""
    mine = [k for k, who in seats.items() if who == n]
    p = config.load()
    wide = 1 if n == 'Gemini' and p['providers'][n]['mode'] == 'cli' else p['parallel']
    return len(mine) < wide and not any(k[0] == job for k in mine)


def claim(job, slot, who, heirs, order, alive, skip=(), patient=True, told=lambda info: None, taken=lambda n: False, loose=False, ranked=False):
    key = (job, slot)
    seen = None
    gone = 0.0
    try:
        while True:
            if not alive():
                raise Cancelled()
            out = {*skip, *bans.get(job, ())}
            if who in bans.get(job, ()) and not any(
                n != who and n not in out and not taken(n) and (not loose or not state(n)[0]) for n in heirs
            ):
                raise Dropped(who)
            if who in skip and all(n == who or n in out or taken(n) for n in heirs):
                raise rounds.JobError(who + ' bu adımı tamamlayamadı, yerine geçebilecek başka bağlı ajan kalmadı')
            why, until = ('hata verdi', 0) if who in skip else ('bu işte yok', 0) if who in out else state(who)
            gone = (gone or time.monotonic()) if why else 0.0
            with lock:
                pool = [who] if not why else [n for n in heirs if n != who and n not in out and not state(n)[0] and not taken(n)]
                if not ranked and PAIR.get(who) in pool and why and time.monotonic() - gone < PATIENCE:
                    pool = [PAIR[who]]
                if not pool and not patient:
                    raise Waiting(who, why, until)
                mine = (order, 1 if why else 0, slot)
                wants[key] = (mine, pool)
                free = None if pause_file().exists() else next(
                    (n for n in pool if room_for(n, job) and not any(k != key and n in w[1] and w[0] < mine and room_for(n, k[0]) for k, w in wants.items())),
                    None,
                )
                if free:
                    seats[key] = free
                    return free
                others = [x for n in heirs if n != who and n not in out for x in [state(n)] if x[1]]
                soon = min([u for u in [until, *(x[1] for x in others)] if u], default=0)
                info = dict(who=who, why=why, until=until, soon=soon, pool=pool, busy={n: k[0] for k, n in seats.items() if n in pool})
                waiting[key] = info
            mark = (why, until, bool(pool))
            if mark != seen:
                seen = mark
                told(info)
            time.sleep(0.3)
    finally:
        with lock:
            wants.pop(key, None)
            waiting.pop(key, None)


def lined(job) -> bool:
    with lock:
        return any(k[0] == job for k in [*wants, *seats])


def leave(job: str, slot: str) -> None:
    with lock:
        seats.pop((job, slot), None)


def view() -> dict:
    with lock:
        return dict(
            seats=[[*k, n] for k, n in seats.items()],
            waits=[dict(job=k[0], slot=k[1], **w) for k, w in waiting.items()],
            state={n: state(n) for n in config.ALL_AGENTS},
        )


def team(items, me: str = '') -> str:
    title = {}
    for e in items:
        if e.get('phase') == 'Sırada':
            title.setdefault(e['job'], ' '.join((e['body'] if e.get('share') is not False else 'özel konuşma').split())[:90])
    lines = []
    with lock:
        now = {}
        for k, n in seats.items():
            now.setdefault(n, []).append(title.get(k[0], 'bir iş'))
    active = config.active_agents()
    for n in active:
        why, until = state(n)
        if n == me:
            text = 'sensin'
        elif n in now:
            text = 'şu an çalışıyor: ' + ' | '.join(now[n])
        elif why:
            text = why + (f' (yenilenme {when(until)})' if until else '')
        else:
            text = 'boşta'
        lines.append(f'{n}: {text}')
    return '\n'.join(lines) if lines else 'Henüz bağlı ajan yok.'


def pulse() -> None:
    """Kotası dolan ajanın bekleme süresi bittiğinde kotaları sessizce tazeler."""
    while True:
        time.sleep(15)
        with lock:
            stuck = {w['who'] for w in waiting.values() if w['why'] == 'kotası bitti' and w['until'] and w['until'] <= time.time()}
        for n in stuck:
            with contextlib.suppress(Exception):
                rounds.read(n)
