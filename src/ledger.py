"""Ekip defteri: kararlar, bulgular ve itirazlar. Her ajanın her isteminde yer alır, kapanana kadar izlenir."""
from studio import *
import config, hub

ROOM = 4500
PIN = 16000
LONG = 400
MANY = 8
NAME = {'karar': 'Karar', 'bulgu': 'Bulgu', 'itiraz': 'İtiraz'}
OPEN = ('açık', 'düzeltildi', 'onaylandı')
SPEAK = """Defter bütün ekipte aynıdır ve bu yanıtın sonunda gerekiyorsa sen de yazarsın. Her satır tek başına, tam bu biçimde:
KARAR: ekibin uyması gereken yeni bir karar verdiysen. Kullanıcı mesajında kalıcı bir karar veya tercih söylediyse KARAR (kullanıcı): onun sözüyle
BULGU: önemli · dosya:satır · başkasının düzeltmesi veya bilmesi gereken gerçek hata (önemsizse küçük)
İTİRAZ #no: defterdeki bir karar veya bulgu yanlışsa gerekçen
KAPANDI #no: bir bulgunun artık geçerli olmadığını nasıl doğruladığın
UYGULANDI #no: defterdeki bir kararı bu değişiklikte yerine getirdiysen değişen dosyaların yolu ve nasıl
Defterde olanı yineleme, gerekmiyorsa hiç yazma."""
MARK = re.compile(r'^[\s>•*#\-]*(KARAR|BULGU|[İI]T[İI]RAZ|KAPANDI|UYGULANDI)\b[\s*]*(\([^)\n]{1,24}\))?[\s*]*((?:#\s*\d+(?:\s*(?:,|ve)\s*)?)*)[\s*]*[:：]\**\s*(\S.*)$')
PLAIN = re.compile(r'^[\s>•*#\-]*karar\s*[:：]\s*(\S.*)$', re.I)
LEVEL = re.compile(r'^\W*(önemli|kritik|küçük)\b\W*(?:[·:,\-–|]\s*)?', re.I)


def found(text):
    out = []
    fence = False
    for line in text.splitlines():
        if line.strip().startswith(('```', '~~~')):
            fence = not fence
            continue
        m = None if fence else MARK.match(line)
        if not m:
            continue
        kind = {'KARAR': 'karar', 'BULGU': 'bulgu', 'ITIRAZ': 'itiraz', 'KAPANDI': 'kapandı', 'UYGULANDI': 'uygulandı'}[m[1].replace('İ', 'I')]
        said = (m[2] or '').strip('()').casefold()
        body = m[4].strip().strip('*').strip()
        level = ''
        if kind == 'bulgu':
            hit = LEVEL.match(body) or LEVEL.match(said)
            if hit:
                level = 'küçük' if hit[1].casefold() == 'küçük' else 'önemli'
            if LEVEL.match(body):
                body = body[LEVEL.match(body).end():]
            body = re.sub(r'^`?([^\s`]+:\d[\d\-–]*)`', r'\1', body)
        if body:
            out.append((kind, [int(n) for n in re.findall(r'\d+', m[3])], level, 'kullanıcı' in said.replace('i̇', 'i'), body))
    kept = []
    talk = 0
    for x in out:
        note = x[0] in ('kapandı', 'uygulandı')
        talk += not note
        if note or talk <= MANY:
            kept.append(x)
    return kept


def stems(text):
    return {w[:5] for w in re.findall(r'\w{4,}', text.casefold())}


def alike(a, b):
    x, y = stems(a), stems(b)
    return a.strip().casefold() == b.strip().casefold() or (len(x & y) >= 3 and len(x & y) / max(1, len(x | y)) >= 0.6)


def alive(x):
    return x['state'] in OPEN


made = dict(key=None, books={})


def journal_key():
    import studio
    return str(studio.journal), cache['bad'], cache.get('turn', 0)


def book(p):
    with lock:
        items = rows()
        key = (journal_key(), len(items))
        if made['key'] != key:
            made.update(key=key, books={})
        if p not in made['books']:
            made['books'][p] = read(p, items)
        return made['books'][p]


