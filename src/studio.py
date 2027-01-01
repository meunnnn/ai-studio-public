"""AI Studio yerel sunucusu (yalnızca 127.0.0.1).
Kişisel veriler ve API anahtarları kod klasörüne girmez; ~/.ai-studio-public altında tutulur."""
# shutil, tempfile ve timedelta diğer modüllere `from studio import *` ile geçer
import contextlib, http.client, json, os, re, shutil, signal, socket, socketserver, subprocess, sys, tempfile, threading, time, urllib.parse, webbrowser
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.modules['studio'] = sys.modules[__name__]

import config, platform_runtime

D = platform_runtime.code_home()
os.chdir(D)

platform_runtime.ensure_search_path()
journal = config.history_dir() / 'events.jsonl'
report_path = config.history_dir() / 'Rapor.md'
lock = threading.RLock()
cache = dict(path=None, size=0, mtime=0, rows=[], bad=0, turn=0)


def rows() -> list[dict]:
    with lock:
        try:
            info = journal.stat()
        except FileNotFoundError:
            info = None
        if info is None or cache['path'] != journal or info.st_size < cache['size'] or (info.st_size == cache['size'] and info.st_mtime_ns != cache['mtime']):
            cache.update(path=journal, size=0, mtime=0, rows=[], bad=0, turn=cache.get('turn', 0) + 1)
        if info and info.st_size > cache['size']:
            with journal.open('rb') as f:
                f.seek(cache['size'])
                raw = f.read()
            raw = raw[:raw.rfind(b'\n') + 1]
            for line in raw.split(b'\n'):
                if not line.strip():
                    continue
                try:
                    e = json.loads(line)
                    if not all(isinstance(e.get(k), str) for k in ('at', 'who', 'kind', 'title', 'body')) or not isinstance(e.get('job'), (str, type(None))):
                        raise ValueError
                    cache['rows'].append(e)
                except (ValueError, AttributeError):
                    cache['bad'] += 1
            cache['size'] += len(raw)
        if info:
            cache['mtime'] = info.st_mtime_ns
        return list(cache['rows'])


def safely(fn, *args):
    try:
        return fn(*args)
    except OSError as err:
        print('Yan dosya yazılamadı:', err, file=sys.stderr)


def record(who: str, kind: str, title: str, body: str = '', **kw) -> None:
    with lock:
        journal.parent.mkdir(parents=True, exist_ok=True)
        e = dict(at=datetime.now().astimezone().isoformat(timespec='seconds'), who=who, kind=kind, title=title, body=body, **kw)
        line = json.dumps(e, ensure_ascii=False).encode('utf8') + b'\n'
        with journal.open('a+b') as f:
            if f.seek(0, 2):
                f.seek(-1, 2)
                if f.read(1) != b'\n':
                    line = b'\n' + line
            f.write(line)
        safely(write_report, e, kw)


def write_report(e: dict, kw: dict) -> None:
    report_path.parent.mkdir(parents=True, exist_ok=True)
    with report_path.open('a', encoding='utf8') as f:
        if not f.tell():
            print('# AI Studio • Yerel İşlem Günlüğü\n\n| Yerel tarih ve saat | Kim | Bölüm | İşlem |\n|---|---|---|---|', file=f)
        print('|', e['at'], '|', e['who'], '|', e['kind'], '|', e['title'], kw.get('target', ''), kw.get('job', ''), '|', file=f)


PORT = 8765
host = f'127.0.0.1:{PORT}'
boot = str(time.time_ns())
front = None  # Masaüstü uygulaması, penceresini öne getiren işlevi buraya koyar


class Server(ThreadingHTTPServer):
    # Windows'ta bu seçenek aynı portu iki programın paylaşmasına yol açar; macOS/Linux'ta ise hemen yeniden açılabilmek için gerekir.
    allow_reuse_address = not platform_runtime.IS_WIN
    daemon_threads = True

    def server_bind(self):
        """HTTPServer burada bilgisayarın tam alan adını sorar; macOS'ta bu yarım dakika sürebiliyor ve açılış zaman aşımına uğruyor."""
        socketserver.TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address[:2]


