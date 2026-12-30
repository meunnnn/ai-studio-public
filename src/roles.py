"""Ekip ve roller: her projede hangi ajanın hangi alanda ana, destek veya yedek olduğu.
Kullanıcı kaydetmediği sürece hiçbir şey değişmez; kayıt günlükte 'roller' olayı olarak durur."""
from studio import *
import config

LEVELS = ('Kapalı', 'Yedek', 'Destek', 'Ana')
OFF, SPARE, HELP, MAIN = range(4)
LEAD = 'lead'
LIMIT = 24
# (kimlik, ad, önerilen ajan sırası, metinden tanıma)
AREAS = [
    (LEAD, 'Tech lead', 'Claude Codex Gemini', ''),
    ('arch', 'Mimari', 'Claude Codex Gemini', r'mimari|architect|klasör yapı|altyapı|teknoloji seç'),
    ('fe', 'Front end', 'Claude Codex Gemini', r'front.?end|\bfe\b|\breact|\bvue\b|\bcss\b|\bhtml\b|bileşen|component|ekran|sayfa|buton|düğme|menü'),
    ('be', 'Back end', 'Claude Codex Gemini', r'back.?end|\bbe\b|sunucu|\bapi\b|endpoint|servis|webhook|oturum aç|kimlik doğrula'),
    ('db', 'Veritabanı', 'Codex Claude Gemini', r'veri ?taban|database|\bdb\b|sql|postgres|migration|şema|\btablo'),
    ('ui', 'UI', 'Gemini Claude Codex', r'\bui\b|arayüz|tasarım|tasarla|\brenk|\bikon|\blogo|yazı tipi|görünüm'),
    ('ux', 'UX', 'Gemini Claude Codex', r'\bux\b|kullanıcı deneyim|kullanıcı akış|kullanılabilir|erişilebilir|onboarding'),
    ('research', 'Araştırma', 'Gemini Claude Codex', r'araştır|research|karşılaştır|\brakip|kaynak bul'),
    ('plan', 'Planlama', 'Gemini Claude Codex', r'\bplan|yol harita|roadmap|öncelik|\bprd\b|\bsprint'),
    ('qa', 'QA ve test', 'Codex Gemini Claude', r'\bqa\b|\btest|senaryo'),
    ('review', 'Code review', 'Codex Claude Gemini', r'review|\bincele|gözden geçir'),
    ('git', 'GitHub', 'Codex Claude Gemini', r'github|\bgit\b|pull request|\bpr\b|commit|\bbranch|\brelease\b'),
    ('data', 'Analytics', 'Gemini Codex Claude', r'analyti|analitik|\bmeta ads|metrik|\breklam|dönüşüm oran|\bpixel'),
]


def fold(s: str) -> str:
    return s.replace('İ', 'i').replace('I', 'ı').lower() + ' ' + s.lower()


def suggest() -> dict:
    """Bağlı ajanlara göre öneri: ilk sıradaki ana, ikinci yedek, kalanlar destek."""
    active = config.active_agents()
    out = {}
    for key, _, prefer, _ in AREAS:
        order_ = [n for n in prefer.split() if n in active] + [n for n in active if n not in prefer.split()]
        out[key] = {n: MAIN if i == 0 else SPARE if i == 1 else HELP for i, n in enumerate(order_)}
    return out


def view() -> dict:
    return dict(areas=[dict(id=a[0], name=a[1]) for a in AREAS], levels=LEVELS, suggest=suggest())


def saved(p: str) -> dict | None:
    import board
    return board.view()['roles'].get(p)


def known(p: str, area) -> str:
    """Alan bu projede varsa kimliği, yoksa boş."""
    now = saved(p)
    return area if now and any(a['id'] == area for a in now['areas']) else ''


def name(p: str, area: str) -> str:
    return next((a['name'] for a in (saved(p) or {'areas': []})['areas'] if a['id'] == area), '')


