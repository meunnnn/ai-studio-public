"""İşler panosu: konuşma adları, görev kartları ve hedef planları. Tüm durum günlükteki olaylardan türetilir."""
from studio import *
import uuid
import config, crew, ledger, roles

TASKS = 8
TEAM = 'Ekip'
CLOSED = ('Bitti', 'İptal', 'Kesildi')
DONE = ('bitti', 'atlandı', 'kapandı')
NAMED = re.compile(r'^[\s>*#\-]*BAŞLIK\s*[:：][\s*]*(\S.*?)[\s*]*$')


def ask_prompt(p: str = '') -> str:
    active = config.active_agents() or ['Ekip']
    sample = active[0]
    areas = (roles.saved(p) or {}).get('areas')
    return (
        'Bu hedefi sırayla yapılacak görevlere böl. Önce ilgili dosyalara bak, tahmin yürütme.\n'
        'Her görev tek başına onaylanabilecek, çalışır ve denenebilir bir adım olsun. En az 2, en çok 8 görev.\n'
        f"kim: görevi yazacak ajan ({', '.join(active)} veya Ekip).\n"
        + ('alan: görevin alanı, şunlardan biri: ' + ', '.join(f"{a['id']} ({a['name']})" for a in areas) + '.\n' if areas else '')
        +
        'Yalnızca geçerli JSON döndür, başka hiçbir şey yazma:\n'
        f'{{"ad":"hedefin 2-5 kelimelik adı","ozet":"planın mantığı, en çok 60 kelime","gorevler":[{{"ad":"3-6 kelime","is":"ne yapılacak, neyle bitti sayılacak; en çok 90 kelime","kim":"{sample}"' + (',"alan":"' + areas[0]['id'] + '"' if areas else '') + '}]}'
    )


def line(txt, limit):
    return ' '.join(str(txt or '').split())[:limit].strip()


def note(who, p, entry, title, body='', **kw):
    record(who, 'Pano', p + ' · ' + title, body, project=p, entry=entry, **kw)


made = dict(key=None, view=None)


def view():
    with lock:
        items = rows()
        key = (ledger.journal_key(), len(items))
        if made['key'] != key:
            made.update(key=key, view=build(items))
        return made['view']


def build(items):
    threads = {}
    todos = {}
    plans = {}
    jobs_map = {}
    props = {}
    ideas = {}
    tours = {}
    team = {}

    def talk(t):
        return threads.setdefault(t, dict(name='', by='', group='', closed=False, task=False))

    for e in items:
        kind = e.get('entry')
        t = e.get('talk') or e.get('thread')
        if e.get('phase') == 'Sırada':
            jobs_map[e['job']] = dict(thread=t, open=True, end='', at=e['at'], look=bool(e.get('inspect')))
            if e.get('name') and talk(t)['by'] != 'Kullanıcı':
                talk(t).update(name=e['name'], by='Görev')
            if e.get('todo') in todos:
                todos[e['todo']].update(run=t)
                talk(t)['task'] = True
            if t in threads and threads[t]['closed'] and not e.get('inspect'):
                threads[t]['closed'] = False
        elif e.get('phase') == 'Yeniden' and e['job'] in jobs_map:
            jobs_map[e['job']].update(open=True, end='')
        elif e.get('phase') in CLOSED and e['job'] in jobs_map:
            jobs_map[e['job']].update(open=False, end=e['phase'])
        if e.get('proposal'):
            props[e['proposal']] = dict(job=e['job'], decision='')
        elif e.get('ref') in props:
            props[e['ref']]['decision'] = e['decision']
        if kind == 'konuşma':
            x = talk(t)
            if e.get('name') and not (x['by'] == 'Kullanıcı' and e['who'] != 'Kullanıcı'):
                x.update(name=e['name'], by=e['who'])
            for k in ('group', 'closed', 'task'):
                if k in e:
                    x[k] = e[k]
        elif kind == 'görev':
            todos[e['id']] = {
                **{k: e.get(k, '') for k in ('id', 'project', 'text', 'agent', 'plan', 'idea', 'area')},
                'thread': e.get('talk', ''),
                'title': e['label'],
                'no': e.get('no', 0),
                'at': e['at'],
                'by': e['who'],
                'run': '',
                'state': 'bekliyor',
                'share': e.get('share') is not False,
            }
        elif kind == 'görev-durum' and e['on'] in todos:
            todos[e['on']]['state'] = e['state']
        elif kind == 'fikir':
            ideas[e['id']] = {**{k: e.get(k, '') for k in ('id', 'project', 'why', 'gain', 'size', 'file', 'line', 'quote')},
                              'title': e['label'], 'at': e['at'], 'who': e['who'], 'state': 'yeni', 'until': 0}
        elif kind == 'fikir-tur':
            tours[e['project']] = dict(at=e['at'], text=e['body'], count=e.get('count', 0), failed=bool(e.get('failed')))
        elif kind == 'fikir-durum' and e['on'] in ideas:
            ideas[e['on']].update(state=e['state'], until=e.get('until', 0))
        elif kind == 'roller':
            team[e['project']] = dict(areas=e['areas'], levels=e['levels'])
        elif kind == 'plan':
            for x in plans.values():
                if x['thread'] == t and x['state'] == 'öneri':
                    x['state'] = 'yenilendi'
            plans[e['id']] = dict(
                id=e['id'], project=e['project'], job=e['job'], thread=t,
                who=e['who'], at=e['at'], summary=e['body'], tasks=e['tasks'],
                state='öneri', share=e.get('share') is not False,
            )
        elif kind == 'plan-durum' and e['on'] in plans:
            plans[e['on']].update(state=e['state'], **({'final': e['tasks']} if e.get('tasks') else {}))

    runs = {}
    for key, j in jobs_map.items():
        if not j['look']:
            runs.setdefault(j['thread'], []).append(key)
    open_ = {}
    said = {}
    for x in props.values():
        t = jobs_map.get(x['job'], {}).get('thread')
        if not x['decision']:
            open_[t] = True
        elif x['decision'] != 'Yenilendi':
            if said.get(t, ('',))[0] != x['job']:
                said[t] = (x['job'], set())
            said[t][1].add(x['decision'])

    def state(t):
        last = jobs_map[runs[t][-1]]
        if last['open']:
            return 'sürüyor'
        if open_.get(t):
            return 'onayda'
        if last['end'] in ('Kesildi', 'İptal'):
            return 'kaldı'
        job, got = said.get(t, ('', ()))
        got = got if job == runs[t][-1] else ()
        return 'reddedildi' if got and 'Onayla' not in got else 'bitti'

    for x in todos.values():
        if x['run'] in runs and x['state'] not in ('atlandı', 'kapandı'):
            x['state'] = state(x['run'])
    return dict(threads=threads, todos=list(todos.values()), plans=list(plans.values()), ideas=list(ideas.values()), tours=tours, roles=team)