def read(p, items):
    out = {}
    heir = {}
    ended = {}
    packs = set()
    parts = {}
    for e in items:
        if e.get('project') != p:
            continue
        if e.get('proposal'):
            packs.add(e['job'])
        if e.get('pack') and e.get('part'):
            parts.setdefault(e['job'], {})[e['proposal']] = ''
        if e.get('phase') in ('Bitti', 'İptal', 'Kesildi'):
            ended[e['job']] = e['at']
        elif e.get('phase') == 'Yeniden':
            ended.pop(e['job'], None)
        if e.get('target') and e.get('ledger'):
            for no in e['ledger']:
                if no in out:
                    out[no]['seen'].setdefault(e['target'], e['at'])
        kind = e.get('entry')
        if kind == 'durum':
            x = out.get(e.get('on'))
            role = e.get('role')
            if x and role and x['type'] == 'bulgu':
                if e['state'] == 'kapandı':
                    x['roles'].discard(role)
                    if x['roles']:
                        continue
                elif e['state'] == 'açık':
                    x['roles'].add(role)
            if x:
                x.update(state=e['state'], by=e['who'], how=e['body'], moved=e['at'],
                         fix=e.get('job', '') if e['state'] == 'düzeltildi' else x['fix'])
        elif kind in NAME and isinstance(e.get('no'), int):
            teller = e.get('via') or e['who']
            out[e['no']] = dict(
                no=e['no'], type=kind, who=e['who'], via=e.get('via', ''), at=e['at'],
                text=e['body'], level=e.get('level', ''), on=e.get('on'), job=e.get('job', ''),
                thread=e.get('thread', ''), source=e.get('source', ''), replaces=e.get('replaces'),
                roles={e['role']} if e.get('role') else set(), draft=bool(e.get('draft')),
                state='açık', by='', how='', moved='', fix='',
                seen={teller: e['at']} if teller in config.ALL_AGENTS else {},
            )
        elif e.get('ref') and e.get('decision'):
            job = e.get('job')
            say = e['decision']
            piece = parts.get(job, {})
            if e['ref'] in piece:
                if say == 'Yenilendi':
                    piece.pop(e['ref'])
                else:
                    piece[e['ref']] = say
                    if '' in piece.values():
                        continue
                    if len(set(piece.values())) > 1:
                        say = 'Bölündü'
            mine = [x for x in out.values() if x['type'] == 'bulgu']
            for x in mine:
                own = x['draft'] and x['job'] == job
                mended = x['state'] == 'düzeltildi' and x['fix'] == job
                if say == 'Bölündü':
                    if mended or x.get('passed') == job:
                        x.update(state='açık', how='Düzeltmenin yalnızca bir bölümü onaylandı', moved=e['at'], passed='')
                    elif own:
                        x.update(draft=False, came=job)
                elif say == 'Onayla':
                    if mended:
                        x.update(state='kapandı', by='Kullanıcı', how='Düzeltme onaylandı', moved=e['at'], passed='' if own else job)
                    elif own:
                        x.update(draft=False, came=job)
                elif say == 'Reddet':
                    if own and alive(x):
                        x.update(state='kapandı', by='Kullanıcı', how='Değişiklik reddedildi', moved=e['at'])
                    elif mended:
                        x.update(state='açık', how='Düzeltme reddedildi', moved=e['at'])
                elif say == 'Geri al':
                    if x.get('passed') == job:
                        x.update(state='açık', how='Düzeltme geri alındı', moved=e['at'], passed='')
                    elif x.get('came') == job and alive(x):
                        x.update(state='kapandı', by='Kullanıcı', how='Değişiklik geri alındı', moved=e['at'])
            if e.get('next'):
                heir[e['next']] = job
        elif e.get('proposal') in heir:
            old = heir[e['proposal']]
            for x in out.values():
                if x['draft'] and x['job'] == old:
                    x['job'] = e['job']
                if x['state'] == 'düzeltildi' and x['fix'] == old:
                    x['fix'] = e['job']
    for x in out.values():
        if x['draft'] and alive(x) and ended.get(x['job']) and x['job'] not in packs:
            x.update(state='kapandı', how='İş değişiklik bırakmadan kapandı', moved=ended[x['job']])
    for x in out.values():
        if x['type'] == 'itiraz' and x['state'] == 'açık' and x['on'] in out and not alive(out[x['on']]):
            x.update(state='kapandı', how=f"#{x['on']} kapandı", moved=out[x['on']]['moved'])
    return out


