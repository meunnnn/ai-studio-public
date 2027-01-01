"""Panel içi terminal: komutu yalnızca kullanıcı yazar, kendi bilgisayarında kendi yetkisiyle çalışır.
Ajanların bu terminale erişimi yoktur. Yazılanlar ve çıktı yalnızca bellekte tutulur, kayıtlara geçmez."""
from studio import *
import codecs, secrets
import jobs, platform_runtime, project, rounds

KEEP = 60000  # Tutulan çıktı (karakter)
rooms: dict[str, dict] = {}
guard = threading.RLock()


def room(p: str) -> dict:
    src = project.source(p)
    if not src:
        raise ValueError('Önce projeye kod klasörü bağla')
    with guard:
        r = rooms.setdefault(p, dict(root=str(src), cwd=str(src), text='', rev=0, p=None, past=[]))
        if r['root'] != str(src) and not r['p']:  # Projeye başka klasör bağlandı
            r.update(root=str(src), cwd=str(src), rev=r['rev'] + 1)
        return r


def add(r: dict, text: str) -> None:
    """Renk kodlarını atar; satır başına dönen ilerleme çubukları tek satırda kalır."""
    text = re.sub(r'\x1b(?:\[[0-9;?]*[ -/]*[@-~]|\][^\x07\x1b]*(?:\x07|\x1b\\)?|[@-Z\\-_])', '', text)
    with guard:
        whole = r['text'] + text
        cut = whole.rfind('\n', 0, len(r['text'])) + 1
        tail = whole[cut:].replace('\r\n', '\n')
        if '\r' in tail:
            tail = '\n'.join((line[:-1].rsplit('\r', 1)[-1] + '\r' if line.endswith('\r') else line.rsplit('\r', 1)[-1]) for line in tail.split('\n'))
        r['text'] = (whole[:cut] + tail)[-KEEP:]
        r['rev'] += 1