def snapshot(since: int) -> dict:
    import board, crew, jobs, project, providers, rounds
    items = rows()
    with lock:
        quota = dict(rounds.quotas)
    start = since if 0 <= since <= len(items) else 0
    crewed = crew.view()
    projs = jobs.projects()
    import awake, ideas, kit, later, phone, roles, runner, shots, terminal, updates
    cfg = config.load()
    setup_info = config.public_view(D)
    kits = kit.view()
    return dict(
        events=items[start:],
        start=start,
        total=len(items),
        bad=cache['bad'],
        boot=boot,
        paused=crew.pause_file().exists(),
        held=[n for n in config.ALL_AGENTS if crew.hold_file(n).exists()],
        live=jobs.watching(),
        later=later.view(),
        phone=phone.view(),
        quota=quota,
        notify=dict(on=cfg['notify'], quiet=cfg['quiet']),
        awake=dict(on=cfg['awake'], now=awake.now['on']),
        quotaBusy=rounds.refreshing.locked(),
        off=rounds.off(),
        **crewed,
        idle=[j['job'] for j in jobs.active() if jobs.idle(j['job'])],
        kit=kits,
        speech=kits['ses']['ready'],
        db={'state': 'kapalı'},
        talks=str(config.projects_dir()),
        projects=projs,
        setup=setup_info,
        prompts=providers.setup_prompts(D, PORT) if not since else None,
        code={p: dict(name=s.name, path=str(s), android=(s / 'android').is_dir()) for p in projs for s in [project.source(p)] if s},
        runs={p: s for p in projs for s in [runner.state(p)] if s},
        access={p: terminal.access(p) for p in projs},
        sealed=terminal.sealed(),
        adapting=list(project.busy),
        splitting=list(project.splitting),
        shooting=list(shots.busy),
        digging=list(ideas.busy),
        screens=[p for p in projs if shots.ready(p)],
        board=board.view() if start < len(items) or not since else None,
        roles=roles.view(),
        update=updates.view(),
        now=time.time(),
        version=max(f.stat().st_mtime for f in (D / 'web').iterdir()),
    )


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send(self, data: bytes, mime: str = 'application/json', status_code: int = 200):
        self.send_response(status_code)
        self.send_header('Content-Type', mime + '; charset=utf-8')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Frame-Options', 'DENY')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'no-referrer')
        policy = "default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self'; object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'; frame-src http://localhost:* http://127.0.0.1:*; img-src 'self' data: blob:; media-src 'self' blob:"
        self.send_header('Content-Security-Policy', policy)
        self.end_headers()
        self.wfile.write(data)

    def video(self, path: Path):
        size = path.stat().st_size
        first, last = 0, size - 1
        part = re.fullmatch(r'bytes=(\d*)-(\d*)', self.headers.get('Range') or '')
        if part and any(part.groups()):
            if part[1]:
                first = int(part[1])
                last = min(last, int(part[2] or last))
            else:
                first = max(0, size - int(part[2]))
            if first > last:
                self.send_response(416)
                self.send_header('Content-Range', f'bytes */{size}')
                self.end_headers()
                return
            self.send_response(206)
            self.send_header('Content-Range', f'bytes {first}-{last}/{size}')
        else:
            self.send_response(200)
        for k, v in {
            'Content-Type': 'video/' + path.suffix[1:],
            'Accept-Ranges': 'bytes',
            'Content-Length': str(last - first + 1),
            'Cache-Control': 'no-store',
            'X-Content-Type-Options': 'nosniff',
        }.items():
            self.send_header(k, v)
        self.end_headers()
        with path.open('rb') as f:
            f.seek(first)
            left = last - first + 1
            while left > 0:
                data = f.read(min(left, 1 << 18))
                if not data:
                    break
                self.wfile.write(data)
                left -= len(data)

    def send_error(self, code, *a, **k):
        """Reddedilen isteğin küçük gövdesi okunur; okunmadan kapanan bağlantıyı Windows ve macOS yanıtla birlikte koparabilir."""
        if code == 403 and self.command == 'POST':
            old = self.connection.gettimeout()
            with contextlib.suppress(OSError, ValueError):
                left, end = min(int(self.headers.get('Content-Length') or '0'), 65536), time.monotonic() + 1
                while left > 0 and time.monotonic() < end:  # Yavaş gönderen de toplam bir saniyeden çok bekletemez
                    self.connection.settimeout(max(0.01, end - time.monotonic()))
                    part = self.rfile.read1(left)
                    if not part:
                        break
                    left -= len(part)
            with contextlib.suppress(OSError):
                self.connection.settimeout(old)
            self.close_connection = True
        super().send_error(code, *a, **k)

    def known(self) -> bool:
        """Ajanın korumalı alandaki komutu veya testi paneli kullanamaz: kendi değişikliğini onaylayamaz, kayıtları okuyamaz."""
        if platform_runtime.trusted_client(self.client_address[1], PORT):
            return True
        self.send_error(403)
        return False

    def do_GET(self):
        try:
            if self.path == '/ping' or self.known():
                self.get()
        except ConnectionError:
            pass
        except (OSError, ValueError) as err:
            self.send(json.dumps({'error': str(err)[:200]}).encode('utf8'), status_code=500)

    def get(self):
        import jobs, ledger, project, providers, review
        if self.headers.get('Host') != host:
            if self.headers.get('Host') == f'localhost:{PORT}' and self.path == '/':
                self.send_response(302)
                self.send_header('Location', f'http://{host}/')
                self.send_header('Content-Length', '0')
                return self.end_headers()
            return self.send_error(403)
        parsed = urllib.parse.urlsplit(self.path)
        route = parsed.path
        query = urllib.parse.parse_qs(parsed.query)
        proj_param = (query.get('project') or [''])[0]

        if route == '/':
            page = (D / 'web/panel.html').read_bytes()
            return self.send(page.replace(b'<body>', b'<body class="test">', 1) if config.testing() else page, 'text/html')
        if route == '/app.js':
            return self.send((D / 'web/app.js').read_bytes(), 'text/javascript')
        if route == '/app.css':
            return self.send((D / 'web/app.css').read_bytes(), 'text/css')
        if route == '/ping':
            return self.send(json.dumps({'app': platform_runtime.APP_ID, 'home': platform_runtime.home_mark()}).encode('utf8'))
        if route == '/setup':
            return self.send(json.dumps({**config.public_view(D), 'prompts': providers.setup_prompts(D, PORT)}, ensure_ascii=False).encode('utf8'))
        if route == '/events':
            if self.headers.get('X-Seen') == '1':  # Panel penceresi önde
                import notify
                notify.seen()
            known_boot, _, count = self.headers.get('X-Since', '').partition(':')
            return self.send(json.dumps(snapshot(int(count) if known_boot == boot and count.isdecimal() else 0), ensure_ascii=False).encode('utf8'))
        if route == '/report':
            raw = report_path.read_bytes() if report_path.is_file() else '# AI Studio • Yerel İşlem Günlüğü\n'.encode('utf8')
            return self.send(raw, 'text/plain')
        if route == '/files' and proj_param in jobs.projects():
            return self.send(json.dumps(review.files(proj_param), ensure_ascii=False).encode('utf8'))
        if route == '/fresh' and proj_param in jobs.projects():
            return self.send(json.dumps(review.fresh(proj_param), ensure_ascii=False).encode('utf8'))
        if route == '/terminal' and proj_param in jobs.projects():
            import shell
            try:
                return self.send(json.dumps(shell.view(proj_param, int((query.get('rev') or ['-1'])[0])), ensure_ascii=False).encode('utf8'))
            except ValueError as err:
                return self.send(json.dumps({'error': str(err)[:200]}, ensure_ascii=False).encode('utf8'))
        if route == '/card' and proj_param in jobs.projects():
            import card
            try:
                return self.send(json.dumps(card.view(proj_param), ensure_ascii=False).encode('utf8'))
            except ValueError as err:
                return self.send(json.dumps({'error': str(err)[:200]}, ensure_ascii=False).encode('utf8'))
        if route == '/run' and proj_param in jobs.projects():
            import runner
            return self.send(json.dumps(runner.detail(proj_param), ensure_ascii=False).encode('utf8'))
        if route == '/ledger' and proj_param in jobs.projects():
            return self.send(json.dumps(ledger.listing(proj_param), ensure_ascii=False).encode('utf8'))
        if route == '/progress' and proj_param in jobs.projects():
            p_file = jobs.folder(proj_param) / 'Ilerleme.md'
            return self.send(p_file.read_bytes() if p_file.is_file() else b'', 'text/plain')
        if re.fullmatch(r'/images/[a-f0-9]{64}\.(png|jpeg|webp)', route):
            p = config.history_dir() / route[1:]
            return self.send(p.read_bytes(), 'image/' + p.suffix[1:]) if p.is_file() else self.send_error(404)
        if re.fullmatch(r'/videos/[a-f0-9]{64}\.(mp4|webm)', route):
            p = config.history_dir() / route[1:]
            return self.video(p) if p.is_file() else self.send_error(404)
        if re.fullmatch(r'/pack/[a-f0-9]{32}', route):
            e = next((e for e in rows() if (e.get('pack') and e['proposal'] == route[6:]) or e.get('change') == route[6:]), None)
            return self.send(json.dumps(project.view(e), ensure_ascii=False).encode('utf8')) if e else self.send_error(404)
        self.send_error(404)

    def do_POST(self):
        import autopilot, board, crew, doctor, jobs, ledger, project, providers, review, rounds
        if self.path == '/mcp':  # Ajanın komut aracı: işe özel anahtar ister, tarayıcıdan gelen istek kabul edilmez
            import terminal
            mine = terminal.owner(self.headers.get('Authorization') or '')
            if self.headers.get('Host') != host or self.headers.get('Origin') or not mine:
                return self.send_error(403)
            return terminal.answer(self, mine)
        if not self.known():
            return
        if self.headers.get('Host') != host or self.headers.get('Origin') != 'http://' + host or self.headers.get('X-Studio') != '1':
            return self.send_error(403)
        if self.path in ['/upload/image', '/upload/video', '/speech']:
            try:
                size = int(self.headers['Content-Length'])
                if self.path == '/upload/video':
                    return self.send(json.dumps({'id': review.keep_video(self.rfile, size)}).encode('utf8'))
                if not 0 < size <= 10_000_000:
                    raise ValueError('Dosya en fazla 10 MB olabilir')
                raw = self.rfile.read(size)
                if len(raw) < size:
                    raise ValueError('Yükleme yarım kaldı')
                if self.path == '/speech':
                    import speech
                    return self.send(json.dumps({'id': speech.write(raw)}).encode('utf8'))
                return self.send(json.dumps({'id': review.keep_image(raw)}).encode('utf8'))
            except (TypeError, ValueError, OSError) as err:
                return self.send(json.dumps({'error': str(err)[:200]}).encode('utf8'))

        json_routes = {
            '/job', '/steer', '/later', '/cancel', '/back', '/decision', '/effort', '/retry', '/finish',
            '/note', '/link', '/ledger', '/inspect', '/board', '/without',
            '/ideas', '/kit', '/shots', '/open', '/run', '/card', '/terminal', '/access', '/phone',
            '/providers/save', '/providers/test', '/settings', '/updates/check', '/updates/auto', '/updates/install',
            '/projects/add', '/projects/remove',
        }
        if self.path not in json_routes:  # Gövdesi okunmadan kapanan bağlantıyı macOS sıfırlar, yanıt da kaybolur
            with contextlib.suppress(ValueError):
                self.rfile.read(max(0, min(int(self.headers.get('Content-Length') or '0'), 65536)))
        if self.path == '/quota':
            return self.send(json.dumps({'id': rounds.refresh()}).encode('utf8'))
        if self.path == '/front':
            if front:
                front()
            return self.send(json.dumps({'id': bool(front)}).encode('utf8'))
        if self.path == '/shutdown':
            self.send(b'{"id": true}')
            threading.Thread(target=self.server.shutdown, daemon=True).start()
            return
        if self.path == '/doctor':
            return self.send(json.dumps({'id': doctor.run_diagnostics(D, PORT)}, ensure_ascii=False).encode('utf8'))

        if self.path in json_routes:
            try:
                size = int(self.headers.get('Content-Length') or '0')
                if not 0 < size <= 21_400_000:
                    raise ValueError('Boyut sınırı')
                x = json.loads(self.rfile.read(size))
                if self.path == '/providers/save':
                    view_out = config.update_provider(
                        x['agent'],
                        enabled=x.get('enabled'),
                        mode=x.get('mode'),
                        model=x.get('model'),
                        cli_path=x.get('cli_path'),
                        api_key=x.get('api_key'),
                        clear_key=bool(x.get('clear_key')),
                        allow_paid_failover=x.get('allow_paid_failover'),
                        onboarded=x.get('onboarded'),
                    )
                    if x.get('enabled'):
                        crew.hold_file(x['agent']).unlink(missing_ok=True)
                        crew.well(x['agent'])
                    record('Kullanıcı', 'Kontrol', f"{x['agent']} bağlantı ayarı güncellendi ({view_out['providers'][x['agent']]['mode'].upper()})")
                    return self.send(json.dumps({'id': view_out}, ensure_ascii=False).encode('utf8'))
                if self.path == '/providers/test':
                    res = providers.test_connection(
                        x['agent'], mode=x.get('mode'), model=x.get('model'), cli_path=x.get('cli_path'), api_key=x.get('api_key'),
                    )
                    return self.send(json.dumps({'id': res}, ensure_ascii=False).encode('utf8'))
                if self.path == '/ideas':
                    import ideas
                    return self.send(json.dumps({'id': ideas.ask(x['project'])}).encode('utf8'))
                if self.path in ('/shots', '/open'):
                    import shots
                    return self.send(json.dumps({'id': shots.ask(x['id']) if self.path == '/shots' else shots.launch(x['project'])}).encode('utf8'))
                if self.path == '/access':
                    import terminal
                    return self.send(json.dumps({'id': terminal.allow(x['project'], x['level'])}).encode('utf8'))
                if self.path == '/phone':
                    import phone
                    return self.send(json.dumps({'id': phone.act(x)}, ensure_ascii=False).encode('utf8'))
                if self.path == '/terminal':
                    import shell
                    return self.send(json.dumps({'id': shell.act(x)}).encode('utf8'))
                if self.path == '/card':
                    import card
                    return self.send(json.dumps({'id': card.act(x)}, ensure_ascii=False).encode('utf8'))
                if self.path == '/run':
                    import runner
                    return self.send(json.dumps({'id': runner.act(x)}, ensure_ascii=False).encode('utf8'))
                if self.path == '/kit':
                    import kit
                    return self.send(json.dumps({'id': kit.start(str(x['name']))}).encode('utf8'))
                if self.path == '/settings' and 'parallel' in x:
                    return self.send(json.dumps({'id': config.set_parallel(x['parallel'])}).encode('utf8'))
                if self.path == '/settings' and 'auto_ideas' in x:
                    return self.send(json.dumps({'id': config.switch('auto_ideas', x['auto_ideas'])}).encode('utf8'))
                if self.path == '/settings' and 'hush' in x:
                    return self.send(json.dumps({'id': config.hush(str(x['hush']), x['on'] is True)}).encode('utf8'))
                if self.path == '/settings' and ('notify' in x or 'awake' in x):
                    import notify
                    name = 'notify' if 'notify' in x else 'awake'
                    on = config.switch(name, x[name] is True)
                    record('Kullanıcı', 'Kontrol', ('Bildirimler ' if name == 'notify' else 'İş sürerken uyanık tutma ') + ('açıldı' if on else 'kapatıldı'))
                    if name == 'notify':
                        safely(notify.show, 'AI Studio', 'Bildirimler açık. İş bitince veya sana ihtiyaç olunca böyle haber veririm.') if on else safely(notify.clear)
                    return self.send(json.dumps({'id': on}).encode('utf8'))
                if self.path == '/settings':
                    allowed = config.set_paid_failover(bool(x['paid_failover']))
                    record('Kullanıcı', 'Kontrol', 'Ücretli API modeline otomatik devir ' + ('açıldı' if allowed else 'kapatıldı'))
                    return self.send(json.dumps({'id': allowed}).encode('utf8'))
                if self.path.startswith('/updates/'):
                    import updates
                    if self.path == '/updates/check':
                        out = updates.check()
                    elif self.path == '/updates/auto':
                        out = updates.set_auto(bool(x['on']))
                    else:
                        out = updates.start(str(x['version']), finish)
                        record('Kullanıcı', 'Kontrol', f"Sürüm değiştiriliyor: {updates.VERSION} → {x['version']}")
                    return self.send(json.dumps({'id': out}, ensure_ascii=False).encode('utf8'))
                if self.path == '/projects/add':
                    created = config.add_project(x['name'], x.get('path', ''))
                    jobs.ensure_project_dirs(created)
                    review.status(created)
                    safely(ledger.publish, created)
                    record('Kullanıcı', 'Kontrol', f'Yeni proje oluşturuldu: {created}')
                    return self.send(json.dumps({'id': created}, ensure_ascii=False).encode('utf8'))
                if self.path == '/projects/remove':
                    removed = config.remove_project(x['name'])
                    record('Kullanıcı', 'Kontrol', f'Proje listeden kaldırıldı: {removed}')
                    return self.send(json.dumps({'id': removed}, ensure_ascii=False).encode('utf8'))
                if self.path == '/board':
                    return self.send(json.dumps({'id': board.act(x)}).encode('utf8'))
                if self.path == '/without':
                    return self.send(json.dumps({'id': jobs.without(x['job'], x['who'])}).encode('utf8'))
                if self.path == '/inspect':
                    return self.send(json.dumps({'id': jobs.inspect(x['id'])}).encode('utf8'))
                if self.path == '/ledger':
                    return self.send(json.dumps({'id': ledger.act(x)}).encode('utf8'))
                if self.path == '/link':
                    return self.send(json.dumps({'id': project.link(x['project'], x['path'], x.get('via', ''))}).encode('utf8'))
                if self.path == '/note':
                    return self.send(json.dumps({'id': jobs.note(x)}).encode('utf8'))
                if self.path in ('/retry', '/finish'):
                    fn = jobs.retry if self.path == '/retry' else jobs.finish
                    return self.send(json.dumps({'id': fn(x['job'])}).encode('utf8'))
                if self.path == '/back':
                    import drift
                    return self.send(json.dumps({'id': drift.step_back(x['id'])}).encode('utf8'))
                if self.path == '/steer':
                    return self.send(json.dumps({'id': jobs.steer(x)}).encode('utf8'))
                if self.path == '/later':
                    import later
                    return self.send(json.dumps({'id': later.act(x)}).encode('utf8'))
                if self.path == '/effort':
                    res = autopilot.decide(x)
                elif self.path == '/decision':
                    res = review.decide(x)
                elif self.path == '/job':
                    res = jobs.submit({k: v for k, v in x.items() if k not in ('inspect', 'todo', 'lead', 'goal', 'name', 'steer', 'before')})
                else:
                    res = jobs.cancel(x['job'])
                return self.send(json.dumps({'id': res}).encode('utf8'))
            except (AttributeError, KeyError, TypeError, ValueError, OSError) as err:
                prefix = 'Eksik alan: ' if isinstance(err, KeyError) else ''
                return self.send(json.dumps({'error': prefix + str(err)[:220]}, ensure_ascii=False).encode('utf8'))

        match = re.fullmatch(r'/(hold|release)/(Codex|Claude|Gemini)', self.path)
        if match:
            action, n = match.groups()
            f = crew.hold_file(n)
            if action == 'hold':
                f.write_text('elle', 'utf8')
            else:
                f.unlink(missing_ok=True)
                crew.well(n)
            record('Kullanıcı', 'Kontrol', n + (' beklemeye alındı' if action == 'hold' else ' sırası açıldı'))
            return self.send(b'{}')
        if self.path == '/pause':
            crew.pause_file().touch()
        elif self.path == '/resume':
            crew.pause_file().unlink(missing_ok=True)
        else:
            return self.send_error(404)
        record('Kullanıcı', 'Kontrol', 'Sıra duraklatıldı' if self.path == '/pause' else 'Sıra açıldı')
        self.send(b'{}')