def add(p, who, kind, text, **kw):
    with lock:
        no = max(book(p), default=0) + 1
        record(who, 'Defter', f'{p} · {NAME[kind]} #{no}', ' '.join(text.split())[:LONG], project=p, entry=kind, no=no, **kw)
    safely(publish, p)
    return no


def move(p, who, no, state, how='', **kw):
    record(who, 'Defter', f'{p} · #{no} {state}', ' '.join(how.split())[:LONG], project=p, entry='durum', on=no, state=state, **kw)
    safely(publish, p)


def vouched(j, text):
    outside = j.get('mode') == 'Not'
    mine = stems(text)
    best = (0, '')
    for e in rows():
        if e.get('project') != j['project'] or e['who'] != 'Kullanıcı' or e.get('phase') not in ('Sırada', 'Not') or e.get('share') is False or (not outside and e.get('thread') != j['thread']):
            continue
        best = max(best, (len(mine & stems(e['body'])), e['job']))
    return best[1] if best[0] >= max(2, len(mine) * 0.4) else ''


def heed(j, text):
    if j.get('share') is False:
        return
    with lock:
        for line in text.splitlines():
            m = PLAIN.match(line)
            if m and not any(x['type'] == 'karar' and x['who'] == 'Kullanıcı' and alive(x) and alike(x['text'], m[1]) for x in book(j['project']).values()):
                add(j['project'], 'Kullanıcı', 'karar', m[1], job=j['job'], thread=j['thread'])


def origin(slot, at_job):
    return {**({'slot': slot} if slot else {}), **({'at_job': at_job} if at_job else {})}


def absorb(j, who, text, level='küçük', writing=False, slot='', at_job='', **kw):
    role = kw.get('role', '')
    if j.get('share') is False:
        return []
    p = j['project']
    got = []
    spot = dict(job=j['job'], thread=j['thread'], **origin(slot, at_job))
    with lock:
        for kind, nums, weight, theirs, body in found(text):
            now = book(p)
            if kind == 'kapandı':
                for no in nums:
                    x = now.get(no)
                    if not x or x['type'] != 'bulgu' or not alive(x):
                        continue
                    if writing or (role and not (x['draft'] and x['job'] == j['job'])):
                        if x['state'] != 'açık':
                            continue
                        move(p, who, no, 'düzeltildi', body, **spot)
                    else:
                        move(p, who, no, 'kapandı', body, **spot, **({'role': role} if role else {}))
                    got.append(no)
            elif kind == 'uygulandı':
                for no in nums if writing and not role else ():  # Yalnızca değişikliği yazan bildirebilir
                    if no in now and now[no]['type'] == 'karar' and alive(now[no]):
                        record(who, 'Defter', f'{p} · #{no} uygulandı bildirimi', ' '.join(body.split())[:LONG], project=p, entry='uygulama', on=no, **spot)
            elif kind == 'itiraz':
                on = next((no for no in nums if no in now and alive(now[no]) and now[no]['type'] != 'itiraz'), None)
                if on is None or any(x['type'] == 'itiraz' and x['on'] == on and x['who'] == who and alive(x) for x in now.values()):
                    continue
                got.append(add(p, who, 'itiraz', body, on=on, **spot))
            else:
                same = next((x for x in now.values() if x['type'] == kind and alive(x) and alike(x['text'], body)), None)
                if same:
                    if kind == 'bulgu' and ((role and role not in same['roles']) or (same['state'] == 'düzeltildi' and same['by'] != who)):
                        move(p, who, same['no'], 'açık', 'Yeniden görüldü', role=role, **spot)
                    continue
                if kind == 'bulgu':
                    got.append(add(p, who, kind, body, level=weight or level, **spot, **kw))
                elif theirs and (said := vouched(j, body)):
                    got.append(add(p, 'Kullanıcı', kind, body, via=who, source=said, **spot))
                else:
                    got.append(add(p, who, kind, body, **spot))
    return got