def todo(key):
    x = next((x for x in view()['todos'] if x['id'] == key), None)
    if not x:
        raise ValueError('Görev bulunamadı')
    return x


def plan(key):
    x = next((x for x in view()['plans'] if x['id'] == key), None)
    if not x:
        raise ValueError('Plan bulunamadı')
    return x


def christen(j, name, who):
    name = line(name, 60).strip('."\'*')
    old = view()['threads'].get(j['thread'], {})
    if name and not old.get('name'):
        note(who, j['project'], 'konuşma', 'Konuşma adlandırıldı', talk=j['thread'], name=name)


def nameless(j):
    return not view()['threads'].get(j['thread'], {}).get('name')


def titled(txt):
    lines = txt.rstrip().splitlines()
    for i in range(len(lines) - 1, max(-1, len(lines) - 4), -1):
        m = NAMED.match(lines[i])
        if m:
            return '\n'.join(lines[:i] + lines[i + 1:]).rstrip(), m[1]
    return txt, ''


def add(p, title, txt, agent=TEAM, who='Kullanıcı', **kw):
    import jobs
    if agent not in (TEAM, *config.ALL_AGENTS):
        raise ValueError('Sorumluyu kontrol et')
    title = line(title, 80)
    key = uuid.uuid4().hex[:10]
    note(who, p, 'görev', 'Görev eklendi', id=key, label=title or line(txt, 60), text=jobs.checked(str(txt), 3000), agent=agent, **kw)
    return key


def secret(t):
    return bool(t) and any(e.get('thread') == t and e.get('share') is False for e in rows())


hush = lambda private: {'share': False} if private else {}


def ordered(key):
    last = {}
    for x in view()['todos']:
        if x['plan'] == key:
            last[x['no']] = x
    return [last[no] for no in sorted(last)]


def shelf(x):
    if not x['plan']:
        return ''
    pl = plan(x['plan'])
    mates = ordered(x['plan'])
    say = {'bitti': 'bitti', 'atlandı': 'atlandı', 'kapandı': 'atlandı'}
    return pl['summary'] + '\n' + '\n'.join(
        f"{y['no']}. {y['title']}" + (' ← bu görev, yalnızca bunu yap' if y['id'] == x['id'] else ' (' + say.get(y['state'], 'sonra yapılacak') + ')')
        for y in mates
    )


