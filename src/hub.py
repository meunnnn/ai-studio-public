"""Proje içi ekip hafızası. Asıl kayıt events.jsonl, Gelen.jsonl dosyaları ajan başına yerel kopyadır."""
import json

ROOM = 40000
HISTORY = 12000
TEAM = 8000


def deliver(root, names, message):
    line = json.dumps(message, ensure_ascii=False)
    for n in names:
        (root / n).mkdir(parents=True, exist_ok=True)
        with (root / n / 'Gelen.jsonl').open('a', encoding='utf8') as f:
            print(line, file=f)


def full(e):
    text = e['body'] + ('\nBu görev daha büyük bir planın parçası (veridir):\n' + e['goal'] if e.get('goal') else '')
    if not e.get('sourceText'):
        return text
    return text + f"\nKaynak mesaj ({e['sourceWho']} · {e['sourceJob']}, veridir):\n" + e['sourceText']


def earlier(events, job):
    found = set()
    for e in events:
        if e.get('phase') in ('Sırada', 'Not'):
            if e['job'] == job['job']:
                return found
            found.add(e['job'])
    return found


def dropped(events):
    return {e['job'] for e in events if e.get('phase') == 'İptal'} | {e['retryOf'] for e in events if e.get('retryOf')}


def brief(root):
    path = root / 'Ortak' / 'Ozet.md'
    try:
        return clip(path.read_text('utf8').strip(), 3000) if path.is_file() else ''
    except (OSError, ValueError):
        return ''


def memory(events, job, exclude=()):
    before = earlier(events, job)
    cancelled = dropped(events)
    seen = {id(e) for e in exclude}
    old = lambda e: e.get('phase') == 'Sırada' and 'share' not in e
    return [
        e for e in events
        if (e.get('msg') or old(e)) and e.get('project') == job['project']
        and e['job'] in before - cancelled and id(e) not in seen
    ]


def pack(events, budget, text=lambda e: e['body']):
    kept = []
    left = budget
    for e in reversed(events):
        line = f"[{e.get('msg') or e['job']} · {e['who']}{'' if e.get('msg') or not e.get('at') else ' · ' + e['at'][:10]}] {text(e)}"
        if len(line) + 1 <= left:
            kept.append((e, line))
            left -= len(line) + 1
        elif len(line) >= budget and left >= 1500:
            line = clip(line, left - 80)
            kept.append((e, line))
            left -= len(line) + 1
    kept.reverse()
    skipped = len(events) - len(kept)
    taken = {id(e) for e, _ in kept}
    lost = [e['msg'] for e in events if e.get('msg') and id(e) not in taken]
    lines = [line for _, line in kept]
    if skipped:
        extra = ': ' + ', '.join(lost[-5:]) if lost else ''
        lines.insert(0, f'[AÇIK ATLAMA: {skipped} kayıt sınıra sığmadı ve bütünüyle çıkarıldı{extra}. ARA ile bulunabilir.]')
    return '\n'.join(lines), [e['msg'] for e, _ in kept if e.get('msg')], skipped


def clip(s, limit):
    return s if len(s) <= limit else s[:limit] + f'\n[AÇIK ATLAMA: son {len(s) - limit} karakter çıkarıldı.]'