USAGE = """AI Studio
  studio.py                 Sunucuyu bu pencerede başlatır
  studio.py --open          Gerekirse arka planda başlatır ve paneli tarayıcıda açar
  studio.py --stop          Arka planda çalışan sunucuyu kapatır
  studio.py --doctor        Ortam ve bağlantı teşhisi (--json ile makine okunur)
  --port 8765               Kullanılacak port"""


def running_port() -> int:
    """Bu veri klasörünü kullanan sunucu açıksa portu, değilse 0."""
    port = platform_runtime.saved_port()
    info = platform_runtime.studio_at(port) if port else None
    return port if info and info.get('home') == platform_runtime.home_mark() else 0


def port_free(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        if not platform_runtime.IS_WIN:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            s.bind(('127.0.0.1', port))
            return True
        except OSError:
            return False


def open_panel(wanted: int = 0, browser: bool = True) -> int:
    """Açık sunucu varsa onu, yoksa arka planda yenisini başlatıp paneli açar. Port doluysa sıradakini kullanır."""
    port = running_port()
    if not port:
        port = wanted or next((p for p in range(8765, 8785) if port_free(p)), 0)
        if not port or not port_free(port):
            print(f'{port or "8765-8784"} portu başka bir programca kullanılıyor. Boş bir port seç: studio.py --open --port 8790')
            return 1
        log = platform_runtime.data_home() / 'sunucu.log'
        own = dict(start_new_session=True)
        if platform_runtime.IS_WIN:
            own = dict(creationflags=subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP)
        with log.open('wb') as out:
            p = subprocess.Popen([sys.executable, str(D / 'studio.py'), '--port', str(port)], cwd=D,
                                 stdin=subprocess.DEVNULL, stdout=out, stderr=out, **own)
        end = time.monotonic() + 25
        while running_port() != port:
            if p.poll() is not None or time.monotonic() > end:
                print('AI Studio başlatılamadı.\n' + log.read_text('utf8', 'replace')[-1500:])
                return 1
            time.sleep(0.2)
        p.returncode = 0  # Sunucu bilerek açık bırakılıyor; kapanış uyarısı basılmasın
    address = f'http://127.0.0.1:{port}/'
    print('AI Studio açık:', address)
    if browser:
        webbrowser.open(address)
    return 0


def tell(port: int, path: str):
    """Çalışan kendi sunucumuza komut gönderir; ulaşılamazsa None."""
    link = http.client.HTTPConnection('127.0.0.1', port, timeout=5)
    try:
        link.request('POST', path, headers={'Origin': f'http://127.0.0.1:{port}', 'X-Studio': '1'})
        return json.loads(link.getresponse().read()).get('id')
    except (OSError, ValueError, AttributeError, http.client.HTTPException):
        return None
    finally:
        link.close()


def stop_running() -> int:
    port = running_port()
    if not port:
        print('Çalışan bir AI Studio sunucusu yok.')
        return 0
    tell(port, '/shutdown')
    end = time.monotonic() + 15
    while time.monotonic() < end:
        if not platform_runtime.studio_at(port, 0.5):
            print('AI Studio kapatıldı.')
            return 0
        time.sleep(0.2)
    print('Sunucu kapanma isteğine yanıt vermedi.')
    return 1


def main(argv: list[str] | None = None) -> int:
    global PORT, host
    for stream in (sys.stdout, sys.stderr):
        # Windows konsolu Türkçe karakterleri kodlayamayınca program çökmesin
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(encoding='utf-8', errors='replace')
    if sys.version_info < (3, 11):
        sys.exit('AI Studio için Python 3.11 veya üzeri gerekir.')
    args = list(sys.argv[1:] if argv is None else argv)
    wanted = 0
    if '--port' in args:
        idx = args.index('--port')
        value = args[idx + 1] if idx + 1 < len(args) else ''
        if not (value.isascii() and value.isdecimal() and 1024 <= int(value) <= 65535):
            sys.exit('Geçerli bir port numarası girin (1024-65535): --port 8765')
        wanted = PORT = int(value)
        host = f'127.0.0.1:{PORT}'
        del args[idx:idx + 2]
    unknown = [a for a in args if a not in ('--open', '--stop', '--doctor', '--json', '--no-browser')]
    if unknown:
        print(USAGE)
        return 0 if unknown[0] in ('--help', '-h') else 2
    if '--doctor' in args:
        import doctor
        rep = doctor.run_diagnostics(D, wanted or running_port() or PORT)
        if '--json' in args:
            print(json.dumps(rep, ensure_ascii=False, indent=2))
        else:
            print(doctor.format_human(rep))
        return 0 if rep['ok'] else 1
    if '--stop' in args:
        return stop_running()
    if '--open' in args:
        return open_panel(wanted, '--no-browser' not in args)
    return serve()


def prepare() -> Server:
    """Portu ve veri klasörünü alır, önceki işleri geri yükler, arka plan işçilerini başlatır."""
    platform_runtime.unseen()
    try:
        server = Server(('127.0.0.1', PORT), Handler)
    except OSError:
        sys.exit(f'{PORT} portu kullanımda. AI Studio zaten açık olabilir; değilse başka port seç: --port {PORT + 1}')
    server.home_lock = platform_runtime.lock_home()  # Sunucu yaşadıkça tutulur; nesne silinirse kilit de bırakılır
    if not server.home_lock:
        server.server_close()
        other = running_port()
        sys.exit('AI Studio bu veri klasörüyle zaten açık' + (f': http://127.0.0.1:{other}/' if other else '.'))
    # Ancak kilit alındıktan sonra: çalışan başka bir sunucunun süreçleri yetim sayılmamalı.
    platform_runtime.reap_orphans()
    state = platform_runtime.data_home() / 'server.json'
    platform_runtime.atomic_write(state, json.dumps({'port': PORT, 'pid': os.getpid()}).encode('utf8'))
    journal.parent.mkdir(parents=True, exist_ok=True)
    if not journal.exists():
        record('Studio', 'Kurulum', 'AI Studio yerel sunucusu başlatıldı', f'http://{host}/')
    import crew, drift, ideas, jobs, sense, ledger, review, rounds, updates
    rounds.restore()
    jobs.initialize()
    for p in jobs.projects():
        review.status(p)
        safely(ledger.publish, p)
    for task in (jobs.worker, crew.pulse, drift.watch, ideas.watch, sense.watch, updates.worker, updates.sweep):
        threading.Thread(target=task, daemon=True).start()
    return server


def finish() -> None:
    """Süren onay yazımı bitsin, sonra günlük kilitliyken alt süreçler kapansın:
    yarım kalan işler hata değil "yarıda kaldı" sayılır ve sonraki açılışta sürdürülebilir."""
    import awake, notify, phone, rounds, runner, sense, shell, shots
    safely(notify.close)  # Bildirim parçacığı da günlük kilidini ister, kilitten önce kapanır
    lock.acquire(timeout=20)
    rounds.stop_all()
    safely(phone.stop)
    safely(awake.close)
    safely(sense.close)
    safely(runner.close)
    safely(shell.close)
    safely(shots.close)  # Panelin açtığı emülatör arkada kalmaz
    with contextlib.suppress(OSError):
        (platform_runtime.data_home() / 'server.json').unlink(missing_ok=True)
    print('AI Studio kapatıldı.', flush=True)
    os._exit(0)


def serve() -> int:
    server = prepare()

    def stop(*_):
        raise KeyboardInterrupt
    for name in ('SIGTERM', 'SIGHUP', 'SIGBREAK'):
        if hasattr(signal, name):
            signal.signal(getattr(signal, name), stop)
    print(f'AI Studio hazır: http://{host}/', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finish()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