def start(key):
    import jobs, project
    with lock:
        x = todo(key)
        if x['state'] != 'bekliyor':
            raise ValueError('Bu görev zaten başladı veya kapandı')
        free = config.active_agents()
        if not free:
            raise ValueError('Çalışabilecek bağlı LLM yok. LLM Bağla ekranından en az birini etkinleştirin.')
        area = roles.known(x['project'], x['area']) or roles.guess(x['project'], x['title'] + '\n' + x['text'])
        lead = x['agent'] if x['agent'] in free else ''
        team = len(free) > 1 and (bool(project.source(x['project'])) or x['agent'] == TEAM)
        busy = x['thread'] and any(j['thread'] == x['thread'] and not jobs.idle(j['job']) for j in jobs.active())
        share = x['share'] and not secret(x['thread'])
        return jobs.submit(dict(
            project=x['project'],
            mode='Autopilot' if team else 'Görev',
            people=free if team else [lead or roles.first(x['project'], area) or free[0]],
            text=x['text'],
            name=x['title'],
            todo=key,
            lead=lead if team else '',
            area=area,
            goal=shelf(x),
            thread='' if busy else x['thread'],
            share=share,
        ))


def offer(j, who, txt):
    try:
        d = json.loads(txt[txt.index('{'):txt.rindex('}') + 1])
        tasks = [
            dict(
                title=line(t['ad'], 80),
                text=str(t['is']).strip()[:2500],
                agent=roles.first(j['project'], area) or (t.get('kim') if t.get('kim') in config.ALL_AGENTS else TEAM),
                **({'area': area} if area else {}),
            )
            for t in d['gorevler']
            for area in [roles.known(j['project'], t.get('alan')) or roles.guess(j['project'], f"{t['ad']}\n{t['is']}")]
        ][:TASKS]
        if not tasks or not all(t['title'] and t['text'] for t in tasks):
            raise ValueError
    except (ValueError, KeyError, TypeError, AttributeError):
        raise ValueError(who + ' planı okunabilir biçimde vermedi. Devam et dersen yeniden ister')
    christen(j, d.get('ad') or tasks[0]['title'], who)
    note(who, j['project'], 'plan', 'Plan hazır · ' + str(len(tasks)) + ' görev', line(d.get('ozet'), 700),
         id=uuid.uuid4().hex[:10], job=j['job'], talk=j['thread'], tasks=tasks, **hush(j.get('share') is False))


def tick():
    import jobs
    if crew.pause_file().exists():
        return
    for pl in view()['plans']:
        with lock:
            if pl['state'] != 'onaylandı' or plan(pl['id'])['state'] != 'onaylandı' or not config.active_agents():
                continue
            have = {x['no'] for x in ordered(pl['id'])}
            for i, t in enumerate(pl.get('final') or [], 1):
                if i not in have:
                    add(pl['project'], t['title'], t['text'], t['agent'], plan=pl['id'], no=i, area=t.get('area', ''), **hush(not pl['share']))
            left = [x for x in ordered(pl['id']) if x['state'] not in DONE]
            if not left:
                note('Studio', pl['project'], 'plan-durum', 'Plan bitti', on=pl['id'], state='bitti', talk=pl['thread'], **hush(not pl['share']))
            elif left[0]['state'] == 'bekliyor' and len(jobs.active()) < jobs.QUEUE:
                start(left[0]['id'])


def approve(x, say):
    pl = plan(x['id'])
    if pl['state'] != 'öneri':
        raise ValueError('Bu plan için zaten karar verildi')
    tasks = x.get('tasks') or pl['tasks']
    if not isinstance(tasks, list) or not 1 <= len(tasks) <= TASKS:
        raise ValueError('Planda 1–8 görev olmalı')
    import jobs
    for t in tasks:
        if t['agent'] not in (TEAM, *config.ALL_AGENTS):
            raise ValueError('Sorumluyu kontrol et')
        jobs.checked(t['title'], 80)
        jobs.checked(t['text'], 3000)
    say('plan-durum', 'Plan onaylandı', on=pl['id'], state='onaylandı', tasks=tasks, talk=pl['thread'], **hush(not pl['share']))
    for i, t in enumerate(tasks, 1):
        add(pl['project'], t['title'], t['text'], t['agent'], plan=pl['id'], no=i, area=roles.known(pl['project'], t.get('area')), **hush(not pl['share']))
    return pl['id']