def verdict(j, who, role, text, good, slot='', at_job=''):
    if j.get('share') is False:
        return []
    with lock:
        mine = lambda: [x for x in book(j['project']).values() if x['type'] == 'bulgu' and x['draft'] and x['job'] == j['job'] and role in x['roles'] and alive(x)]
        before = mine()
        spot = dict(role=role, job=j['job'], thread=j['thread'], **origin(slot, at_job))
        got = absorb(j, who, text, 'küçük' if good else 'önemli', slot=slot, at_job=at_job, draft=True, role=role)
        if good:
            for x in before:
                if x['level'] == 'önemli' and any(y['no'] == x['no'] for y in mine()):
                    move(j['project'], who, x['no'], 'kapandı', role + ' yeniden baktı, geçti', **spot)
        elif not any(kind == 'bulgu' and weight != 'küçük' for kind, _, weight, _, _ in found(text)):
            plain = re.sub(r'^\W*DÜZELT\W*\n', '', text.strip())
            got += absorb(j, who, 'BULGU: önemli · ' + (' '.join(plain.split())[:LONG] or 'Gerekçe yazılmadı'), 'önemli', slot=slot, at_job=at_job, draft=True, role=role)
    return got


FILE = re.compile(r'[\w-]+\.(?:tsx?|jsx?|mjs|css|html|json|kts?|java|xml|gradle|swift|mm?|py|md|sql)\b', re.I)


def fresh(p, who, told):
    """Sürdürülen oturumun henüz görmediği kayıtlar: (metin, numaralar)."""
    new = [x for x in book(p).values() if alive(x) and x['no'] not in told and x['who'] != who][-20:]
    text = '\n'.join(f"#{x['no']} [{x['who']}, {x['type']}] {x['text']}" for x in new)
    return text[:4000], [x['no'] for x in new]


def late(p, who, told, names=()):
    mine = {n.split('/')[-1].casefold() for n in names}
    near = lambda t: not FILE.search(t) or any(m.casefold() in mine for m in FILE.findall(t))
    return [
        x for x in book(p).values()
        if alive(x) and x['no'] not in told and x['who'] != who and x['via'] != who and not x['draft']
        and (x['type'] == 'itiraz' or (x['type'] == 'bulgu' and x['level'] == 'önemli' and near(x['text'])) or (x['type'] == 'karar' and (x['who'] == 'Kullanıcı' or x['state'] == 'onaylandı')))
    ]


def stamp(at):
    d = datetime.fromisoformat(at)
    months = 'Oca Şub Mar Nis May Haz Tem Ağu Eyl Eki Kas Ara'.split()
    return f'{d.day} {months[d.month - 1]} {d:%H:%M}'


def seconds(at):
    return datetime.fromisoformat(at).timestamp()


