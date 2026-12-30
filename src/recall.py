"""Ajanın sığmayan eski kayıtları istemesi (ARA / AÇ). Harici veritabanı veya ağ gerektirmez."""
from studio import *
import math
import hub, ledger, sense

TURNS = 2
ROOM = 9000
ONE = 5000
HELP = 'Sığmadığı yazılan eski bir kayıt yanıtını değiştirecekse yanıt verme, yalnızca şu satırlardan en çok üçünü yaz: "ARA: anahtar kelimeler veya kısa soru" veya "AÇ: kayıt numarası" (ör. AÇ: #12). Panel kayıtları verip seni yeniden çağırır. Gerekmiyorsa hiç kullanma.'
LINE = re.compile(r'^[\s>•*`-]*(ARA|AÇ)\s*[:：]\s*(\S.*?)[\s*`]*$')


def asked(text):
    lines = [x for x in text.strip().splitlines() if x.strip() and not x.strip().startswith('```')]
    hits = [LINE.match(x) for x in lines]
    return [(m[1], m[2][:200]) for m in hits] if 0 < len(lines) <= 3 and all(hits) else []


def fold(text):
    return text.replace('İ', 'i').replace('I', 'ı').casefold()


def words(text):
    return {w[:6] for w in re.findall(r'\w{3,}', fold(text))} | set(re.findall(r'\d+', text))


def records(j):
    items = rows()
    before = hub.earlier(items, j) - hub.dropped(items)
    secret = {e['job'] for e in items if e.get('phase') in ('Sırada', 'Not') and e.get('share') is False}
    for i, e in enumerate(items):
        if e.get('project') != j['project'] or e.get('job') not in before or e.get('phase') not in ('Sırada', 'Yanıt', 'Sonuç', 'Not') or not e['body'].strip():
            continue
        if (e['job'] in secret or e.get('phase') == 'Yanıt' and not e.get('msg')) and e.get('thread') != j['thread']:
            continue
        yield dict(
            id=e.get('msg') or f"{e['job']}-{i}",
            at=e['at'],
            who=e['who'],
            text=hub.full(e if e.get('thread') == j['thread'] or e.get('sourceMsg') else {**e, 'sourceText': ''}),
            raw=e['body'],
        )


def notes(j):
    for x in ledger.book(j['project']).values():
        yield dict(
            id=f"#{x['no']}",
            at=x['at'],
            who=x['who'],
            text=f"{ledger.NAME[x['type']]} ({x['state']}): {x['text']}" + (f" · {x['how']}" if x['how'] else ''),
            raw=x['text'],
        )


def show(x, limit):
    return f"[{x['id']} · {x['who']} · {ledger.stamp(x['at'])}] {hub.clip(x['text'], limit)}"


def cut(text, want, part=None):
    """Kaydın aranan söze veya anlama en yakın bölümü."""
    if len(text) <= 700:
        return text
    low = fold(text)
    spots = [s for w in want for s in [low.find(w)] if s >= 0] if part is None else [part * sense.STEP + 150]
    start = max(0, min(spots, default=0) - 150)
    return ('… ' if start else '') + text[start:start + 700] + ' …'


def fetch(j, wants):
    pool = [*notes(j), *records(j)]
    out = []
    ids = []
    left = ROOM

    def put(line, no=''):
        nonlocal left
        if len(line) + 1 > left:
            return False
        out.append(line)
        left -= len(line) + 1
        if no:
            ids.append(no)
        return True

    for what, arg in wants:
        if what == 'AÇ':
            for no in re.findall(r'#?[\w-]+', arg)[:4]:
                x = next((x for x in pool if x['id'].lstrip('#') == no.lstrip('#')), None)
                if not x:
                    put(f'{no}: böyle bir kayıt yok.')
                elif not put(show(x, min(ONE, max(300, left - 200))), x['id']):
                    put(f'{no}: sığmadı, tek başına iste.')
        else:
            want = words(arg)
            total = len(pool) or 1
            docs = [(x, words(x['text'])) for x in pool]
            rare = {w: sum(w in d for _, d in docs) for w in want}
            score = lambda d: sum(math.log((total + 1) / max(1, rare[w])) ** 2 for w in want & d)
            exact = [i for *_, i in sorted(((score(d), x['at'], i) for i, (x, d) in enumerate(docs) if want & d), reverse=True)[:50]]
            home = {}
            for i, x in enumerate(pool):
                home.setdefault(sense.key(x['raw']), i)  # Aynı metin yinelendiyse ilki gösterilir
            like = [(home[r], p) for r, p in sense.near(arg, home)]
            part, mark = dict(like), {}
            for order in (exact, [i for i, _ in like]):  # İki sıralama birleşir: ikisinde de üstte olan öne geçer
                for n, i in enumerate(order):
                    mark[i] = mark.get(i, 0) + 1 / (30 + n)
            best = sorted(mark, key=lambda i: (mark[i], pool[i]['at']), reverse=True)[:8]
            put(f'"{arg}" araması: ' + (f'{len(best)} kayıt, en yakından uzağa' if best else 'eşleşen kayıt yok'))
            for i in best:
                x = pool[i]
                if x['id'] not in ids:
                    put(f"[{x['id']} · {x['who']} · {ledger.stamp(x['at'])}] {cut(x['text'], want, part.get(i) if i not in exact[:8] else None)}", x['id'])
    return '\n'.join(out), ids
