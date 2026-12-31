"""Bitince gönder: süren iş bitene kadar bekleyen mesajlar. Sıra dosyada durur, panel kapansa da kaybolmaz."""
from studio import *
import uuid
import config, jobs, platform_runtime

FULL = 10  # Bir konuşmada bekleyebilecek mesaj
KEEP = ('mode', 'people', 'auto', 'code', 'web', 'share')
loaded: dict = dict(path=None, items=[])


def store() -> Path:
    return config.history_dir() / 'sonra.json'


def items() -> list[dict]:
    path = store()
    if loaded['path'] != path:
        try:
            got = json.loads(path.read_text('utf8'))
        except (OSError, ValueError):
            got = []
        loaded.update(path=path, items=[x for x in got if isinstance(x, dict) and x.get('id')] if isinstance(got, list) else [])
    return loaded['items']


def save(left: list[dict]) -> None:
    platform_runtime.atomic_write(store(), json.dumps(left, ensure_ascii=False).encode('utf8'), private=True)
    loaded['items'] = left


def last_end(thread: str) -> str:
    return next((e['phase'] for e in reversed(rows()) if e.get('thread') == thread and e.get('phase') in jobs.closed), '')


def view() -> list[dict]:
    """Panelde görünen sıra. why doluysa mesaj kendiliğinden gitmez, kullanıcıyı bekler."""
    with lock:
        if not items():
            return []
        busy = {j['thread'] for j in jobs.active()}
        return [dict(id=x['id'], project=x['project'], thread=x['thread'], text=x['text'],
                     why=x.get('why') or ('' if x['thread'] in busy or last_end(x['thread']) == 'Bitti' else 'Önceki iş tamamlanmadı')) for x in items()]


def add(x: dict) -> str:
    with lock:
        text, p, thread = jobs.checked(x['text'], 3500), x['project'], x['thread']
        if not any(e.get('thread') == thread and e.get('project') == p and e.get('phase') == 'Sırada' for e in rows()):
            raise ValueError('Konuşma bu projede bulunamadı')
        if sum(i['thread'] == thread for i in items()) >= FULL:
            raise ValueError(f'Bir konuşmada en çok {FULL} mesaj bekleyebilir')
        if x.get('mode') not in jobs.modes:
            raise ValueError('Bilinmeyen mod')
        one = dict(id=uuid.uuid4().hex[:10], project=p, thread=thread, text=text, spec={k: x[k] for k in KEEP if k in x})
        save([*items(), one])
        return one['id']


def send(one: dict) -> str:
    """Önce iş açılır, sonra sıradan düşer: arada hata olursa mesaj kaybolmaz."""
    # Sıra dosyası yazılamadan panel kapandıysa iş zaten açılmıştır; aynı mesaj ikinci kez gönderilmez
    key = next((e['job'] for e in reversed(rows()) if e.get('later') == one['id']), '')
    key = key or jobs.submit(dict(one['spec'], project=one['project'], thread=one['thread'], text=one['text'], later=one['id']))
    save([i for i in items() if i['id'] != one['id']])
    return key


def act(x: dict) -> str:
    if x['do'] == 'add':
        return add(x)
    with lock:
        one = next((i for i in items() if i['id'] == x['id']), None)
        if not one:
            raise ValueError('Mesaj zaten gönderilmiş')
        if x['do'] == 'drop':
            save([i for i in items() if i['id'] != one['id']])
            return one['id']
        if x['do'] == 'now':
            return send(one)
    raise ValueError('Bilinmeyen işlem')


def tick() -> None:
    """Biten işin konuşmasındaki ilk mesajı gönderir. Durdurulan veya yarıda kalan işin ardından kendiliğinden göndermez."""
    if not items():
        return
    with lock:
        busy, seen = {j['thread'] for j in jobs.active()}, set()
        for one in list(items()):
            if one['thread'] in seen:
                continue
            seen.add(one['thread'])
            if one.get('why') or one['thread'] in busy or last_end(one['thread']) != 'Bitti':
                continue
            try:
                send(one)
            except ValueError as err:
                if str(err) == 'Kuyruk dolu':
                    return
                save([dict(i, why=str(err)[:200]) if i['id'] == one['id'] else i for i in items()])