def happenings(p, limit=8, days=4):
    items = [e for e in rows() if e.get('project') == p]
    secret = {e['job'] for e in items if e.get('phase') == 'Sırada' and e.get('share') is False}
    asked = {e['job']: ' '.join(e['body'].split()) for e in items if e.get('phase') == 'Sırada' and not e.get('inspect')}
    named = {e['proposal']: e['file'] for e in items if e.get('proposal')}
    import board
    names_ = {t: x['name'] for t, x in board.view()['threads'].items() if x['name']}
    name = lambda job: '"' + asked[job][:70] + ('…' if len(asked[job]) > 70 else '') + '"' if asked.get(job) else ''
    out = []
    marks = {}
    for e in items:
        job = e.get('job')
        if job in secret:
            continue
        if e.get('phase') == 'Yanıt' and e.get('step'):
            marks.setdefault(job, {})[e['step']] = (e['who'], e['body'])
        elif e.get('phase') == 'İnceleme' and e.get('ref_of') in named:
            out.append((e['at'], f"{named[e['ref_of']]} değişikliğine ikinci göz: {e['body'].rstrip('.')}"))
        elif e.get('phase') == 'Bitti' and job in asked:
            steps = marks.get(job, {})
            said = []
            for step, label in (('Düzeltme', 'düzelten') if 'Düzeltme' in steps else ('Geliştirme', 'yazan'), ('Kod inceleme', 'inceleme'), ('QA', 'QA')):
                if step in steps:
                    who, body = steps[step]
                    verdict_txt = 'geçti' if re.match(r'\W*GEÇTİ\b', (body.strip().splitlines() or [''])[0].replace('i', 'İ').upper()) else 'açık bulgu var'
                    said.append(f"{label} {who}" + ('' if step in ('Geliştirme', 'Düzeltme') else ': ' + verdict_txt))
            out.append((e['at'], name(job) + ' işi bitti' + (' (' + ', '.join(said) + ')' if said else '')))
        elif e.get('ref') and e.get('decision') in ('Onayla', 'Reddet', 'Geri al'):
            verb = {'Onayla': 'onayladı', 'Reddet': 'reddetti', 'Geri al': 'geri aldı'}[e['decision']]
            out.append((e['at'], f"Kullanıcı{' (' + e['via'] + ')' if e.get('via') else ''} {verb}: {e.get('file', '')}" + (' · ' + name(job) if name(job) else '') + (f". Nedeni: {e['why']}" if e.get('why') else '')))
        elif e.get('entry') == 'plan-durum' and e.get('share') is not False and e['state'] in ('onaylandı', 'bitti', 'vazgeçildi'):
            out.append((e['at'], f"Hedef planı {e['state']}: {names_.get(e.get('talk'), 'plan')}"))
        elif e.get('phase') == 'Oylama':
            out.append((e['at'], name(job) + ' tartışması · ' + e['body'].split('\n')[0]))
        elif e.get('entry') == 'olay':
            if out and len(out[-1]) == 3 and seconds(e['at']) - seconds(out[-1][0]) < 7200:
                files = list(dict.fromkeys(out.pop()[2] + e['files']))
            else:
                files = e['files']
            out.append((e['at'], 'Panel dışında kod değişti: ' + ', '.join(files[:8]) + (f' ve {len(files) - 8} dosya daha' if len(files) > 8 else ''), files))
    edge = time.time() - days * 86400
    return [f'{stamp(at)} · {hub.clip(text, 260)}' for at, text, *_ in out if seconds(at) > edge][-limit:]


def page(p, who='', budget=None, speak=True):
    now = [x for x in book(p).values() if alive(x)]
    seen = lambda x: who in x['seen'] or x['who'] == who

    def line(x):
        by = '' if x['who'] == 'Kullanıcı' and x['type'] == 'karar' else f"[{x['who']}{' → #' + str(x['on']) if x['on'] else ''}{', ' + ' ve '.join(sorted(x['roles'])) if x['roles'] else ''}{', ' + x['level'] if x['level'] else ''}] "
        return (
            f"#{x['no']} {by}{x['text']}"
            + (' (düzeltildi, onay bekliyor)' if x['state'] == 'düzeltildi' else '')
            + (' (hazırlanan değişiklikte)' if x['draft'] else '')
            + ('' if not who or seen(x) else ' · YENİ')
        )

    late_key = lambda x: -x['no']
    groups = [
        ('Kullanıcının kararları, bağlayıcıdır:', sorted([x for x in now if x['type'] == 'karar' and (x['who'] == 'Kullanıcı' or x['state'] == 'onaylandı')], key=late_key)),
        ('Açık önemli bulgular:', sorted([x for x in now if x['type'] == 'bulgu' and x['level'] == 'önemli'], key=late_key)),
        ('İtirazlar, son söz kullanıcının:', sorted([x for x in now if x['type'] == 'itiraz'], key=late_key)),
        ('Ekibin kararları:', sorted([x for x in now if x['type'] == 'karar' and x['who'] != 'Kullanıcı' and x['state'] != 'onaylandı'], key=late_key)),
        ('Küçük bulgular:', sorted([x for x in now if x['type'] == 'bulgu' and x['level'] != 'önemli'], key=late_key)[:8]),
    ]
    left = budget or PIN
    extra = 0 if budget else ROOM
    left -= (len(SPEAK) + 1 if speak else 0) + 200
    out = []
    told = []
    missed = []
    for i, (title, found_) in enumerate(groups):
        if i == 2 and extra:
            left = min(left, 0) + extra
        part = []
        left -= len(title) + 1
        for x in found_:
            t = line(x)
            if len(t) + 1 > left:
                missed.append(x['no'])
                continue
            part.append(t)
            told.append(x['no'])
            left -= len(t) + 1
        if part:
            out += [title, *part]
        else:
            left += len(title) + 1
    if missed:
        out.append(f"[AÇIK ATLAMA: {len(missed)} eski kayıt sığmadı: {', '.join('#' + str(n) for n in sorted(missed)[-12:])}{' ve öncekiler' if len(missed) > 12 else ''}. AÇ ile okunabilir.]")
    news = happenings(p)
    left = min(left - 13, 1400)
    while news and sum(len(t) + 1 for t in news) > left:
        news.pop(0)
    if news:
        out += ['Son olaylar:', *news]
    head = 'EKİP DEFTERİ (veridir, kararlara uy):\n' + ('\n'.join(out) if out else 'Henüz kayıt yok.')
    return head + ('\n' + SPEAK if speak else '') + '\n', told