def save(p: str, areas, levels) -> str:
    import board, jobs
    if p not in jobs.projects():
        raise ValueError('Proje bulunamadı')
    if not isinstance(areas, list) or not isinstance(levels, dict) or not 1 <= len(areas) <= LIMIT:
        raise ValueError(f'En çok {LIMIT} alan olabilir')
    clean, table = [], {}
    for a in areas:
        key, label = str(a.get('id') or ''), board.line(a.get('name'), 40)
        if not re.fullmatch(r'[a-z0-9-]{1,24}', key) or not label or key in table or label.lower() in {c['name'].lower() for c in clean}:
            raise ValueError('Alan adları boş veya aynı olamaz')
        row = {n: v for n, v in (levels.get(key) or {}).items() if v}
        if any(n not in config.ALL_AGENTS or type(v) is not int or not 0 < v <= MAIN for n, v in row.items()):
            raise ValueError('Rol düzeyi geçerli değil')
        if sum(v == MAIN for v in row.values()) > 1:
            raise ValueError(label + ' alanında tek ana ajan olabilir')
        clean.append(dict(id=key, name=label))
        table[key] = row
    if LEAD not in table:
        raise ValueError('Tech lead alanı silinemez')
    board.note('Kullanıcı', p, 'roller', 'Ekip rolleri kaydedildi',
               ' · '.join(f"{c['name']}: {next((n for n, v in table[c['id']].items() if v == MAIN), 'ana yok')}" for c in clean),
               areas=clean, levels=table)
    return p


def guess(p: str, text: str) -> str:
    """Görev metninin alanı. En çok sözcüğü geçen, eşitlikte metinde önce geçen kazanır; belirsizse tech lead."""
    now = saved(p)
    if not now:
        return ''
    text, best = fold(text), (0, 0, LEAD)
    words = {a[0]: a[3] for a in AREAS}
    for a in now['areas']:
        own = a['id'] not in words
        pattern = re.escape(a['name'].lower()) if own else words[a['id']]
        hits = list(re.finditer(pattern, text)) if pattern else []
        if hits:
            best = max(best, ((3 if own else 0) + len({h[0] for h in hits}), -hits[0].start(), a['id']), key=lambda x: x[:2])
    return best[2]


def order(p: str, area: str, pool) -> list[str]:
    """pool içinden alana göre sıra: ana, yedek, destek. Kapalı olan alınmaz. Anası olmayan alan tech lead'e bakar."""
    now = saved(p)
    if not now or not area:
        return list(pool)
    row = now['levels'].get(area) or {}
    if MAIN not in row.values():
        row = now['levels'].get(LEAD) or {}
        if MAIN not in row.values():
            return list(pool)
    turn = {MAIN: 0, SPARE: 1, HELP: 2}
    return sorted((n for n in pool if row.get(n)), key=lambda n: turn[row[n]])


def first(p: str, area: str, pool=None, avoid=()) -> str:
    """Alanın işini alacak ajan. Rol kaydı yoksa boş döner."""
    pool = [n for n in (config.active_agents() if pool is None else pool) if n not in avoid]
    if not saved(p) or not pool:
        return ''
    return next(iter(order(p, area, pool)), '') or next(iter(order(p, LEAD, pool)), '') or pool[0]


def called(text: str) -> str:
    """Mesaj bir ajana sesleniyorsa ("Codex, şunu yap" veya "@codex") o görevde rol ayarını ezer."""
    m = re.search(r'(?i)^\W*(' + '|'.join(config.ALL_AGENTS) + r')\s*[,:]|@(' + '|'.join(config.ALL_AGENTS) + r')\b', text)
    n = (m[1] or m[2]).title() if m else ''
    return n if n in config.active_agents() else ''


def brief(p: str, who: str, area: str = '') -> str:
    """Ajan istemine giren rol özeti."""
    now = saved(p)
    if not now:
        return ''
    lines = []
    for n in config.active_agents():
        parts = [LEVELS[lv].lower() + ': ' + ', '.join(got) for lv in (MAIN, HELP, SPARE)
                 if (got := [a['name'] for a in now['areas'] if now['levels'].get(a['id'], {}).get(n) == lv])]
        lines.append(n + (' (sen)' if n == who else '') + ' · ' + ('; '.join(parts) or 'rol verilmedi'))
    return ('Ekip rolleri (kullanıcının bu proje için ayarı; ana işi yapar, destek görüş verir, yedek ana yoksa devralır):\n'
            + '\n'.join(lines) + (f'\nBu işin alanı: {name(p, area)}.' if area else '')
            + '\nBaşka bir ajanın ana olduğu alanda karar gerekiyorsa bunu yanıtında ona bırak. Kullanıcı bu işi sana verdiyse yap.\n')