def act(x):
    import jobs
    what = x['action']
    via = line(x.get('via'), 60)
    with lock:
        p = x.get('project')
        if p not in jobs.projects():
            raise ValueError('Proje bulunamadı')

        def say(entry, title, **kw):
            note('Kullanıcı', p, entry, title, **kw, **({'via': via} if via else {}))

        if what in ('ad', 'grup', 'arşiv', 'iş'):
            t = str(x['thread'])
            if not any(e.get('thread') == t and e.get('project') == p and e.get('phase') for e in rows()):
                raise ValueError('Konuşma bulunamadı')
            if what == 'ad':
                if not line(x['name'], 60):
                    raise ValueError('Bir ad yaz')
                say('konuşma', 'Konuşma adlandırıldı', talk=t, name=line(x['name'], 60))
            elif what == 'grup':
                say('konuşma', 'Konuşma gruplandı', talk=t, group=line(x['group'], 40))
            elif what == 'iş':
                say('konuşma', 'Konuşma işlere eklendi', talk=t, task=bool(x['on']))
            else:
                for j in ([j for j in jobs.active() if j['thread'] == t] if x['on'] else []):
                    jobs.cancel(j['job'])
                say('konuşma', 'İş kapatıldı' if x['on'] else 'İş yeniden açıldı', talk=t, closed=bool(x['on']))
                for y in view()['todos']:
                    if x['on'] and y['run'] == t and y['state'] not in DONE:
                        say('görev-durum', 'Görev kapandı', on=y['id'], state='kapandı')
            return t
        if what == 'görev':
            thread = str(x.get('thread') or '')
            if thread and not any(e.get('thread') == thread and e.get('project') == p and e.get('phase') for e in rows()):
                raise ValueError('Konuşma bulunamadı')
            key = add(p, x.get('title'), x['text'], x.get('agent') or TEAM, talk=thread, **({'via': via} if via else {}), **hush(secret(thread)))
            return start(key) if x.get('start') else key
        if what == 'fikir':
            y = next((y for y in view()['ideas'] if y['id'] == x['id'] and y['state'] in ('yeni', 'sonra')), None)
            titles = {'görev': 'Öneri göreve çevrildi', 'sonra': 'Öneri ertelendi', 'istemiyorum': 'Öneri istenmedi'}
            if not y or x.get('choice') not in titles:
                raise ValueError('İşlem artık geçerli değil')
            say('fikir-durum', titles[x['choice']], on=y['id'], state=x['choice'], **({'until': time.time() + 7 * 86400} if x['choice'] == 'sonra' else {}))
            if x['choice'] != 'görev':
                return y['id']
            return add(p, y['title'], f"{y['title']}\n{y['why']}\nBeklenen fayda: {y['gain']}\nİlgili yer: {y['file']}:{y['line']}", x.get('agent') or TEAM, idea=y['id'])
        if what == 'roller':
            return roles.save(p, x.get('areas'), x.get('levels'))
        if what == 'başlat':
            return start(x['id'])
        if what in ('atla', 'kapat'):
            y = todo(x['id'])
            if y['state'] in DONE:
                raise ValueError('Bu görev zaten kapandı')
            for j in [j for j in jobs.active() if y['run'] and j['thread'] == y['run']]:
                jobs.cancel(j['job'])
            say('görev-durum', 'Görev atlandı' if what == 'atla' else 'Görev kapandı', on=y['id'], state='atlandı' if what == 'atla' else 'kapandı')
            return y['id']
        if what == 'yeniden':
            y = todo(x['id'])
            if y['state'] not in ('kaldı', 'reddedildi'):
                raise ValueError('İşlem artık geçerli değil')
            say('görev-durum', 'Görev kapandı', on=y['id'], state='kapandı')
            return start(add(p, y['title'], y['text'], y['agent'], plan=y['plan'], no=y['no'], area=y['area'], **hush(not y['share'])))
        if what == 'plan':
            return approve(x, say)
        if what in ('vazgeç', 'durdur', 'sürdür'):
            pl = plan(x['id'])
            need = {'vazgeç': ('öneri', 'durdu', 'onaylandı'), 'durdur': ('onaylandı',), 'sürdür': ('durdu',)}[what]
            if pl['state'] not in need:
                raise ValueError('İşlem artık geçerli değil')
            say('plan-durum', {'vazgeç': 'Plandan vazgeçildi', 'durdur': 'Plan durduruldu', 'sürdür': 'Plan sürüyor'}[what],
                on=pl['id'], state={'vazgeç': 'vazgeçildi', 'durdur': 'durdu', 'sürdür': 'onaylandı'}[what],
                talk=pl['thread'], **hush(not pl['share']))
            for y in (view()['todos'] if what == 'vazgeç' else []):
                if y['plan'] != pl['id'] or y['state'] not in ('bekliyor', 'sürüyor'):
                    continue
                for j in [j for j in jobs.active() if y['run'] and j['thread'] == y['run']]:
                    jobs.cancel(j['job'])
                say('görev-durum', 'Görev kapandı', on=y['id'], state='kapandı')
            return pl['id']
    raise ValueError('İşlem geçerli değil')