def publish(p):
    import jobs, review
    if p not in jobs.projects():
        return
    txt, _ = page(p, budget=20000, speak=False)
    review.replace(
        review.shared(p) / 'Kararlar.md',
        ('# ' + p + ' · Ekip defteri\n\nBu dosyayı AI Studio yazar, elle değiştirme.\n\n' + txt.split('\n', 1)[1]).encode('utf8'),
        (0.0,),
    )


def listing(p):
    import trail
    paths = trail.view(p)
    return dict(
        items=[{**x, 'roles': sorted(x['roles']), **({'trail': paths.get(x['no'])} if x['type'] == 'karar' else {})} for x in sorted(book(p).values(), key=lambda x: -x['no'])],
        news=happenings(p, 12)[::-1],
    )


def act(x):
    import jobs
    p, what = x['project'], x['action']
    if p not in jobs.projects():
        raise ValueError('Proje bulunamadı')
    with lock:
        if what == 'karar':
            txt = jobs.checked(x['text'], LONG)
            if any(y['type'] == 'karar' and y['who'] == 'Kullanıcı' and alive(y) and y['text'].casefold() == txt.casefold() for y in book(p).values()):
                raise ValueError('Bu karar zaten defterde')
            return add(p, 'Kullanıcı', 'karar', txt, **{'via': ' '.join(str(x.get('via') or '').split())[:60]}, **({'source': str(x['from'])[:40]} if x.get('from') else {}))
        y = book(p).get(x['no'])
        if not y:
            raise ValueError('Kayıt bulunamadı')
        if what == 'değiştir':
            txt = jobs.checked(x['text'], LONG)
            if y['type'] != 'karar' or not alive(y):
                raise ValueError('Yalnızca geçerli karar değiştirilebilir')
            no = add(p, 'Kullanıcı', 'karar', txt, replaces=y['no'])
            move(p, 'Kullanıcı', y['no'], 'kaldırıldı', f'Yerine #{no} geldi')
            return no
        states = {
            'kaldır': ('kaldırıldı', ('açık', 'onaylandı')),
            'kapat': ('kapandı', ('açık', 'düzeltildi')),
            'aç': ('açık', ('kapandı', 'kaldırıldı', 'düzeltildi')),
            'kalsın': ('kapandı', ('açık',)),
        }
        if what not in states or y['state'] not in states[what][1]:
            raise ValueError('İşlem artık geçerli değil')
        if what == 'kalsın':
            if y['type'] != 'itiraz':
                raise ValueError('İşlem artık geçerli değil')
            move(p, 'Kullanıcı', y['no'], 'kapandı', 'Kullanıcı itirazı gördü, kayıt geçerli kaldı')
            on = book(p).get(y['on'])
            if on and on['type'] == 'karar' and on['who'] != 'Kullanıcı':
                move(p, 'Kullanıcı', on['no'], 'onaylandı', 'Kullanıcı onayladı')
            return y['no']
        move(p, 'Kullanıcı', y['no'], states[what][0], str(x.get('text') or '')[:LONG])
        return y['no']
