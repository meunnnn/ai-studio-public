"""Kararın izi: bir kararın hangi değişikliğe girdiği ve o değişikliğin kontrol sonucu.
Bağ yalnızca değişikliği yapan ajan UYGULANDI #no ile dosyayı söylediyse ve o dosya gerçekten pakette varsa kurulur.
Tahminle bağ kurulmaz; söylenen dosyaların bir bölümü eksikse sonuç en çok 'kısmen' olur."""
from studio import *

FILE = re.compile(r'[\w./\\-]*\w\.[a-z]\w{0,9}\b', re.I)
TOOLS = {'node.js', 'next.js', 'vue.js', 'react.js', 'express.js', 'three.js', 'd3.js'}  # Dosya değil, araç adı


def match(said: str, names: list[str]) -> str:
    """Söylenen adın paketteki tek karşılığı. Birden çok dosyaya uyuyorsa hangisi olduğu bilinemez, boş döner."""
    said = re.sub(r'^(?:\./)+', '', said.replace('\\', '/')).casefold()
    whole_ = [n for n in names if n.casefold() == said]
    near = whole_ or [n for n in names if n.casefold().endswith('/' + said)]
    return near[0] if len(near) == 1 else ''


def links(j: dict, slot: str, names: list[str]) -> list[dict]:
    """Yeni paketin bağları. Aynı karar için ekipten gelen bildirimler birleşir."""
    out = {}
    with lock:
        for e in rows():
            if e.get('entry') != 'uygulama' or e.get('job') != j['job'] or slot != 'ekip' and str(e.get('slot')).split(':')[-1] != slot:
                continue
            x = out.setdefault(e['on'], dict(no=e['on'], who=[], how='', files=[], missing=[]))
            for said in FILE.findall(e['body']):
                if hit := match(said, names):
                    x['files'] = list(dict.fromkeys(x['files'] + [hit]))
                    x['who'] = list(dict.fromkeys(x['who'] + [e['who']]))
                    x['how'] = e['body']
                elif said.casefold() not in TOOLS and said not in x['missing']:
                    x['missing'].append(said)
    return [x for x in out.values() if x['files']]


def view(p: str) -> dict[int, dict]:
    """Karar numarası -> {state, changes}. Yenilenen, bölünen veya önceki sürümüne dönen paket bağını da taşır."""
    with lock:
        items = [e for e in rows() if e.get('project') == p]
    held, packs, said, older = {}, {}, {}, {}
    for e in items:
        if e.get('ref') and e.get('decision'):
            said[e['ref']] = e
            if e.get('next'):
                older.setdefault(e['next'], []).append(e['ref'])
        if not e.get('pack'):
            continue
        key, names = e['proposal'], {f['path'] for f in e.get('files') or []}
        packs[key] = e
        before = [e['back']] if e.get('back') else [e['split']] if e.get('split') else older.get(key, [])
        mine = {no: x for old in before for no, x in held.get(old, {}).items()}
        for x in e.get('links') or []:  # Yeni bildirim eskisinin üstüne eklenir; önceden söylenen ama şimdi olmayan dosya eksik sayılır
            was = mine.get(x['no']) or dict(files=[], missing=[], who=[], root=key)
            both = lambda f: list(dict.fromkeys(was[f] + x[f]))
            mine[x['no']] = {**x, 'root': was['root'], 'files': both('files'), 'who': both('who'), 'missing': [m for m in both('missing') if not match(m, list(names))]}
        held[key] = {no: x for no, x in mine.items() if names & set(x['files'])}  # Uygulayan dosya bu sürümde yoksa bağ da yoktur
    out = {}
    for key, found in held.items():
        last = said.get(key, {})
        if last.get('decision') == 'Yenilendi':
            continue
        e = packs[key]
        for no, x in found.items():
            out.setdefault(no, []).append(dict(
                proposal=key, job=e['job'], root=x['root'], who=x['who'], how=x['how'], title=e['file'],
                files=[f['path'] for f in e['files'] if f['path'] in x['files']], need=x['files'], missing=x['missing'],
                checks=[dict(name=c['name'], state=c['state']) for c in e.get('checks') or []],
                state={'Onayla': 'onaylandı', 'Reddet': 'reddedildi', 'Geri al': 'geri alındı'}.get(last.get('decision'), 'bekliyor'),
                at=last.get('at') or e['at'],
            ))
    return {no: dict(state=whole(list_), changes=list_) for no, list_ in out.items()}


def whole(changes: list[dict]) -> str:
    """Söylenen dosyaların hepsi onaylanmadıysa 'kısmen'. Ayrı denemelerde en ileri olan geçerlidir."""
    groups = {}
    for c in changes:
        groups.setdefault(c['root'], []).append(c)
    seen = []
    for g in groups.values():
        states = {c['state'] for c in g}
        done = {f for c in g if c['state'] == 'onaylandı' for f in c['files']}
        if done:
            need = {f for c in g for f in c['need']}
            seen.append('kısmen' if need - done or any(c['missing'] for c in g) or states != {'onaylandı'} else 'uygulandı')
        else:
            seen.append('bekliyor' if 'bekliyor' in states else g[-1]['state'])
    return next((s for s in ('uygulandı', 'kısmen', 'bekliyor') if s in seen), seen[-1])