def start(p: str, command: str, where: Path | None = None) -> str:
    command = str(command or '').strip()
    if not command or len(command) > 4000 or '\0' in command:
        raise ValueError('Komut boş veya çok uzun')
    r = room(p)
    with guard:
        if r['p']:
            raise ValueError('Önceki komut sürüyor')
        if command in ('cls', 'clear'):
            r.update(text='', rev=r['rev'] + 1)
            return p
        if where:  # Kayıtlı komut kendi klasöründe çalışır, orası yoksa hiç çalışmaz
            if not where.is_dir():
                raise ValueError('Komutun klasörü bulunamadı')
            r['cwd'] = str(where)
        elif not Path(r['cwd']).is_dir():
            r['cwd'] = r['root']
        mark = 'studio-' + secrets.token_hex(12)  # Komut bitince bulunduğu klasörü bildirir
        if platform_runtime.IS_WIN:
            text = '$ProgressPreference="SilentlyContinue";[Console]::OutputEncoding=[Text.Encoding]::UTF8\n' + \
                   "Set-Location -LiteralPath '" + re.sub("(['\u2018\u2019\u201a\u201b])", r'\1\1', r['cwd']) + "' -ErrorAction Stop\n" + command + \
                   '\n$studioTamam=$?; $studioKod=if($null -ne $LASTEXITCODE){$LASTEXITCODE}elseif($studioTamam){0}else{1}\n' + \
                   f'[Console]::Out.WriteLine("`n{mark}"+(Get-Location -PSProvider FileSystem).ProviderPath); exit $studioKod'
            # Dosyadan çalışır: satır içi komutta PowerShell hataları okunmaz bir XML olarak yazar
            file = platform_runtime.data_home() / 'calistir' / ('komut-' + secrets.token_hex(6) + '.ps1')
            platform_runtime.atomic_write(file, text.encode('utf-8-sig'), private=True)
            cmd = ['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(file)]
            more = dict(creationflags=subprocess.CREATE_NO_WINDOW)
            base = platform_runtime.data_home()  # Kabuğun kendi klasörü kilitlenir; projenin klasörü silinebilir kalmalı
        else:
            own = os.environ.get('SHELL', '')
            cmd = [own if Path(own).name in ('bash', 'zsh') else '/bin/sh', '-c', command + f"\nstudio_kod=$?\nprintf '\\n{mark}%s\\n' \"$PWD\"\nexit $studio_kod"]
            file, more, base = None, {}, r['cwd']
        env = platform_runtime.isolated_cli_env({'FORCE_COLOR': '0', 'PYTHONUNBUFFERED': '1', 'PYTHONIOENCODING': 'utf-8'})
        try:
            q = rounds.start(cmd, env=env, cwd=base, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, bufsize=0, **more)
        except (OSError, ValueError):
            if file:
                file.unlink(missing_ok=True)
            raise
        r['p'] = q
        r['past'] = [*[x for x in r['past'] if x != command], command][-50:]
        add(r, ('' if not r['text'] or r['text'].endswith('\n') else '\n') + '> ' + command + '\n')
    threading.Thread(target=read, args=(r, q, mark, file), daemon=True).start()
    return p


def read(r: dict, q, mark: str, file: Path | None) -> None:
    decode = codecs.getincrementaldecoder('utf8')('replace')
    held = ''
    try:
        while True:
            raw = q.stdout.read(4096)
            held += decode.decode(raw, final=not raw)
            at = held.find(mark)
            if at < 0:  # İşaretin yarısı gelmiş olabilir, son parça bekletilir
                safe = len(held) if not raw else max(0, held.rfind('\n')) if '\nstudio-'.startswith(held[max(0, held.rfind('\n')):][:8]) else len(held)
                if safe:
                    add(r, held[:safe])
                held = held[safe:]
            if not raw:
                break
        at = held.find(mark)
        if at >= 0:
            add(r, held[:at].rstrip('\r\n') + '\n' if held[:at].strip() else '')
            where = held[at + len(mark):].splitlines()[0].strip()
            if where and Path(where).is_dir():
                r['cwd'] = where
        code = q.wait()
        code -= (code >= 1 << 31) << 32  # Windows eksi kodları işaretsiz bildirir
    except (OSError, ValueError):
        code = q.poll()
    if file:  # Hata satırında geçici dosyanın adı görünmesin
        with guard:
            r['text'] = r['text'].replace(str(file), 'komut')
    with guard:
        stopped = r.pop('halt', False)
        if r['text'].endswith('\r'):
            r['text'] = r['text'][:-1] + '\n'
        r['p'] = None
        if stopped or code:
            add(r, ('' if r['text'].endswith('\n') else '\n') + ('Durduruldu' if stopped else f'Çıkış kodu: {code}') + '\n')
        r['rev'] += 1
    platform_runtime.release_contained(q)
    if file:
        with contextlib.suppress(OSError):
            file.unlink(missing_ok=True)


def say(p: str, line: str) -> str:
    """Çalışan program soru sorarsa cevabı ona gönderir."""
    r = room(p)
    q = r['p']
    if not q:
        raise ValueError('Çalışan komut yok')
    line = str(line or '')[:4000]
    try:
        q.stdin.write((line + '\n').encode('utf8'))
        q.stdin.flush()
    except (OSError, ValueError):
        raise ValueError('Program artık cevap beklemiyor')
    add(r, line + '\n')
    return p


def stop(p: str) -> str:
    r = room(p)
    with guard:
        q = r['p']
        if q:
            r['halt'] = True
    if q:
        platform_runtime.kill_contained(q)
    return p


def close() -> None:
    for r in list(rooms.values()):
        if r['p']:
            platform_runtime.kill_contained(r['p'])


def view(p: str, rev: int) -> dict:
    r = room(p)
    with guard:
        return dict(cwd=r['cwd'], running=bool(r['p']), rev=r['rev'], past=r['past'], text=None if rev == r['rev'] else r['text'])


def act(x: dict) -> str:
    p, do = x['project'], x['do']
    if p not in jobs.projects():
        raise ValueError('Proje bulunamadı')
    if do == 'run':
        return start(p, x.get('text'))
    if do == 'say':
        return say(p, x.get('text'))
    if do == 'stop':
        return stop(p)
    raise ValueError('Bilinmeyen işlem')
