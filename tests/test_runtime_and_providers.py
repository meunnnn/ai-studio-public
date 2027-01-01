"""Çapraz platform çalışma katmanı, sağlayıcı sözleşmesi, SSE UTF-8 akışı,
dinamik ajan kadrosu, --doctor teşhisi ve yerel HTTP güvenlik başlığı testleri."""
import contextlib, http.client, http.server, json, os, shutil, socket, subprocess, sys, tempfile, threading, time, unittest, uuid, urllib.error, urllib.parse, urllib.request
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'src'))


os.environ['AI_STUDIO_RELEASES'] = 'off'  # Testler GitHub'a bağlanmaz
os.environ['AI_STUDIO_NOTIFY'] = 'off'


class RuntimeAndProviderTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        os.environ['AI_STUDIO_HOME'] = self._tmp.name
        import config, crew, rounds
        rounds.quotas.clear()
        crew.seats.clear()
        crew.wants.clear()
        crew.waiting.clear()
        crew.faults.clear()
        crew.rest.clear()

    def tearDown(self):
        os.environ.pop('AI_STUDIO_HOME', None)
        self._tmp.cleanup()

    def test_clean_env_isolates_ambient_api_keys(self):
        import platform_runtime
        old = os.environ.get('OPENAI_API_KEY')
        os.environ['OPENAI_API_KEY'] = 'dummy_openai_ambient_value'
        try:
            detected = platform_runtime.has_ambient_api_env()
            self.assertIn('OPENAI_API_KEY', detected)
            clean = platform_runtime.isolated_cli_env()
            self.assertNotIn('OPENAI_API_KEY', clean)
        finally:
            if old is None:
                os.environ.pop('OPENAI_API_KEY', None)
            else:
                os.environ['OPENAI_API_KEY'] = old

    def test_credentials_masked_and_never_exposed_in_public_view(self):
        import config
        self.assertTrue(config.needs_onboarding())
        config.update_provider('Claude', mode='api', api_key='dummy_claude_secret_9876', enabled=True)
        view = config.public_view(ROOT)
        serialized = json.dumps(view)
        self.assertNotIn('dummy_claude_secret_9876', serialized)
        self.assertTrue(view['providers']['Claude']['hasKey'])
        self.assertTrue(view['providers']['Claude']['maskedKey'].endswith('9876'))
        # Proje eklenmeden onboarding tamamlanmış sayılmaz
        self.assertTrue(view['needsOnboarding'])
        proj = config.add_project('Deneme Projesi')
        self.assertEqual(proj, 'Deneme Projesi')
        view2 = config.public_view(ROOT)
        self.assertFalse(view2['needsOnboarding'])
        self.assertEqual(view2['activeAgents'], ['Claude'])

    def test_dynamic_heirs_respects_paid_api_failover_opt_in(self):
        import config, crew
        config.update_provider('Claude', mode='cli', enabled=True)
        config.update_provider('Codex', mode='api', api_key='dummy_openai_secret_1234', enabled=True)
        # Varsayılan olarak abonelik CLI'dan ücretli API'ye otomatik devir kapalıdır
        self.assertEqual(crew.heirs_of('Claude'), [])
        config.update_provider('Codex', allow_paid_failover=True)
        self.assertEqual(crew.heirs_of('Claude'), ['Codex'])
        # Ancak klasör içi araç gerektiren görevde API ajanı devralamaz
        self.assertEqual(crew.heirs_of('Claude', require_workspace_tools=True), [])

    def test_sse_incremental_utf8_decoding_handles_split_multibyte_chars(self):
        import providers
        # 'ğüşiöçİ' çok baytlı UTF-8 dizisini bayt ortasından bölen sahte akış
        sample = 'data: {"type":"content_block_delta","delta":{"type":"text_delta","text":"Çalışma ğüşiöçİ tamam"}}\n\ndata: [DONE]\n'
        raw = sample.encode('utf8')

        class SplitStream:
            def __init__(self, data: bytes):
                self.data = data
                self.pos = 0

            def read(self, _size: int = 1024) -> bytes:
                if self.pos >= len(self.data):
                    return b''
                # Her okumada yalnızca 3 bayt döndürerek UTF-8 karakterlerini ortadan böl
                end = min(len(self.data), self.pos + 3)
                chunk = self.data[self.pos:end]
                self.pos = end
                return chunk

        lines = list(providers._iter_sse_lines(SplitStream(raw)))
        data_lines = [l[5:].strip() for l in lines if l.startswith('data:') and l[5:].strip() != '[DONE]']
        self.assertEqual(len(data_lines), 1)
        extracted = providers._extract_sse_text('Claude', json.loads(data_lines[0]))
        self.assertEqual(extracted, 'Çalışma ğüşiöçİ tamam')

    def test_contained_process_termination(self):
        import platform_runtime
        p = platform_runtime.popen_contained(
            [sys.executable, '-c', 'import time; time.sleep(30)'],
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        try:
            self.assertIsNone(p.poll())
            platform_runtime.kill_contained(p)
            p.wait(timeout=5)
            self.assertIsNotNone(p.poll())
        finally:
            if p.stdout:
                p.stdout.close()
            if p.stderr:
                p.stderr.close()
            platform_runtime.release_contained(p)

    def test_doctor_json_masks_secrets(self):
        import config, doctor
        config.update_provider('Gemini', mode='api', api_key='dummy_gemini_secret_9911', enabled=True)
        rep = doctor.run_diagnostics(ROOT, port=58765)
        raw = json.dumps(rep)
        self.assertNotIn('dummy_gemini_secret_9911', raw)
        self.assertTrue(rep['providers']['Gemini']['api_key_masked'].endswith('9911'))
        self.assertTrue(rep['python_supported'])

    def test_pure_stdlib_png_header_validation(self):
        import review
        # 1x1 geçerli PNG başlığı
        png_1x1 = (
            b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR'
            b'\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde'
            b'\x00\x00\x00\x00IEND\xaeB`\x82'
        )
        fmt, w, h = review._detect_image_info(png_1x1)
        self.assertEqual((fmt, w, h), ('png', 1, 1))

    def test_http_server_csrf_and_onboarding_endpoints(self):
        import studio
        # Boş bir yerel port üzerinde HTTP güvenlik ve kurulum uçlarını doğrula
        old_port, old_host = studio.PORT, studio.host
        srv = studio.Server(('127.0.0.1', 0), studio.Handler)
        port = srv.server_address[1]
        studio.PORT = port
        studio.host = f'127.0.0.1:{port}'
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            # 1. GET /setup çalışmalı ve hazır promptları döndürmeli
            req = urllib.request.Request(f'http://127.0.0.1:{port}/setup', headers={'Host': f'127.0.0.1:{port}'})
            with urllib.request.urlopen(req, timeout=5) as resp:
                setup = json.loads(resp.read().decode('utf8'))
                self.assertTrue(setup['needsOnboarding'])
                self.assertIn('Claude', setup['prompts'])
                self.assertEqual(len(setup['comingSoon']), 5)

            # 2. X-Studio ve Origin başlığı olmadan POST 403 dönmeli
            bad_req = urllib.request.Request(
                f'http://127.0.0.1:{port}/projects/add',
                data=json.dumps({'name': 'Test'}).encode('utf8'),
                headers={'Host': f'127.0.0.1:{port}'},
                method='POST',
            )
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(bad_req, timeout=5)
            self.assertEqual(ctx.exception.code, 403)
            ctx.exception.close()

            # 3. Geçerli yerel başlıklarla proje oluşturulabilmeli
            good_req = urllib.request.Request(
                f'http://127.0.0.1:{port}/projects/add',
                data=json.dumps({'name': 'Yeni Uygulama'}).encode('utf8'),
                headers={
                    'Host': f'127.0.0.1:{port}',
                    'Origin': f'http://127.0.0.1:{port}',
                    'X-Studio': '1',
                    'Content-Type': 'application/json',
                },
                method='POST',
            )
            with urllib.request.urlopen(good_req, timeout=5) as resp:
                out = json.loads(resp.read().decode('utf8'))
                self.assertEqual(out['id'], 'Yeni Uygulama')
        finally:
            srv.shutdown()
            srv.server_close()
            studio.PORT, studio.host = old_port, old_host


# Gerçek CLI yerine geçen sahte araç: argümanları, stdin'i ve ortamı kaydeder, sağlayıcının akış biçiminde yanıtlar.
FAKE_CLI = r"""
import json, os, pathlib, sys
name, args = sys.argv[1], sys.argv[2:]
home = pathlib.Path(__file__).parent
if args[:1] == ['--version']:
    print(name + ' 9.9.9'); sys.exit()
if args[:1] == ['models']:
    print('Fetching available models...\ngemini-test-1\tGemini Test'); sys.exit()
if args[:2] in (['auth', 'status'], ['login', 'status']):
    print('{"loggedIn": true}'); sys.exit()
if not any(a in args for a in ('exec', '-p', 'stream-json')):
    sys.exit(3)
sent = sys.stdin.buffer.read().decode('utf8')
(home / (name + '.json')).write_text(json.dumps(dict(args=args, sent=sent, cwd=os.getcwd(), env=dict(os.environ))), 'utf8')
if 'Edit' in ' '.join(args):
    f = pathlib.Path('merhaba.txt')
    f.write_bytes(f.read_bytes().replace(b'eski', b'yeni'))
say = lambda d: print(json.dumps(d), flush=True)
if name == 'claude':
    say(dict(type='system', subtype='init', model='claude-gercek-1'))
    say(dict(type='result', subtype='success', is_error=False, result='Yanıt: ğüşiöç', session_id='s'))
elif name == 'codex':
    pathlib.Path(args[args.index('-o') + 1]).write_text('Yanıt: ğüşiöç', 'utf8')
else:
    say(dict(event='step_update', step_update=dict(step_index=0, step_type='agent_response', text_delta='Yanıt: ')))
    say(dict(event='result', result=dict(status='SUCCESS', response='Yanıt: ğüşiöç', conversation_id='c')))
"""
TRICKY = 'ilk satır "tırnak" & echo SIZDI > sizdi.txt\nikinci satır %PATH% ğüş'


class Sse(http.server.BaseHTTPRequestHandler):
    """Yerel sahte sağlayıcı API'si."""
    script, seen, gate = [], [], threading.Event()
    status = 200

    def log_message(self, *args):
        pass

    def do_GET(self):
        self.reply(200, json.dumps({'data': [{'id': 'claude-sonnet-5-6'}, {'id': 'baska-model'}]}).encode())

    def reply(self, status, raw):
        self.send_response(status)
        self.send_header('Content-Length', str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_POST(self):
        Sse.seen.append((self.path, dict(self.headers), json.loads(self.rfile.read(int(self.headers['Content-Length'])))))
        if Sse.status != 200:
            return self.reply(Sse.status, b'{"error": {"message": "hata"}}')
        self.send_response(200)
        self.send_header('Content-Type', 'text/event-stream')
        self.end_headers()
        with contextlib.suppress(OSError):
            for step in Sse.script:
                if step == 'BEKLE':
                    Sse.gate.wait(8)
                else:
                    self.wfile.write(b'data: ' + json.dumps(step).encode() + b'\n\n')
                    self.wfile.flush()


class HardeningTests(unittest.TestCase):
    """Herkese açık sürümden önce bulunan hataların geri gelmesini önleyen testler."""
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.tmp = Path(self._tmp.name).resolve()
        self.home = self.tmp / 'veri'
        os.environ['AI_STUDIO_HOME'] = str(self.home)
        import platform_runtime
        platform_runtime._found.clear()

    def tearDown(self):
        os.environ.pop('AI_STUDIO_HOME', None)
        self._tmp.cleanup()

    def fake_cli(self, name):
        script = self.tmp / 'sahte_cli.py'
        script.write_text(FAKE_CLI, 'utf8')
        if os.name == 'nt':
            path = self.tmp / (name + '.cmd')  # npm'nin Windows'ta kurduğu sarmalayıcıyla aynı tür
            path.write_text(f'@"{sys.executable}" "{script}" {name} %*\r\n', 'utf8')
        else:
            path = self.tmp / name
            path.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{script}" {name} "$@"\n', 'utf8')
            path.chmod(0o755)
        return str(path)

    def ask(self, agent, name, **job):
        import config, jobs
        config.add_project('Deneme')
        config.update_provider(agent, mode='cli', cli_path=self.fake_cli(name), enabled=True)
        j = {'job': 'is-' + name, 'project': 'Deneme', **job}
        answer, _ = jobs.request(j, agent, TRICKY, 'medium', {'text': ''})
        self.assertEqual(answer, 'Yanıt: ğüşiöç')
        return json.loads((self.tmp / (name + '.json')).read_text('utf8'))

    # ---- CLI çağrıları ----
    def test_prompts_go_through_stdin_never_the_command_line(self):
        for agent, name in (('Claude', 'claude'), ('Codex', 'codex'), ('Gemini', 'agy')):
            with self.subTest(agent):
                got = self.ask(agent, name)
                sent = got['sent'].replace('\r\n', '\n')
                if agent == 'Gemini':
                    sent = json.loads(sent)['message']['content']
                self.assertEqual(sent, TRICKY)
                self.assertFalse(any('tırnak' in a or 'SIZDI' in a for a in got['args']))
                self.assertNotIn('--model', got['args'], 'Model seçilmediyse karar CLI\'nin olmalı')
                self.assertEqual(list(self.tmp.rglob('sizdi.txt')), [])

    def test_chat_agents_get_no_write_or_shell_tools(self):
        args = self.ask('Claude', 'claude')['args']
        self.assertEqual(args[args.index('--tools') + 1], '')
        args = self.ask('Codex', 'codex')['args']
        self.assertEqual(args[args.index('--sandbox') + 1], 'read-only')
        args = self.ask('Gemini', 'agy')['args']
        self.assertEqual(args[args.index('--mode') + 1], 'plan')
        args = self.ask('Gemini', 'agy', room=str(self.tmp), write=True)['args']
        self.assertEqual(args[args.index('--mode') + 1], 'accept-edits', 'auto modu klasör dışına yazabilir')
        import jobs
        for writes in (False, True):
            rules = jobs.agy_permissions(self.tmp, writes)['permissions']
            self.assertIn('command(*)', rules['deny'])
            self.assertEqual(any(r.startswith('write_file') for r in rules['allow']), writes)

    def test_nested_session_and_api_variables_do_not_reach_cli(self):
        names = {'ANTHROPIC_API_KEY': 'x', 'CLAUDECODE': '1', 'CLAUDE_CODE_SESSION_ID': 'x', 'CLAUDE_CONFIG_DIR': str(self.tmp)}
        before = {k: os.environ.get(k) for k in names}
        os.environ.update(names)
        try:
            env = self.ask('Claude', 'claude')['env']
        finally:
            for k, v in before.items():
                os.environ.pop(k) if v is None else os.environ.update({k: v})
        self.assertNotIn('ANTHROPIC_API_KEY', env)
        self.assertNotIn('CLAUDECODE', env)
        self.assertNotIn('CLAUDE_CODE_SESSION_ID', env)
        self.assertEqual(env['CLAUDE_CONFIG_DIR'], str(self.tmp))
        self.assertEqual(env['CLAUDE_CODE_EFFORT_LEVEL'], 'medium')

    def test_cli_login_probe(self):
        import providers
        got = providers.test_connection('Gemini', mode='cli', cli_path=self.fake_cli('agy'))
        self.assertTrue(got['ok'], got)
        self.assertEqual(got['models'], ['gemini-test-1'])

    # ---- API akışı ----
    @contextlib.contextmanager
    def api(self, *script, status=200):
        import config, providers
        srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Sse)
        srv.daemon_threads = True
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        old = dict(providers.API_BASE)
        providers.API_BASE.update(dict.fromkeys(old, f'http://127.0.0.1:{srv.server_address[1]}/v1'))
        Sse.script, Sse.seen, Sse.gate, Sse.status = list(script), [], threading.Event(), status
        for n in config.ALL_AGENTS:
            config.set_api_key(n, 'deneme-anahtari')
        try:
            yield
        finally:
            Sse.gate.set()
            providers.API_BASE.update(old)
            srv.shutdown()
            srv.server_close()

    CLAUDE_END = {'type': 'message_delta', 'delta': {'stop_reason': 'end_turn'}}

    @staticmethod
    def said(text):
        return {'type': 'content_block_delta', 'delta': {'type': 'text_delta', 'text': text}}

    def test_api_stream_is_live(self):
        """İlk parça, yanıtın kalanı gelmeden ekrana ulaşmalı."""
        import providers
        with self.api(self.said('bir'), 'BEKLE', self.said(' iki'), self.CLAUDE_END):
            began = time.monotonic()
            answer, model = providers.stream_api('Claude', 'soru', on_delta=lambda t: Sse.gate.set())
            self.assertLess(time.monotonic() - began, 5, 'Akış tamponda bekletildi')
            self.assertEqual((answer, model), ('bir iki', 'claude-sonnet-5-6'))
            self.assertNotIn('deneme-anahtari', Sse.seen[0][0])

    def test_api_formats_for_openai_and_gemini(self):
        import providers
        with self.api({'choices': [{'delta': {'content': 'selam'}}]}, {'choices': [{'delta': {}, 'finish_reason': 'stop'}]}):
            self.assertEqual(providers.stream_api('Codex', 'x')[0], 'selam')
        parts = [{'text': 'iç düşünce', 'thought': True}, {'text': 'selam'}]
        with self.api({'candidates': [{'content': {'parts': parts}, 'finishReason': 'STOP'}]}):
            self.assertEqual(providers.stream_api('Gemini', 'x')[0], 'selam')

    def test_api_cancel_and_timeout_work_while_server_is_silent(self):
        import providers
        for code, options in (('CANCELLED', {'cancel_check': lambda: False}), ('TIMEOUT', {'timeout': 1})):
            with self.subTest(code), self.api(self.said('bir'), 'BEKLE'):
                began = time.monotonic()
                with self.assertRaises(providers.ProviderError) as ctx:
                    providers.stream_api('Claude', 'x', **options)
                self.assertEqual(ctx.exception.code, code)
                self.assertLess(time.monotonic() - began, 6)

    def test_api_incomplete_answers_are_errors(self):
        import providers
        cut = {'type': 'message_delta', 'delta': {'stop_reason': 'max_tokens'}}
        fail = {'type': 'error', 'error': {'type': 'rate_limit_error', 'message': 'yavaş'}}
        for script, code in (([self.said('a'), cut], 'CONFIG'), ([self.said('a')], 'NETWORK'), ([self.said('a'), fail], 'QUOTA')):
            with self.subTest(code), self.api(*script), self.assertRaises(providers.ProviderError) as ctx:
                providers.stream_api('Claude', 'x')
            self.assertEqual(ctx.exception.code, code)
        for status, code in ((401, 'AUTH'), (404, 'CONFIG'), (429, 'QUOTA'), (500, 'NETWORK')):
            with self.subTest(status), self.api(status=status), self.assertRaises(providers.ProviderError) as ctx:
                providers.stream_api('Claude', 'x')
            self.assertEqual(ctx.exception.code, code)

    def test_testing_a_key_saves_nothing(self):
        import config, providers
        with self.api():
            config.set_api_key('Claude', '')
            before = config.load()
            got = providers.test_connection('Claude', mode='api', api_key='yeni-anahtar-1234')
            self.assertTrue(got['ok'], got)
            self.assertIn('baska-model', got['models'])
            self.assertIn('Uyarı', providers.test_connection('Claude', mode='api', api_key='x', model='olmayan')['detail'])
            self.assertEqual(config.load(), before)
            self.assertEqual(config.get_api_key('Claude'), '')

    # ---- Ayarlar, dosyalar ----
    def test_config_guards(self):
        import config
        for bad in ('CON', 'nul.txt', 'a/b', '..', 'nokta.', ''):
            with self.subTest(bad), self.assertRaises(ValueError):
                config.add_project(bad)
        self.assertEqual(config.add_project('Uygulama'), config.add_project('UYGULAMA'))
        for bad in (Path.home(), ROOT, self.home):
            with self.subTest(str(bad)), self.assertRaises(ValueError):
                config.add_project('Kod', str(bad))
        with self.assertRaises(ValueError):
            config.update_provider('Claude', model='x & calc')
        config.update_provider('Claude', mode='api', api_key='anahtar-12345', enabled=True)
        config.update_provider('Claude', clear_key=True)
        self.assertEqual(config.active_agents(), [])

    def test_broken_config_is_kept_aside(self):
        import config
        config.add_project('Eski')
        config.config_path().write_text('{bozuk', 'utf8')
        self.assertEqual(config.projects_list(), [])
        self.assertEqual(len(list(self.home.glob('config.bozuk-*.json'))), 1)

    def test_atomic_write_keeps_file_mode_and_locks_secrets(self):
        import config, platform_runtime
        f = self.tmp / 'calistir.sh'
        f.write_text('eski', 'utf8')
        config.set_api_key('Claude', 'anahtar-12345')
        if os.name == 'nt':
            acl = subprocess.run(['icacls', str(config.credentials_path())], capture_output=True, text=True, errors='replace').stdout
            self.assertEqual(acl.count(':('), 1, acl)
            subprocess.run(['icacls', str(f), '/inheritance:d', '/grant', '*S-1-5-18:(F)', '*S-1-5-32-544:(F)', '*S-1-3-4:(F)'], check=True, capture_output=True)
            self.assertTrue(platform_runtime.restrict_permissions(f))
            acl = subprocess.run(['icacls', str(f)], capture_output=True, text=True, errors='replace').stdout
            self.assertEqual(acl.count(':('), 1, acl)
        else:
            f.chmod(0o755)
            self.assertEqual(config.credentials_path().stat().st_mode & 0o777, 0o600)
        mode = f.stat().st_mode
        platform_runtime.atomic_write(f, b'yeni')
        self.assertEqual((f.read_bytes(), f.stat().st_mode), (b'yeni', mode))

    # ---- Süreçler ----
    @staticmethod
    def alive(pid):
        if os.name == 'nt':
            out = subprocess.run(['tasklist', '/FI', f'PID eq {pid}', '/NH'], capture_output=True, text=True, errors='replace').stdout
            return str(pid) in out
        out = subprocess.run(['ps', '-o', 'stat=', '-p', str(pid)], capture_output=True, text=True).stdout.strip()
        return bool(out) and not out.startswith('Z')

    def test_killing_a_process_takes_its_children_too(self):
        import platform_runtime
        code = 'import subprocess,sys,time; c=subprocess.Popen([sys.executable,"-c","import time;time.sleep(60)"]); print(c.pid,flush=True); time.sleep(60)'
        p = platform_runtime.popen_contained([sys.executable, '-c', code], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, text=True)
        child = int(p.stdout.readline())
        self.assertTrue(self.alive(child))
        platform_runtime.kill_contained(p)
        p.wait(5)
        p.stdout.close()
        platform_runtime.release_contained(p)
        end = time.monotonic() + 5
        while self.alive(child) and time.monotonic() < end:
            time.sleep(0.1)
        self.assertFalse(self.alive(child), 'Torun süreç açık kaldı')

    def test_orphans_from_a_crash_are_reaped(self):
        import platform_runtime
        extra = {} if os.name == 'nt' else {'start_new_session': True}
        p = subprocess.Popen([sys.executable, '-c', 'import time;time.sleep(60)'], stdin=subprocess.DEVNULL, **extra)
        other = subprocess.Popen([sys.executable, '-c', 'import time;time.sleep(60)'], stdin=subprocess.DEVNULL, **extra)
        try:
            platform_runtime._record_pid(p.pid, p.pid, platform_runtime._process_birth_marker(p.pid))
            platform_runtime._record_pid(other.pid, other.pid, 'başka zaman')  # aynı PID'yi sonradan alan yabancı süreç
            self.assertEqual(platform_runtime.reap_orphans(), 1)
            p.wait(5)
            self.assertIsNone(other.poll())
        finally:
            for x in (p, other):
                x.kill()
                x.wait(5)

    # ---- Gerçek sunucu ----
    def studio(self, *args):
        return subprocess.run([sys.executable, str(ROOT / 'studio.py'), *args], stdin=subprocess.DEVNULL, capture_output=True,
                              encoding='utf8', errors='replace', timeout=60, env={**os.environ, 'PYTHONIOENCODING': 'cp1252'})

    def call(self, port, path, body=None, host=None, raw=False):
        own = f'127.0.0.1:{port}'
        req = urllib.request.Request(
            f'http://{own}{path}', data=None if body is None else json.dumps(body).encode(),
            headers={'Host': host or own, **({} if body is None else {'Origin': f'http://{own}', 'X-Studio': '1'})})
        with urllib.request.urlopen(req, timeout=15) as resp:
            if raw:
                return resp.read().decode('utf8'), resp.headers
            got = json.loads(resp.read())
        self.assertNotIn('error', got)
        return got

    def wait_for(self, port, test, what):
        end = time.monotonic() + 30
        while time.monotonic() < end:
            events = self.call(port, '/events')['events']
            hit = next((e for e in events if test(e)), None)
            if hit:
                return hit
            time.sleep(0.2)
        self.fail(what + ' gelmedi: ' + json.dumps([(e['who'], e.get('phase'), e['body'][:200]) for e in events[-6:]], ensure_ascii=False))

    def test_server_lifecycle_and_full_approval_flow(self):
        with socket.socket() as s:
            s.bind(('127.0.0.1', 0))
            port = s.getsockname()[1]
        code = self.tmp / 'uygulama'
        code.mkdir()
        (code / 'merhaba.txt').write_bytes(b'eski metin\n')
        first = self.studio('--open', '--no-browser', '--port', str(port))
        self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
        try:
            # Başlatıcı ikinci kez açılınca yeni sunucu değil, aynı adres
            again = self.studio('--open', '--no-browser')
            self.assertIn(f'127.0.0.1:{port}/', again.stdout)
            # Aynı veri klasörüyle ikinci sunucu reddedilir ve çalışan sunucu etkilenmez
            second = self.studio('--port', str(port + 1 if port < 65535 else port - 1))
            self.assertNotEqual(second.returncode, 0)
            self.assertIn('zaten açık', second.stderr)

            page, headers = self.call(port, '/', raw=True)
            self.assertIn('<title>AI Studio</title>', page)
            self.assertIn("script-src 'self';", headers['Content-Security-Policy'])
            link = http.client.HTTPConnection('127.0.0.1', port, timeout=10)
            link.request('GET', '/', headers={'Host': f'localhost:{port}'})
            moved = link.getresponse()
            self.assertEqual((moved.status, moved.headers['Location']), (302, f'http://127.0.0.1:{port}/'))
            link.close()
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                self.call(port, '/events', host='kotu.example')
            self.assertEqual(ctx.exception.code, 403)
            ctx.exception.close()
            self.assertIn(f'--port {port}' if port != 8765 else 'studio.py', self.call(port, '/setup')['prompts']['Claude'])
            self.assertTrue(self.call(port, '/settings', {'paid_failover': True})['id'])
            seen = self.call(port, '/events')['update']
            self.assertFalse(seen['latest'] or seen['required'])
            self.assertFalse(self.call(port, '/updates/auto', {'on': False})['id'])
            self.assertFalse(self.call(port, '/events')['update']['auto'])
            self.assertFalse(self.call(port, '/front', {})['id'], 'Tarayıcı kipinde öne getirilecek pencere yok')

            # İlk kurulum: proje, kod klasörü, sahte CLI ile bağlantı testi ve etkinleştirme
            self.call(port, '/projects/add', {'name': 'Deneme', 'path': str(code)})
            cli = self.fake_cli('claude')
            self.assertTrue(self.call(port, '/providers/test', {'agent': 'Claude', 'mode': 'cli', 'cli_path': cli})['id']['ok'])
            view = self.call(port, '/providers/save', {'agent': 'Claude', 'mode': 'cli', 'cli_path': cli, 'enabled': True})['id']
            self.assertFalse(view['needsOnboarding'])

            # Ajan kopyada düzenler, gerçek dosya ancak onayla değişir, geri al eski haline döndürür
            job = self.call(port, '/job', {'project': 'Deneme', 'mode': 'Görev', 'people': ['Claude'], 'text': 'Metni yenile', 'share': True})['id']
            offer = self.wait_for(port, lambda e: e.get('pack') and e.get('job') == job, 'Değişiklik önerisi')
            self.assertEqual((code / 'merhaba.txt').read_bytes(), b'eski metin\n')
            self.call(port, '/decision', {'id': offer['proposal'], 'action': 'Onayla'})
            self.assertEqual((code / 'merhaba.txt').read_bytes(), b'yeni metin\n')
            self.call(port, '/decision', {'id': offer['proposal'], 'action': 'Geri al'})
            self.assertEqual((code / 'merhaba.txt').read_bytes(), b'eski metin\n')
        finally:
            stopped = self.studio('--stop')
        self.assertIn('kapatıldı', stopped.stdout)
        self.assertFalse((self.home / 'server.json').exists())
        self.assertIn('yok', self.studio('--stop').stdout)

    # ---- Sürüm güncelleme ----
    def release(self, version, notes='- Yenilik', data=b'paket', digest=None):
        import hashlib
        url = f'http://127.0.0.1:{self.port}/{version}'
        self.files[f'/{version}'] = data
        return {'tag_name': 'v' + version, 'body': notes, 'published_at': '2027-01-01T00:00:00Z', 'html_url': url, 'assets': [
            {'name': 'AI-Studio-Windows.exe', 'browser_download_url': url, 'size': len(data),
             'digest': 'sha256:' + (digest or hashlib.sha256(data).hexdigest())}]}

    @contextlib.contextmanager
    def release_server(self):
        import updates
        self.files = files = {}

        class Files(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200)
                self.end_headers()
                self.wfile.write(files[self.path])

            def log_message(self, *args):
                pass
        srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Files)
        self.port = srv.server_address[1]
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        app = self.tmp / 'AI-Studio-Windows.exe'
        app.write_bytes(b'eski')
        clean = {'versions': [], 'checked': '', 'error': '', 'job': None}
        updates.state.update(clean)
        try:
            with (mock.patch.dict(os.environ, {'AI_STUDIO_RELEASES': f'http://127.0.0.1:{self.port}/liste'}),
                  mock.patch.object(updates, 'package_name', return_value='AI-Studio-Windows.exe'),
                  mock.patch.object(updates, 'target', return_value=app),
                  mock.patch.object(updates, 'VERSION', '1.0.0'),  # Deneme sürümleri buna göre eski ya da yeni
                  mock.patch.object(updates.platform_runtime, 'IS_WIN', True),
                  mock.patch.object(updates.platform_runtime, 'IS_MAC', False),
                  mock.patch.object(updates.time, 'sleep')):
                yield updates, app
        finally:
            srv.shutdown()
            srv.server_close()
            updates.state.update(clean)

    def install(self, updates, version, **fakes):
        done = threading.Event()
        with contextlib.ExitStack() as stack:
            for name, fake in fakes.items():
                stack.enter_context(mock.patch.object(updates, name, fake))
            updates.start(version, done.set)
            end = time.monotonic() + 15
            while not done.is_set() and not updates.state['job']['error'] and time.monotonic() < end:
                threading.Event().wait(0.02)
        return done.is_set()

    def test_update_notice_required_and_rollback_rules(self):
        with self.release_server() as (updates, app):
            newer = [self.release('1.2.0'), self.release('0.9.0'), {**self.release('3.0.0'), 'prerelease': True},
                     {**self.release('1.1.0'), 'html_url': 'https://kotu.example/'}, {'tag_name': 'deneme'}]
            self.files['/liste'] = json.dumps(newer).encode()
            v = updates.check()
            self.assertEqual([x['version'] for x in v['versions']], ['1.2.0', '1.1.0', '0.9.0'])
            self.assertEqual((v['latest']['version'], v['required'], v['versions'][1]['page']), ('1.2.0', False, ''))
            self.assertTrue(v['versions'][2]['installable'])
            newer[3]['body'] = 'Zorunlu güncelleme.\n\n- Güvenlik düzeltmesi'
            self.files['/liste'] = json.dumps(newer).encode()
            v = updates.check()
            self.assertTrue(v['required'], 'Aradaki zorunlu sürüm de güncelleme ister')
            self.assertEqual([x['tooOld'] for x in v['versions']], [False, False, True])
            with self.assertRaisesRegex(ValueError, 'Zorunlu'):
                updates.start('0.9.0', lambda: None)
            self.files['/liste'] = b'bozuk'
            v = updates.check()
            self.assertTrue(v['error'] and len(v['versions']) == 3, 'Ağ hatası bilinen listeyi silmez')
        with mock.patch.dict(os.environ, {'AI_STUDIO_RELEASES': 'http://kotu.example/'}):
            self.assertEqual(updates.source_url(), updates.RELEASES)
        self.assertTrue(updates.number(updates.VERSION) and updates.notes(updates.VERSION))
        self.assertTrue(updates.REQUIRED.search(updates.notes('1.2.0', '## 1.2.0 · zorunlu\n\n- A\n')))

    def test_update_replaces_app_only_when_verified(self):
        with self.release_server() as (updates, app):
            self.files['/liste'] = json.dumps([self.release('1.1.0', data=b'yeni'), self.release('1.2.0', data=b'x', digest='0' * 64),
                                               self.release('0.9.0', data=b'onceki')]).encode()
            updates.check()
            ok = {'verify': lambda *a: None, 'launch': lambda place: None}
            self.assertFalse(self.install(updates, '1.2.0', **ok))
            self.assertIn('SHA-256', updates.state['job']['error'])
            self.assertEqual(app.read_bytes(), b'eski')
            self.assertFalse(self.install(updates, '1.1.0', launch=lambda place: None))  # Çalışmayan paket
            self.assertIn('çalışmadı', updates.state['job']['error'])
            self.assertEqual(app.read_bytes(), b'eski')

            def broken(place):
                raise OSError('açılamadı')
            self.assertFalse(self.install(updates, '1.1.0', verify=ok['verify'], launch=broken))
            self.assertEqual(app.read_bytes(), b'eski', 'Açılamayan sürümden sonra eskisi geri konur')
            self.assertTrue(self.install(updates, '1.1.0', **ok))
            self.assertEqual(app.read_bytes(), b'yeni')
            updates.sweep()
            self.assertEqual([p.name for p in self.tmp.glob('*AI-Studio*')], [app.name])
            updates.state['job'] = None
            self.assertTrue(self.install(updates, '0.9.0', **ok), 'Önceki sürüme dönüş')
            self.assertEqual(app.read_bytes(), b'onceki')

    # ---- ek paketler, sesle yazma, öneriler ----
    def test_kit_accepts_only_verified_files(self):
        import hashlib, io, zipfile
        import kit
        box = io.BytesIO()
        with zipfile.ZipFile(box, 'w') as z:
            z.writestr('Release/../../../kacak.txt', b'x')
            z.writestr('Release/arac.exe', b'arac')
        with self.release_server():
            self.files.update({'/model': b'model', '/arac': box.getvalue()})
            base = f'http://127.0.0.1:{self.port}'
            item = lambda path, data: (base + path, hashlib.sha256(data).hexdigest(), len(data))
            kit.state['ses'] = {}
            with mock.patch.object(kit, 'files', return_value={'ses/model.bin': (base + '/model', '0' * 64, 5)}):
                kit._run('ses')
            self.assertIn('doğrulanamadı', kit.state['ses']['error'])
            self.assertEqual([p for p in kit.home().rglob('*') if p.is_file()], [])
            need = {'ses/model.bin': item('/model', b'model'), 'ses/whisper.zip': item('/arac', box.getvalue())}
            with mock.patch.object(kit, 'files', return_value=need):
                kit._run('ses')
            self.assertEqual(kit.state['ses'], {'busy': False, 'percent': 100, 'error': ''})
            kit.state.clear()
        self.assertEqual((kit.home() / 'ses/whisper/arac.exe').read_bytes(), b'arac')
        self.assertEqual([p.parent.name for p in self.tmp.rglob('kacak.txt')], ['whisper'], 'Arşiv klasör dışına yazamaz')
        with self.assertRaises(ValueError):
            kit.start('baska')

    def test_speech_rejects_bad_audio_and_skips_silence(self):
        import io, wave
        import speech

        def sound(level, rate=16000, seconds=1):
            box = io.BytesIO()
            with wave.open(box, 'wb') as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(rate)
                w.writeframes(int(level).to_bytes(2, 'little') * (rate * seconds))
            return box.getvalue()
        with self.assertRaisesRegex(ValueError, 'kurulu değil'):
            speech.write(sound(5000))
        ran = mock.Mock(return_value=mock.Mock(returncode=0, stdout=' Düğmeyi\n büyüt '.encode()))
        with (mock.patch.object(speech, 'ready', return_value=True), mock.patch.object(speech, 'program', return_value=sys.executable),
              mock.patch.object(speech.subprocess, 'run', ran)):
            for bad in (b'bozuk', sound(5000, 8000), sound(5000)[:-2000]):
                with self.assertRaises(ValueError):
                    speech.write(bad)
            self.assertEqual(speech.write(sound(0)), '')
            ran.assert_not_called()
            self.assertEqual(speech.write(sound(5000)), 'Düğmeyi büyüt')
            ran.return_value.stdout = 'Altyazı M.K.'.encode()
            self.assertEqual(speech.write(sound(5000)), '')

    def test_ideas_need_proof_and_stay_off_by_default(self):
        import board, config, ideas, jobs, project
        config.add_project('Deneme')
        code = self.tmp / 'kod'
        code.mkdir()
        line = "const baslik = 'Kaydet düğmesi çok küçük';"
        (code / 'ekran.js').write_text('\n' * 210 + line + '\n', 'utf8')
        one = dict(baslik='Kaydet düğmesini büyüt', sorun='Düğmeye basmak zor', fayda='Daha az hata', boy='küçük',
                   dosya='ekran.js', satir=1, alinti=line)
        answer = 'Buyur: ' + json.dumps({'oneriler': [one, {**one, 'baslik': 'Menüyü sadeleştir', 'sorun': 'Menü karışık', 'alinti': 'kodda olmayan satır'},
                                                     {'baslik': 'eksik'}]})
        sent = {}

        def reply(j, who, prompt, *rest):
            sent.update(prompt=prompt, who=who)
            return answer, ''
        with (mock.patch.object(project, 'source', return_value=code), mock.patch.object(jobs, 'request', reply)):
            self.assertIsNone(ideas.due(), 'Kendiliğinden araştırma kullanıcı açmadan başlamaz')
            ideas.gate.acquire()
            ideas.tour('Deneme', 'Claude')
            self.assertIn('211| ' + line, sent['prompt'])
            got = board.view()['ideas']
            self.assertEqual([(x['title'], x['line'], x['state']) for x in got], [('Kaydet düğmesini büyüt', 211, 'yeni')])
            ideas.gate.acquire()
            ideas.tour('Deneme', 'Claude')
            self.assertEqual(len(board.view()['ideas']), 1, 'Aynı öneri ikinci kez gelmez')
            act = lambda choice: board.act({'action': 'fikir', 'project': 'Deneme', 'id': got[0]['id'], 'choice': choice})
            act('sonra')
            todo = act('görev')
            task = next(x for x in board.view()['todos'] if x['id'] == todo)
            self.assertIn('ekran.js:211', task['text'])
            with self.assertRaises(ValueError):
                act('istemiyorum')
        self.assertFalse(ideas.gate.locked())
        config.switch('auto_ideas', True)
        self.assertTrue(config.load()['auto_ideas'])

    # ---- dışarıdan gelen QA bulguları ----
    def test_autopilot_keeps_to_chosen_agents(self):
        import config, jobs
        P = config.add_project('Seçim ' + uuid.uuid4().hex[:6])
        for n in config.ALL_AGENTS:
            config.update_provider(n, mode='cli', cli_path=self.fake_cli(n.lower()), enabled=True)

        def crew_of(people):
            key = jobs.submit(dict(project=P, mode='Autopilot', people=people, text='Düzelt'))
            got = next(j for j in jobs.active() if j['job'] == key)['people']
            jobs.cancel(key)
            return got
        self.assertEqual(crew_of(['Claude', 'Codex']), ['Codex', 'Claude'])
        self.assertEqual(crew_of([]), config.ALL_AGENTS)
        with self.assertRaisesRegex(ValueError, 'en az 2 ajan'):
            crew_of(['Claude'])

    def test_autopilot_retry_rewrites_failed_draft(self):
        import autopilot, config, jobs, review, studio
        P = config.add_project('Uzun ' + uuid.uuid4().hex[:6])
        for n in ('Claude', 'Codex'):
            config.update_provider(n, mode='cli', cli_path=self.fake_cli(n.lower()), enabled=True)
        big = 'ğ' * review.LIMIT
        answers = {'geliştirme': big, 'düzeltme': big + 'x', 'düzeltme 2': '# Rapor\n' + 'a' * 20000}
        asked = []

        def perform(j, slot, who, make, *a, **k):
            asked.append(slot)
            body = answers.get(slot, '{}' if slot == 'plan' else 'GEÇTİ')
            jobs.event(j, who, 'Yanıt', body, slot=slot)
            return body, who

        with mock.patch.object(jobs, 'perform', perform):
            key = jobs.submit(dict(project=P, mode='Autopilot', people=['Claude', 'Codex'], text='Rapor yaz'))
            job = next(j for j in jobs.active() if j['job'] == key)
            with self.assertRaisesRegex(jobs.JobError, r'120\.0 KB, sınır 60 KB') as ctx:
                autopilot.flow(job)
            self.assertEqual(asked, ['plan', 'geliştirme', 'düzeltme'])
            jobs.event(job, 'Studio', 'Kesildi', str(ctx.exception))
            asked.clear()
            jobs.retry(key)
            autopilot.flow(next(j for j in jobs.active() if j['job'] == key))
        self.assertEqual(asked, ['düzeltme 2', 'Kod inceleme 3', 'QA 3'], 'Eski taslak yeniden okunmaz, yeni düzeltme istenir')
        made = [e for e in studio.rows() if e.get('job') == key and e.get('proposal')]
        self.assertEqual([len(e['proposed']) for e in made], [20008])
        self.assertEqual(autopilot.validate('a.md', '  '), 'Taslak boş geldi')

    def test_web_access_only_when_allowed(self):
        import config, jobs, platform_runtime
        P = config.add_project('Web ' + uuid.uuid4().hex[:6])
        config.update_provider('Claude', mode='cli', cli_path=self.fake_cli('claude'), enabled=True)

        def start_of(text, **x):
            key = jobs.submit(dict(project=P, mode='Görev', people=['Claude'], text=text, **x))
            got = next(j for j in jobs.active() if j['job'] == key)
            jobs.cancel(key)
            return got
        self.assertTrue(start_of('https://example.com/a incele').get('web'))
        self.assertTrue(start_of('T3 Code hakkında araştırma yap').get('web'))
        self.assertTrue(start_of('Düzelt', web=True).get('web'))
        for job in (start_of('Düğmeyi yeşil yap'), start_of('https://example.com', web=False)):
            self.assertFalse(job.get('web'))
            self.assertEqual(jobs.web_rule(job), '')
        self.assertIn('kaynağının adresini', jobs.web_rule(dict(web=True)))
        for agent, name in (('Claude', 'claude'), ('Codex', 'codex')):
            closed = ' '.join(self.ask(agent, name)['args'])
            opened = ' '.join(self.ask(agent, name, web=True)['args'])
            self.assertNotIn('WebFetch', closed)
            self.assertNotIn('web_search=cached', closed)
            self.assertIn({'Claude': '--allowedTools WebSearch,WebFetch', 'Codex': 'web_search=cached'}[agent], opened)
        shut, free = jobs.agy_permissions(self.tmp, False)['permissions'], jobs.agy_permissions(self.tmp, False, True)['permissions']
        self.assertIn('read_url(*)', shut['deny'])
        self.assertIn('read_url(*)', free['allow'])
        self.assertIn('command(*)', free['deny'])

    def test_real_model_name_is_recorded(self):
        import jobs, platform_runtime
        self.ask('Claude', 'claude')
        self.assertEqual(jobs.used.pop(('is-claude', 'Claude')), 'claude-gercek-1')
        sid = '01a2c817-9a4b-7af1-a25f-57c6c6c5bf5d'
        day = self.tmp / 'codex/sessions/2026/12/30'
        day.mkdir(parents=True)
        (day / f'rollout-x-{sid}.jsonl').write_text(json.dumps({'type': 'turn_context', 'payload': {'model': 'gpt-gercek'}}) + '\n', 'utf8')
        logs = self.tmp / '.gemini/antigravity-cli/log'
        logs.mkdir(parents=True)
        (logs / 'cli-1.log').write_text(f'Resolving model gemini-gercek-low\nCreated conversation {sid}\n', 'utf8')
        with mock.patch.dict(os.environ, CODEX_HOME=str(self.tmp / 'codex')), mock.patch.object(Path, 'home', return_value=self.tmp):
            self.assertEqual(platform_runtime.used_model('Codex', sid), 'gpt-gercek')
            self.assertEqual(platform_runtime.used_model('Gemini', sid), 'gemini-gercek-low')
            for bad in ('', '*', '../../x', sid[:-1] + 'e'):
                self.assertEqual(platform_runtime.used_model('Codex', bad), '')

    def test_no_tests_is_not_a_passed_test(self):
        import checks
        self.assertEqual(checks.jest('No tests found, exiting with code 0'), checks.NO_TESTS)
        self.assertEqual(checks.jest('{"testResults": []}'), checks.NO_TESTS)
        with (mock.patch.object(checks, 'modules', return_value=self.tmp), mock.patch.object(checks, 'baseline', return_value={'Testler': checks.NO_TESTS}),
              mock.patch.object(checks, 'probe', return_value={'Testler': checks.NO_TESTS})):
            self.assertEqual(checks.check('P', self.tmp), [])
            checks.probe.return_value = {'Testler': [('a', 'a bozuk')]}
            self.assertEqual(checks.check('P', self.tmp)[0]['new'], ['a bozuk'], 'Değişiklikle gelen bozuk test yeni hatadır')

    # ---- ekip ve roller ----
    def test_roles_route_work_and_decide_who_takes_over(self):
        import board, config, crew, jobs, providers, roles, rounds, studio
        P = config.add_project('Rol ' + uuid.uuid4().hex[:6])
        for n in config.ALL_AGENTS:
            config.update_provider(n, mode='cli', cli_path=self.fake_cli(n.lower()), enabled=True)
        self.assertEqual((roles.guess(P, 'React ekranı'), roles.brief(P, 'Claude')), ('', ''), 'Kaydedilmemiş rol hiçbir şeyi değiştirmez')
        self.assertEqual(roles.order(P, 'fe', ['Codex', 'Claude']), ['Codex', 'Claude'])
        with self.assertRaises(ValueError):
            jobs.submit(dict(project=P, mode='Görev', people=[], text='React ekranı', auto=True))

        areas = [dict(id=a[0], name=a[1]) for a in roles.AREAS] + [dict(id='ozel-1', name='Web sitesi')]
        levels = {**roles.suggest(), 'fe': {'Gemini': 3, 'Claude': 2, 'Codex': 1}, 'be': {'Claude': 3, 'Gemini': 1}, 'ozel-1': {'Codex': 3}, 'ux': {'Codex': 1}}
        send = lambda a=areas, lv=levels: board.act(dict(action='roller', project=P, areas=a, levels=lv))
        for bad in (dict(lv={**levels, 'fe': {'Gemini': 3, 'Claude': 3}}), dict(lv={**levels, 'fe': {'Grok': 1}}), dict(lv={**levels, 'fe': {'Codex': 9}}),
                    dict(a=areas[1:]), dict(a=areas + [dict(id='ozel-2', name='web SİTESİ'.replace('İ', 'i'))])):
            with self.assertRaises(ValueError):
                send(**bad)
        self.assertIsNone(roles.saved(P))
        send()

        for text, area in (('React ekranını düzelt', 'fe'), ('API sunucusuna uç ekle', 'be'), ('Veritabanı şeması', 'db'), ('Web sitesi hazırla', 'ozel-1'), ('Merhaba', 'lead')):
            self.assertEqual(roles.guess(P, text), area, text)
        self.assertEqual(roles.order(P, 'fe', config.ALL_AGENTS), ['Gemini', 'Codex', 'Claude'])
        self.assertEqual(roles.order(P, 'be', config.ALL_AGENTS), ['Claude', 'Gemini'], 'Kapalı ajan sıraya girmez')
        self.assertEqual(roles.first(P, 'ux'), 'Claude', 'Anası olmayan alan tech lead’e gider')
        self.assertIn('Gemini (sen) · ana: Front end', roles.brief(P, 'Gemini', 'fe'))

        def run(text, **kw):
            key = jobs.submit({'project': P, 'mode': 'Görev', 'text': text, 'people': [], 'auto': True, **kw})
            j = next(j for j in jobs.active() if j['job'] == key)
            jobs.drive(j)
            return j, [e for e in studio.rows() if e.get('job') == key]
        asked, down = [], set()

        def reply(j, who, prompt, *rest):
            asked.append((who, prompt))
            if who in down:
                raise providers.ProviderError('QUOTA', 'quota limit')
            return 'Tamam', ''
        with mock.patch.object(jobs, 'request', reply), mock.patch.object(jobs, 'check'), mock.patch.object(rounds, 'read'):
            j, got = run('React ekranını düzelt')
            self.assertEqual((j['people'], j['area']), (['Gemini'], 'fe'))
            self.assertIn('Bu işin alanı: Front end.', asked[-1][1])
            self.assertTrue(any('Alan: Front end' in e['body'] for e in got if e.get('phase') == 'Kontrol'))
            self.assertEqual(run('Codex, React ekranını düzelt')[0]['people'], ['Codex'], 'Seslenilen ajan rolü ezer')
            self.assertEqual(run('React ekranını düzelt', people=['Claude'], auto=False)[0]['people'], ['Claude'], 'Elle seçim rolü ezer')
            down.add('Claude')
            asked.clear()
            out = run('API sunucusuna uç ekle')[1]
            self.assertEqual([e['who'] for e in out if e.get('phase') == 'Yanıt'], ['Gemini'], 'Kota bitince yedek devralır, kapalı Codex değil')
            self.assertEqual([a for a, _ in asked], ['Claude', 'Gemini'])
            down.clear()
            crew.rest.clear()
            asked.clear()
            plan = json.dumps({'dev': 'Codex', 'review': 'Claude', 'qa': 'Claude', 'plan': 'kısa', 'alan': 'be'})
            with mock.patch.object(jobs, 'request', lambda j, who, prompt, *r: (asked.append((who, prompt)), (plan if '"dev"' in prompt else 'GEÇTİ' if 'GEÇTİ' in prompt else '# taslak', ''))[1]):
                _, got = run('Uç noktayı yaz', mode='Autopilot', auto=False)
            self.assertEqual(next(e for e in got if e.get('roles'))['roles'], ['Claude', 'Codex', 'Gemini'], 'Dağıtımı model değil rol ayarı belirler')
            self.assertEqual(got[-1]['phase'], 'Bitti', got[-1]['body'])
        plan = dict(ad='x', gorevler=[dict(ad='Ekran yap', **{'is': 'React'}, kim='Codex', alan='fe'), dict(ad='Uç ekle', **{'is': 'API sunucu'}, kim='Codex')])
        board.offer(dict(job='p1', project=P, thread='p1'), 'Claude', json.dumps(plan))
        tasks = next(x for x in board.view()['plans'] if x['project'] == P)['tasks']
        self.assertEqual([(t['agent'], t['area']) for t in tasks], [('Gemini', 'fe'), ('Claude', 'be')])

    # ---- kontroller, uyarlama, dosya seçme, panel dışı değişiklik, ekran ----
    LINES = ''.join(f'satir {i}\n' for i in range(1, 21))

    def code_project(self, **files):
        import config
        self.P = 'Kod ' + uuid.uuid4().hex[:6]  # Günlük testler arasında ortak
        config.add_project(self.P)
        code = self.tmp / 'kod'
        for name, text in {'a.txt': self.LINES, 'b.txt': 'eski\n', **files}.items():
            (code / name).parent.mkdir(parents=True, exist_ok=True)
            (code / name).write_bytes(text.encode())
        config.set_project_code_path(self.P, str(code))
        return code

    def offer(self, job, edits, said='', writing=True):
        """Ajanın kopyada yaptığı değişikliği onaya sunar."""
        import project, studio
        j = dict(job=job, project=self.P, thread=job)
        studio.record('Kullanıcı', 'Sohbet', 'iş', 'Bir şey değiştir', phase='Sırada', mode='Görev', people=['Claude'], **j)
        base = project.prepare(self.P, job, 'claude')
        for name, text in edits.items():
            (base / 'kod' / name).write_bytes(text.encode())
        if said:
            import ledger
            ledger.absorb(j, 'Claude', said, writing=writing, slot='is:Claude')
        key = project.propose(j, 'Claude', base, 'Claude', note='Değişti')
        studio.record('Studio', 'Sohbet', 'iş', 'Bitti', phase='Bitti', **j)
        return key

    def pack_of(self, key):
        import studio
        return next(e for e in studio.rows() if e.get('proposal') == key)

    def test_waiting_change_is_adapted_to_new_code(self):
        import drift, project, review, studio
        code = self.code_project()
        with mock.patch.object(drift, 'follow_later'):
            first = self.offer(uuid.uuid4().hex[:10], {'a.txt': self.LINES.replace('satir 2\n', 'birinci\n')})
            second = self.offer(uuid.uuid4().hex[:10], {'a.txt': self.LINES.replace('satir 19\n', 'ikinci\n')})
            third = self.offer(uuid.uuid4().hex[:10], {'a.txt': self.LINES.replace('satir 2\n', 'cakisan\n')})
            review.decide({'id': first, 'action': 'Onayla'})
            self.assertFalse(project.fresh(self.pack_of(second)))
            drift.follow(self.P)
            new = next(e['next'] for e in studio.rows() if e.get('ref') == second)
            self.assertTrue(self.pack_of(new)['adapted'])
            self.assertFalse(any(e.get('ref') == third for e in studio.rows()), 'Aynı satıra dokunan değişiklik uyarlanmaz')
            review.decide({'id': new, 'action': 'Onayla'})
        text = (code / 'a.txt').read_text('utf8')
        self.assertTrue('birinci' in text and 'ikinci' in text and 'satir 10' in text)

    def test_chosen_files_are_checked_then_applied_alone(self):
        import checks, drift, review, studio
        code = self.code_project()
        with mock.patch.object(drift, 'follow_later'):
            key = self.offer(uuid.uuid4().hex[:10], {'a.txt': 'yeni a\n', 'b.txt': 'yeni b\n'})
            for bad in ([], ['yok.txt']):
                with self.assertRaises(ValueError):
                    review.decide({'id': key, 'action': 'Onayla', 'files': bad})
            drift.splitting.add(key)
            with self.assertRaisesRegex(ValueError, 'denetleniyor'):
                review.decide({'id': key, 'action': 'Reddet'})
            fail = [dict(name='Testler', state='hata', new=['a bozuldu'], old=0)]
            with mock.patch.object(checks, 'check', return_value=fail):
                drift.split(self.pack_of(key), {'b.txt'}, lambda new: self.fail('Hatalı seçim uygulanmaz'))
            self.assertEqual((code / 'b.txt').read_text('utf8'), 'eski\n')
            self.assertIn('a bozuldu', self.pack_of(next(e['next'] for e in studio.rows() if e.get('ref') == key))['warn'])
            key = self.offer(uuid.uuid4().hex[:10], {'a.txt': 'yeni a\n', 'b.txt': 'yeni b\n'})
            drift.split(self.pack_of(key), {'b.txt'}, lambda new: review.decide({'id': new, 'action': 'Onayla'}))
        self.assertEqual((code / 'b.txt').read_text('utf8'), 'yeni b\n')
        self.assertEqual((code / 'a.txt').read_text('utf8'), self.LINES)
        rest = studio.rows()[-3:]
        self.assertTrue(any(e.get('part') and [f['path'] for f in e.get('files', [])] == ['a.txt'] for e in studio.rows() if e.get('pack')), rest)

    def test_outside_changes_are_noticed_but_approved_ones_are_not(self):
        import drift, project, review, studio
        code = self.code_project()
        with mock.patch.object(drift, 'follow_later'), mock.patch.object(drift, 'QUIET', 0):
            self.assertEqual(drift.glance(self.P), [])
            review.decide({'id': self.offer(uuid.uuid4().hex[:10], {'b.txt': 'onayli\n'}), 'action': 'Onayla'})
            self.assertEqual([drift.glance(self.P), drift.glance(self.P)], [[], []], 'Onaylanan değişiklik panel dışı sayılmaz')
            (code / 'a.txt').write_text('elle\n', 'utf8')
            (code / '.env').write_text('SIR=1\n', 'utf8')
            self.assertEqual([drift.glance(self.P), drift.glance(self.P)], [[], ['a.txt']])
        e = next(e for e in studio.rows() if e.get('entry') == 'olay')
        self.assertIn('+elle', project.view(e)[0]['diff'])

    def test_checks_count_only_new_errors(self):
        import checks, project
        script = "const fs=require('fs');fs.readFileSync('a.txt','utf8').split('\\n').forEach((x,i)=>{if(x.startsWith('hata'))console.log(`a.txt(${i+1},1): error TS1: ${x}`)})"
        self.code_project(**{'a.txt': 'hata eski\n', 'tsconfig.json': '{}', 'package.json': '{}', 'node_modules/typescript/bin/tsc': script})
        if not checks.node():
            self.skipTest('node yok')
        base = project.prepare(self.P, '1' * 10, 'claude')
        self.assertFalse((base / 'kod/node_modules').exists())
        with mock.patch.object(checks, 'shield', return_value=[]):
            self.assertEqual([(c['name'], c['state']) for c in checks.check(self.P, base)], [('Tür denetimi', 'önceden')])
            (base / 'kod/a.txt').write_text('x\nhata eski\nhata yeni\n', 'utf8')
            got = checks.check(self.P, base)
        self.assertEqual((got[0]['state'], got[0]['new'], got[0]['old']), ('hata', ['a.txt:3 hata yeni'], 1))
        self.assertIn('hata yeni', checks.broken(got))
        out = json.dumps({'testResults': [{'name': '/x/a.test.js', 'status': 'failed', 'assertionResults': [{'status': 'failed', 'fullName': 'toplar', 'failureMessages': ['Expected 2']}]}]})
        self.assertEqual(checks.jest(out)[0][1], 'a.test.js · toplar: Expected 2')

    def test_a_check_that_never_ends_is_not_a_pass(self):
        import checks, project
        # Hatayı yazıp kapanmayan araç: jest'in "testler geçti ama süreç bitmedi" hali
        self.code_project(**{'a.txt': 'ilk\n', 'tsconfig.json': '{}', 'package.json': '{}',
                             'node_modules/typescript/bin/tsc': "if(require('fs').readFileSync('a.txt','utf8').startsWith('takil'))setInterval(()=>{},1000)"})
        if not checks.node():
            self.skipTest('node yok')
        base = project.prepare(self.P, '2' * 10, 'claude')
        with mock.patch.object(checks, 'shield', return_value=[]):
            self.assertEqual(checks.check(self.P, base)[0]['state'], 'geçti')
            (base / 'kod/a.txt').write_text('takil\n', 'utf8')
            with mock.patch.dict(checks.WAIT, {'Tür denetimi': 2}):
                got = checks.check(self.P, base)
            self.assertEqual((got[0]['state'], checks.broken(got)), ('bitmedi', ''))
            self.assertIn('süresi doldu', checks.report_of(got))
            # Takılan ölçüm taban olarak saklanmaz; sonraki hata da "önceden vardı" sayılmaz
            checks.known.clear()
            shutil.rmtree(project.place(self.P) / 'olcum', ignore_errors=True)
            with mock.patch.object(checks, 'probe', side_effect=[{'Tür denetimi': checks.STUCK}, {'Tür denetimi': []}]) as probe:
                self.assertEqual([checks.baseline(self.P, base) for _ in range(3)], [{'Tür denetimi': checks.STUCK}, {'Tür denetimi': []}, {'Tür denetimi': []}])
                self.assertEqual(probe.call_count, 2)
            with mock.patch.object(checks, 'baseline', return_value={'Tür denetimi': checks.STUCK}), \
                 mock.patch.object(checks, 'probe', return_value={'Tür denetimi': [('a', 'a bozuk')]}):
                self.assertEqual(checks.check(self.P, base)[0]['state'], 'çalışmadı')

    def test_menu_can_be_hidden_in_the_real_app(self):
        js, page = ((ROOT / 'web' / n).read_text('utf8') for n in ('app.js', 'panel.html'))
        self.assertIn("classList.toggle('norail',!keep.get('side',true))", js)
        self.assertIn('id="hideRail"', page)
        self.assertIn('id="showRail"', page)
        self.assertIn("if(on)$('projectButton').focus()", js, 'Telefonda gizli düğmeye odaklanılmaz')
        self.assertIn('(TEST?BAR:[])', js, 'Üst menü çubuğu yalnızca test ortamında kalır')

    def test_screen_paths_and_safe_taps(self):
        import project, shots
        self.assertEqual(shots.route('Yaptım.\nEKRAN: Ayarlar > Profil.\nEKRAN: açılış\nSon'), ('Yaptım.\nSon', [['Ayarlar', 'Profil'], []]))
        self.assertEqual(shots.route('düz'), ('düz', []))
        code = self.code_project(**{'android/app/build.gradle': 'defaultConfig { applicationId "com.deneme" }'})
        self.assertEqual(shots.package(code), 'com.deneme')
        self.assertIn('EKRAN:', project.rules({'code': 'kod', 'project': self.P}, project.prepare(self.P, '1' * 10), True))
        for word in ('Sil', 'Gönder', 'Delete account', 'Ekle'):
            with mock.patch.object(shots, 'nodes', side_effect=AssertionError('Veri değiştiren düğme aranmaz')):
                self.assertFalse(shots.tap('emulator-1', word))
        with mock.patch.object(shots, 'adb', return_value='List\nR58 device\nemulator-5554 offline\n'), mock.patch.object(shots, 'tool', return_value=code / 'a.txt'):
            self.assertEqual(shots.device(), '', 'Gerçek telefona dokunulmaz')

    def test_commands_only_where_the_user_allowed_them(self):
        import checks, config, jobs, project, studio, terminal
        self.code_project()
        for n in ('Claude', 'Codex', 'Gemini'):
            config.update_provider(n, mode='cli', cli_path=self.fake_cli('agy' if n == 'Gemini' else n.lower()), enabled=True)
        job = dict(job='komutisi01', project=self.P, code='kod')
        guard = [sys.executable, '-c', 'import subprocess,sys;sys.exit(subprocess.call(sys.argv[1:]))']
        with mock.patch.object(terminal, 'sealed', return_value=False), self.assertRaises(ValueError):
            terminal.allow(self.P, 'komut')
        with mock.patch.object(checks, 'shield', return_value=guard), mock.patch.object(terminal, 'sealed', return_value=True):
            self.assertFalse(terminal.able(job, 'Claude'), 'Varsayılan yetkide komut yok')
            with self.assertRaises(ValueError):
                terminal.allow(self.P, 'hepsi')
            terminal.allow(self.P, 'komut')
            self.assertEqual([terminal.able(job, n) for n in ('Claude', 'Codex', 'Gemini')], [True, True, False])
            self.assertFalse(terminal.able({**job, 'web': True}, 'Claude'), 'Canlı sayfa açan ajana komut verilmez')
            self.assertFalse(terminal.able({**job, 'code': ''}, 'Claude'))
            base = project.prepare(self.P, 'komutisi01')
            spot, ran = dict(doing=''), []
            with terminal.opened('komutisi01', base / 'kod', spot, ran) as conf:
                head = conf['mcpServers']['panel']['headers']['Authorization']
                mine = terminal.owner(head)
                self.assertIsNone(terminal.owner('Bearer yanlis'))
                self.assertIsNone(terminal.reply(mine, dict(method='notifications/initialized')))
                self.assertEqual(terminal.reply(mine, dict(id=1, method='tools/list'))['result']['tools'][0]['name'], 'komut')
                good = terminal.reply(mine, dict(id=2, method='tools/call', params=dict(name='komut', arguments=dict(command='echo "ğüş iki"'))))
                bad = terminal.reply(mine, dict(id=3, method='tools/call', params=dict(name='komut', arguments=dict(command='exit 3'))))
            self.assertIsNone(terminal.owner(head), 'İş bitince adres kapanır')
            self.assertIn('ğüş iki', good['result']['content'][0]['text'])
            self.assertEqual((good['result']['isError'], bad['result']['isError'], [x['code'] for x in ran]), (False, True, [0, 3]))
            args = ' '.join(self.ask('Claude', 'claude', project=self.P, code='kod', room=str(base / 'kod'))['args'])
            self.assertIn('--mcp-config', args)
            self.assertNotIn('Bearer', args)
            self.assertEqual([x.name for x in base.glob('deneme-*')], [], 'Deneme kopyası silinir')
            self.assertIn('Komut çalıştırabilirsin', project.rules(job, base, True, True, True))
        with mock.patch.object(checks, 'shield', return_value=guard), mock.patch.object(terminal, 'sealed', return_value=False):
            self.assertFalse(terminal.able(job, 'Codex'), 'Ağ kapalı değilse komut yok')
        with mock.patch.object(checks, 'shield', return_value=[]), mock.patch.object(terminal, 'sealed', return_value=True):
            self.assertFalse(terminal.able(job, 'Claude'), 'Korumalı alan yoksa komut yok')
        terminal.allow(self.P, 'oku')
        with self.assertRaises(ValueError):
            jobs.submit(dict(project=self.P, mode='Autopilot', people=['Codex'], text='Düzelt'))
        self.assertEqual(jobs.plain_command('"C:\\Win\\powershell.exe" -NoProfile -Command "npm test"'), 'npm test')
        self.assertEqual(jobs.plain_command("/bin/bash -lc 'npx tsc --noEmit'"), 'npx tsc --noEmit')

    def test_same_talk_continues_the_session_and_can_be_steered(self):
        import config, jobs, rounds
        self.code_project(**{'a.js': 'let a = 1\n'})
        config.update_provider('Claude', mode='cli', cli_path=self.fake_cli('claude'), enabled=True)
        calls, broken, running = [], [], threading.Event()

        def request(j, n, prompt, level, spot):
            calls.append((j, prompt))
            if j.get('resume') in broken:
                raise jobs.AgentError(n, 'oturum yok')
            if 'UZUN' in prompt and 'KISALT' not in prompt:
                (Path(j['room']) / 'a.js').write_text('let a = 2\n', 'utf8')
                spot.update(session='oturum-uzun', text='Yarım')
                running.set()
                while not rounds.is_stopped(j['job']):
                    time.sleep(0.02)
                raise jobs.Cancelled()
            return 'Tamam.', j.get('resume') or 'oturum-' + str(len(calls))

        def job(text, **x):
            key = jobs.submit(dict(project=self.P, mode='Görev', people=['Claude'], text=text, code=True, **x))
            return next(j for j in jobs.active() if j['job'] == key)
        with mock.patch.object(jobs, 'request', request), mock.patch.object(jobs, 'ensure'):
            one = job('Birinci iş')
            jobs.drive(one)
            jobs.drive(job('İkinci iş', thread=one['job']))
            self.assertEqual([c[0].get('resume') for c in calls], [None, 'oturum-1'])
            self.assertEqual(calls[0][0]['room'], calls[1][0]['room'], 'Oturum aynı klasörde sürer')
            self.assertIn('İkinci iş', calls[1][1])
            self.assertNotIn('Birinci iş', calls[1][1], 'Ajanın bildiği yeniden gönderilmez')
            self.assertLess(len(calls[1][1]), len(calls[0][1]))
            jobs.drive(job('Başka konuşma'))
            self.assertIsNone(calls[2][0].get('resume'))
            broken.append('oturum-1')
            jobs.drive(job('Dördüncü iş', thread=one['job']))
            self.assertEqual([c[0].get('resume') for c in calls[3:]], ['oturum-1', None], 'Sürdürülemeyen oturum baştan başlar')
            self.assertIn('Birinci iş', calls[-1][1])

            long = job('UZUN iş')
            worker = jobs.threads[long['job']] = threading.Thread(target=jobs.drive, args=(long,), daemon=True)
            worker.talk = long['thread']
            worker.start()
            self.assertTrue(running.wait(10))
            key = jobs.steer(dict(job=long['job'], text='KISALT'))
            self.assertFalse(worker.is_alive())
            slow = threading.Event()
            old = jobs.threads['yavas'] = threading.Thread(target=slow.wait, args=(10,), daemon=True)
            old.talk = long['job']
            old.start()
            self.assertNotIn(key, [j['job'] for j in jobs.ready()], 'Eski iş kapanmadan aynı klasörde yenisi başlamaz')
            slow.set()
            old.join()
            jobs.threads.pop('yavas')
            self.assertIn(key, [j['job'] for j in jobs.ready()])
            new = next(j for j in jobs.active() if j['job'] == key)
            self.assertEqual((new['thread'], new['steer']), (long['job'], long['job']))
            jobs.drive(new)
            self.assertEqual(calls[-1][0].get('resume'), 'oturum-uzun')
            self.assertIn('UZUN iş', calls[-1][1])
            self.assertEqual((Path(calls[-1][0]['room']) / 'a.js').read_text('utf8'), 'let a = 2\n', 'Yarım kalan düzenleme durur')
            with self.assertRaises(ValueError):
                jobs.steer(dict(job=long['job'], text='Geç kaldı'))

    def test_answer_without_edits_keeps_what_the_change_says(self):
        import config, jobs, studio
        self.code_project(**{'a.js': 'let a = 1\n'})
        config.update_provider('Claude', mode='cli', cli_path=self.fake_cli('claude'), enabled=True)
        said = iter(['Sayıyı ikiye çıkardım.', 'Zaten öyle, hiçbir dosyayı değiştirmedim.', 'Üçe çıkardım.'])

        def request(j, n, prompt, level, spot):
            text = next(said)
            if 'çıkardım' in text:
                (Path(j['room']) / 'a.js').write_text('let a = ' + ('3' if 'Üçe' in text else '2') + '\n', 'utf8')
            return text, 'oturum'

        with mock.patch.object(jobs, 'request', request), mock.patch.object(jobs, 'ensure'):
            first = ''
            for text in ('Bir', 'İki', 'Üç'):
                key = jobs.submit(dict(project=self.P, mode='Görev', people=['Claude'], text=text, code=True, **({'thread': first} if first else {})))
                first = first or key
                jobs.drive(next(j for j in jobs.active() if j['job'] == key))
        notes = [e['body'] for e in studio.rows() if e.get('pack') and e['project'] == self.P]
        self.assertEqual(notes, ['Sayıyı ikiye çıkardım.', 'Sayıyı ikiye çıkardım.', 'Üçe çıkardım.'])

    def test_pending_change_can_go_back_to_an_earlier_version(self):
        import config, drift, jobs, project, review, studio
        code = self.code_project(**{'a.js': 'let a = 1\n'})
        config.update_provider('Claude', mode='cli', cli_path=self.fake_cli('claude'), enabled=True)
        prompts = []

        def request(j, n, prompt, level, spot):
            prompts.append(prompt)
            f = Path(j['room']) / 'a.js'
            f.write_text(f.read_text('utf8') + f'let b{len(prompts)} = 0\n', 'utf8')
            return 'Tamam.', 'oturum'

        def turn(text, **x):
            key = jobs.submit(dict(project=self.P, mode='Görev', people=['Claude'], text=text, code=True, **x))
            j = next(j for j in jobs.active() if j['job'] == key)
            with self.assertRaises(ValueError):
                drift.step_back(packs()[0] if packs() else 'yok')  # İş sürerken sürüm değişmez
            jobs.drive(j)
            return key
        packs = lambda: [e['proposal'] for e in studio.rows() if e.get('pack') and e['project'] == self.P]
        proposed = lambda key: (project.packs() / key / 'sonra/a.js').read_text('utf8')
        with mock.patch.object(jobs, 'request', request), mock.patch.object(jobs, 'ensure'):
            first = turn('Bir')
            turn('İki', thread=first)
            one, two = packs()
            self.assertEqual(proposed(two), 'let a = 1\nlet b1 = 0\nlet b2 = 0\n')
            with self.assertRaises(ValueError):
                drift.step_back(two)
            back = drift.step_back(one)
            self.assertEqual(proposed(back), 'let a = 1\nlet b1 = 0\n')
            self.assertEqual((code / 'a.js').read_text('utf8'), 'let a = 1\n', 'Gerçek kod değişmez')
            self.assertTrue(drift.decided(two))
            self.assertFalse(drift.decided(back))
            turn('Üç', thread=first)
            self.assertIn('önceki bir sürümüne döndü', prompts[-1])
            self.assertEqual(proposed(packs()[-1]), 'let a = 1\nlet b1 = 0\nlet b3 = 0\n')
            review.decide(dict(id=packs()[-1], action='Onayla'))
            with self.assertRaises(ValueError):
                drift.step_back(two)

    def test_agent_works_on_separate_talks_at_once(self):
        import config, crew, jobs, studio
        self.code_project(**{'a.js': 'let a = 1\n'})
        for n in ('Claude', 'Gemini'):
            config.update_provider(n, mode='cli', cli_path=self.fake_cli('agy' if n == 'Gemini' else 'claude'), enabled=True)
        crew.seats.clear()
        try:
            self.assertEqual(config.load()['parallel'], 2)
            crew.seats[('bir', 'yanıt:Claude')] = 'Claude'
            crew.seats[('bir', 'yanıt:Gemini')] = 'Gemini'
            self.assertTrue(crew.room_for('Claude', 'iki'))
            self.assertFalse(crew.room_for('Claude', 'bir'), 'Aynı işte ajan tek adım çalışır')
            self.assertFalse(crew.room_for('Gemini', 'iki'))
            config.set_parallel(1)
            self.assertFalse(crew.room_for('Claude', 'iki'))
            for bad in (0, 4, True, '2'):
                with self.assertRaises(ValueError):
                    config.set_parallel(bad)
        finally:
            crew.seats.clear()
        config.set_parallel(2)
        inside, rooms = threading.Barrier(2, timeout=15), []

        def request(j, n, prompt, level, spot):
            rooms.append(j['room'])
            inside.wait()  # İki iş aynı anda burada olmazsa test düşer
            f = Path(j['room']) / 'a.js'
            f.write_text(f.read_text('utf8') + 'let z = 0\n', 'utf8')
            return 'Tamam.', 'oturum'
        with mock.patch.object(jobs, 'request', request), mock.patch.object(jobs, 'ensure'):
            keys = [jobs.submit(dict(project=self.P, mode='Görev', people=['Claude'], text=t, code=True)) for t in ('Bir', 'İki')]
            works = [threading.Thread(target=jobs.drive, args=(j,), daemon=True) for j in jobs.active() if j['job'] in keys]
            for t in works:
                t.start()
            for t in works:
                t.join(30)
        self.assertEqual(len(set(rooms)), 2, 'Her iş kendi çalışma kopyasında')
        self.assertEqual({e['job'] for e in studio.rows() if e.get('pack') and e['project'] == self.P}, set(keys))
        self.assertEqual(crew.seats, {})

    def test_live_steps_and_token_counts_come_from_the_stream(self):
        import jobs
        spot = dict(since=time.time(), text='')
        s = jobs.Stream(spot)
        say = lambda **d: s.line(json.dumps(d))
        tool = lambda name, **i: say(type='assistant', message=dict(content=[dict(type='tool_use', name=name, input=i)]))
        tool('Read', file_path='C:\\x\\a.js')
        tool('Read', file_path='C:\\x\\a.js')
        tool('Edit', file_path='/x/b.js')
        say(type='item.started', item=dict(type='command_execution', command='bash -lc "npm test"'))
        self.assertIsNone(spot['steps'][-1]['code'], 'Süren komutun sonucu henüz yok')
        say(type='item.completed', item=dict(type='command_execution', command='bash -lc "npm test"', exit_code=1))
        say(type='item.started', item=dict(type='command_execution', command='bash -lc "cat a.js"'))
        say(type='item.completed', item=dict(type='command_execution', command='bash -lc "cat a.js"', exit_code=0))
        self.assertEqual([(x['kind'], x['text']) for x in spot['steps']], [('oku', 'a.js'), ('yaz', 'b.js'), ('komut', 'npm test')])
        self.assertEqual((spot['steps'][-1]['code'], spot['count']), (1, 3))
        say(type='result', result='ok', usage=dict(input_tokens=10, cache_read_input_tokens=900, cache_creation_input_tokens=90, output_tokens=7))
        self.assertEqual(s.tokens, dict(read=1000, cached=900, wrote=7))
        say(type='turn.completed', usage=dict(input_tokens=1000, cached_input_tokens=800, output_tokens=5))
        self.assertEqual(s.tokens, dict(read=1000, cached=800, wrote=5))
        say(type='result', result='ok', usage=dict(input_tokens='x', output_tokens=-4))
        self.assertEqual(s.tokens, dict(read=1000, cached=800, wrote=5), 'Bozuk sayı eskisini ezmez')
        turns = iter([dict(read=100, cached=50, wrote=10), dict(read=260, cached=150, wrote=15), dict(read=30, cached=0, wrote=1)])

        def dispatch(j, n, prompt, level, copies, stream):
            stream.tokens, stream.session = next(turns), 'codex-oturumu'
            return 'ok', stream.session
        key = 'sayac-' + uuid.uuid4().hex[:6]
        with mock.patch.object(jobs, 'dispatch', dispatch):
            for resume, want in ((None, (100, 10)), ('codex-oturumu', (160, 5)), ('codex-oturumu', (30, 1))):
                jobs.request(dict(job=key, resume=resume), 'Codex', '', 'low', {})
                got = jobs.spent.pop((key, 'Codex'))
                self.assertEqual((got['read'], got['wrote']), want, 'Codex toplamı bildirir, yalnızca yeni harcanan yazılır')
        jobs.totals.clear()
        for i in range(50):
            tool('Read', file_path=f'/x/{i}.js')
        self.assertEqual((len(spot['steps']), spot['count']), (30, 53))

    def test_message_waits_until_the_running_job_ends(self):
        import config, jobs, later
        self.code_project(**{'a.js': 'let a = 1\n'})
        config.update_provider('Claude', mode='cli', cli_path=self.fake_cli('claude'), enabled=True)
        base = dict(project=self.P, mode='Görev', people=['Claude'], code=False)
        mine = lambda: [x for x in later.view() if x['project'] == self.P]
        active = lambda: [j for j in jobs.active() if j['project'] == self.P]
        with mock.patch.object(jobs, 'request', lambda j, n, prompt, level, spot: ('Tamam.', 'o')), mock.patch.object(jobs, 'ensure'):
            one = jobs.submit(dict(base, text='Birinci'))
            add = lambda text, **x: later.act(dict(base, do='add', thread=one, text=text, **x))
            add('İkinci')
            third = add('Üçüncü')
            later.tick()
            self.assertEqual(([x['text'] for x in mine()], len(active())), (['İkinci', 'Üçüncü'], 1), 'İş sürerken gönderilmez')
            later.loaded.update(path=None)
            self.assertEqual(len(mine()), 2, 'Sıra dosyadan geri gelir')
            jobs.drive(active()[0])
            later.tick()
            later.tick()
            self.assertEqual(([x['text'] for x in mine()], active()[0]['body'], active()[0]['thread']), (['Üçüncü'], 'İkinci', one), 'Biten işin ardından yalnızca ilki gider')
            jobs.cancel(active()[0]['job'])
            later.tick()
            self.assertEqual((active(), mine()[0]['why']), ([], 'Önceki iş tamamlanmadı'), 'Durdurulan işin ardından kendiliğinden gitmez')
            later.act(dict(do='now', id=third))
            self.assertEqual((active()[0]['body'], mine()), ('Üçüncü', []))
            with self.assertRaises(ValueError):
                later.act(dict(do='now', id=third))
            add('Silinecek')
            later.act(dict(do='drop', id=mine()[0]['id']))
            self.assertEqual(mine(), [])
            later.act(dict(base, do='add', thread=one, text='Bozuk') | dict(people=['Yok']))
            jobs.drive(active()[0])
            later.tick()
            self.assertEqual((active(), bool(mine()[0]['why'])), ([], True), 'Gönderilemeyen mesaj silinmez, nedeni yazar')
            later.act(dict(do='drop', id=mine()[0]['id']))
            again = add('Bir kez')
            sent = later.act(dict(do='now', id=again))
            self.assertEqual(active()[0]['later'], again)
            later.save([dict(id=again, project=self.P, thread=one, text='Bir kez', spec=dict(base))])
            jobs.drive(active()[0])
            later.tick()
            self.assertEqual((active(), mine()), ([], []), 'Sıra kaydı silinemeden kapanan panel mesajı iki kez göndermez')
            self.assertEqual(len([e for e in jobs.rows() if e.get('later') == again]), 1, sent)
            for bad in (dict(thread='yok'), dict(text=' '), dict(mode='Yok')):
                with self.assertRaises(ValueError):
                    later.act(dict(base, do='add', thread=one, text='x') | bad)
            for i in range(later.FULL):
                add(str(i))
            with self.assertRaises(ValueError):
                add('fazla')
            for x in mine():
                later.act(dict(do='drop', id=x['id']))

    def test_project_card_opens_and_runs_only_what_the_user_saved(self):
        import card, config, shell
        code = self.code_project(**{'server/package.json': '{"scripts":{"test":"x"}}', 'package.json': '{"scripts":{"test":"y","build":"z"}}'})
        self.assertEqual([(s['dir'], s['cmd']) for s in card.view(self.P)['ideas']], [('', 'npm run test'), ('', 'npm run build'), ('server', 'npm run test')])
        self.assertEqual(card.commands(self.P), [], 'Öneri kendiliğinden kaydedilmez')
        do = lambda **x: card.act(dict(dict(mark=card.mark(self.P)), **x, project=self.P))
        py = f'& "{sys.executable}"' if os.name == 'nt' else f'"{sys.executable}"'
        where = dict(name='Nerede', dir='server', cmd=py + ' -c "import os; print(os.getcwd())"')
        for bad in ([dict(name='a', cmd='x', dir='../..')], [dict(name='a', cmd='a\nb')], [dict(name='a', cmd='x'), dict(name='a', cmd='y')],
                    [dict(name=str(i), cmd='x') for i in range(card.MOST + 1)]):
            with self.assertRaises(ValueError):
                do(do='save', steps=bad)
        self.assertEqual(do(do='save', steps=[where, dict(name='', cmd='')]), [where])
        self.assertEqual(card.commands(self.P), [where])
        for bad in (None, 'x', ['x'], {}):
            with self.assertRaises(ValueError):
                do(do='save', steps=bad)
        self.assertEqual(card.commands(self.P), [where], 'Bozuk istek kayıtları silmez')
        with self.assertRaises(ValueError, msg='Kaydedilmemiş komut çalışmaz'):
            do(do='run', step=dict(where, cmd='baska'))
        do(do='run', step=where)
        r, end = shell.room(self.P), time.monotonic() + 30
        while r['p'] and time.monotonic() < end:
            time.sleep(0.03)
        self.assertIn(str((code / 'server').resolve()).lower(), r['text'].replace('\n', '').lower())
        # Kart açıkken klasör veya liste değişirse eski kart çalışmaz
        seen, other = card.mark(self.P), self.tmp / 'baska'
        (other / 'server').mkdir(parents=True)
        config.set_project_code_path(self.P, str(other))
        self.assertEqual(card.commands(self.P), [], 'Komutlar başka klasörde geçmez')
        for x in (dict(do='run', step=where), dict(do='open', **{'with': 'folder'}), dict(do='save', steps=[])):
            with self.assertRaises(ValueError):
                do(mark=seen, **x)
        config.set_project_code_path(self.P, str(code))
        self.assertEqual(card.commands(self.P), [where], 'Aynı klasör bağlanınca geri gelir')
        do(do='save', steps=[where, dict(name='İki', dir='', cmd='x')])
        with self.assertRaises(ValueError, msg='Eski pencere yeni listeyi ezemez'):
            do(mark=seen, do='save', steps=[])
        shell.room(self.P)['cwd'] = str(code)
        before = shell.room(self.P)['text']
        (code / 'server/package.json').unlink()
        (code / 'server').rmdir()
        with self.assertRaises(ValueError, msg='Alt klasör yoksa komut başka yerde çalışmaz'):
            do(do='run', step=where)
        with self.assertRaises(ValueError):
            shell.start(self.P, 'echo x', code / 'server')
        self.assertEqual(shell.room(self.P)['text'], before)
        # macOS ve Linux yolları
        for mac, want in ((True, ['open', str(code)]), (False, ['xdg-open', str(code)])):
            with mock.patch.multiple(card.platform_runtime, IS_WIN=False, IS_MAC=mac), mock.patch.object(card, 'launch') as run:
                card.reveal(self.P, 'folder')
                self.assertEqual(run.call_args[0][0], want)
                if mac:
                    with mock.patch.object(card, 'editor', return_value=Path('/Applications/Cursor.app')):
                        card.reveal(self.P, 'cursor')
                    self.assertEqual(run.call_args[0][0][:2] + run.call_args[0][0][3:], ['open', '-a', str(code)])
        # Klasör adındaki işaretler komut sayılmaz, panelin ortamı editöre geçmez
        app = self.tmp / 'Cursor.exe'
        app.write_bytes(b'')
        with mock.patch.object(card, 'editor', lambda n: app if n == 'cursor' else None), mock.patch.object(card.subprocess, 'Popen') as opened, \
             mock.patch.dict(os.environ, {'ELECTRON_RUN_AS_NODE': '1'}):
            self.assertEqual([e['id'] for e in card.view(self.P)['editors']], ['cursor'])
            do(do='open', **{'with': 'cursor'})
            self.assertEqual(opened.call_args[0][0][-1], str(code))
            self.assertNotIn('ELECTRON_RUN_AS_NODE', opened.call_args[1]['env'])
            self.assertNotIn('shell', opened.call_args[1])
            for bad in ('code', 'cmd.exe', ''):
                with self.assertRaises(ValueError):
                    do(do='open', **{'with': bad})
        self.assertEqual(config.load()['editor'], 'cursor')
        do(do='save', steps=[])
        self.assertNotIn(self.P, config.load()['project_commands'])

    def test_computer_stays_awake_only_while_work_really_runs(self):
        import autopilot, awake, config, crew, jobs
        asked, clock = [], [1000.0]
        alive = mock.Mock(is_alive=lambda: True)
        with mock.patch.object(awake, 'request', lambda on: asked.append(on) or True), mock.patch.object(awake.time, 'monotonic', lambda: clock[0]), \
             mock.patch.dict(awake.now, dict(on=False, last=0.0, proc=None, retry=0.0)), mock.patch.dict(crew.seats, clear=True), \
             mock.patch.dict(crew.waiting, clear=True), mock.patch.dict(jobs.threads, clear=True), mock.patch.dict(autopilot.pending, clear=True):
            awake.tick()
            self.assertEqual(asked, [], 'İş yokken istek yok')
            jobs.threads['a'] = alive
            crew.waiting[('a', 'yanıt')] = dict(pool=[])
            autopilot.pending['t'] = dict(job='b')
            jobs.threads['b'] = alive
            awake.tick()
            self.assertEqual(asked, [], 'Kota veya izin bekleyen iş uyanık tutmaz')
            crew.seats[('a', 'yanıt')] = 'Claude'
            awake.tick()
            awake.tick()
            self.assertEqual(asked, [True], 'İstek bir kez yapılır')
            crew.seats.clear()
            clock[0] += awake.LINGER - 1
            awake.tick()
            self.assertEqual(asked, [True], 'Adımlar arasındaki kısa boşlukta bırakılmaz')
            clock[0] += 2
            awake.tick()
            self.assertEqual(asked, [True, False])
            crew.waiting.clear()  # Ajan yok ama panel testleri çalışıyor
            awake.tick()
            self.assertEqual(asked, [True, False, True])
            config.switch('awake', False)
            self.addCleanup(config.switch, 'awake', True)
            awake.tick()
            self.assertEqual(asked, [True, False, True, False], 'Ayar kapanınca hemen bırakılır')
            awake.tick()
            self.assertEqual(len(asked), 4)

    def test_a_decision_is_tied_only_to_changes_that_carry_it(self):
        import drift, ledger, review, trail
        self.code_project()
        no = ledger.add(self.P, 'Kullanıcı', 'karar', 'Düğmeler mavi olacak')
        seen = lambda: trail.view(self.P).get(no)
        new = lambda: uuid.uuid4().hex[:10]
        # Yazmayanın ve pakette olmayan dosyanın bildirimi, bir de benzer sözler bağ kurmaz
        self.offer(new(), {'a.txt': '1\n'}, f'UYGULANDI #{no}: a.txt', writing=False)
        self.offer(new(), {'a.txt': '1\n'}, f'UYGULANDI #{no}: b.txt içinde')
        self.offer(new(), {'a.txt': '1\n'}, f'UYGULANDI #{no}: gerekli düzenlemeyi yaptım')
        self.offer(new(), {'a.txt': '1\n'}, 'Düğmeler mavi olacak, a.txt değişti')
        self.offer(new(), {'a.txt': '1\n'}, f'UYGULANDI #{no + 50}: a.txt')
        self.assertIsNone(seen())
        with mock.patch.object(drift, 'follow_later'):
            key = self.offer(new(), {'a.txt': '2\n', 'b.txt': '2\n'}, f'UYGULANDI #{no}: a.txt düğmesi mavi')
            got = seen()
            self.assertEqual((got['state'], got['changes'][0]['files'], got['changes'][0]['who']), ('bekliyor', ['a.txt'], ['Claude']))
            review.decide({'id': key, 'action': 'Onayla'})
            self.assertEqual(seen()['state'], 'uygulandı')
            review.decide({'id': key, 'action': 'Geri al'})
            self.assertEqual(seen()['state'], 'geri alındı')
            key = self.offer(new(), {'a.txt': '4\n'}, f'UYGULANDI #{no}: a.txt ve eksik.js')
            review.decide({'id': key, 'action': 'Onayla'})
            self.assertEqual(seen()['state'], 'kısmen', 'Söylenen dosyalardan biri pakette yoksa tam sayılmaz')
            review.decide({'id': key, 'action': 'Geri al'})
            # İki dosyaya dağılan karar: birini seçip onaylamak tam onay sayılmaz
            key = self.offer(new(), {'a.txt': '3\n', 'b.txt': '3\n'}, f'UYGULANDI #{no}: a.txt ve b.txt')
            drift.split(self.pack_of(key), {'a.txt'}, lambda new: review.decide({'id': new, 'action': 'Onayla'}))
            self.assertEqual(seen()['state'], 'kısmen')
        item = next(x for x in ledger.listing(self.P)['items'] if x['no'] == no)
        self.assertEqual(item['trail']['state'], 'kısmen')
        newer = ledger.act(dict(project=self.P, action='değiştir', no=no, text='Düğmeler yeşil olacak'))
        self.assertEqual(ledger.book(self.P)[newer]['replaces'], no)
        self.assertIsNone(trail.view(self.P).get(newer), 'Yeni karar eskisinin bağını almaz')

    def test_split_and_renewed_changes_keep_an_honest_trail(self):
        import trail
        packs, out = [], []
        link = lambda *files: [dict(no=3, who=['Claude'], how='x', files=list(files), missing=[])]
        pack = lambda key, files, **kw: packs.append(dict(pack=True, project='P', job='J', at='2027-01-01T10:00:00+00:00', proposal=key, file=files[0], files=[dict(path=f) for f in files], checks=[], **kw))
        say = lambda key, what, **kw: packs.append(dict(project='P', job='J', at='2027-01-01T11:00:00+00:00', ref=key, decision=what, **kw))
        with mock.patch.object(trail, 'rows', lambda: packs):
            state = lambda: (trail.view('P').get(3) or {}).get('state')
            pack('a', ['x.js', 'y.js'], links=link('x.js', 'y.js'))
            say('a', 'Yenilendi', next='b')
            pack('b', ['x.js'], part=True, split='a')
            pack('c', ['y.js'], part=True, split='a')
            say('b', 'Onayla')
            self.assertEqual(state(), 'kısmen', 'Seçilen dosyaların onayı tam onay değildir')
            say('c', 'Onayla')
            self.assertEqual(state(), 'uygulandı')
            packs.clear()
            pack('a', ['x.js', 'y.js'], links=link('x.js', 'y.js'))
            say('a', 'Yenilendi', next='b')
            pack('b', ['x.js'])
            say('b', 'Onayla')
            self.assertEqual(state(), 'kısmen', 'Yenilenirken bir dosya kaybolduysa tam sayılmaz')
            packs[2]['links'] = link('x.js')
            self.assertEqual(state(), 'kısmen', 'Daha dar yeni bildirim önceki kapsamı silmez')
            packs.clear()
            pack('a', ['x.js'], links=link('x.js'))
            say('a', 'Yenilendi', next='b')
            pack('b', ['z.js'])
            self.assertIsNone(state(), 'Yeni sürümde o dosya değişmiyorsa bağ kalmaz')
            say('b', 'Yenilendi', next='d')
            pack('d', ['x.js'], back='a')
            self.assertEqual((state(), [c['proposal'] for c in trail.view('P')[3]['changes']]), ('bekliyor', ['d']))
            # Aynı adlı iki dosya ayırt edilemez, tam yol edilir; ekipten gelen bildirimler birleşir
            names = ['on/index.ts', 'arka/index.ts', 'b.ts']
            self.assertEqual([trail.match(s, names) for s in ('index.ts', 'on/index.ts', 'B.ts', './b.ts')], ['', 'on/index.ts', 'b.ts', 'b.ts'])
            packs[:] = [dict(entry='uygulama', job='J', on=3, who=w, slot=s, body=t) for w, s, t in (('Claude', 'Geliştirme', 'arka/index.ts Node.js ile'), ('Codex', 'Düzeltme', 'b.ts'))]
            self.assertEqual(trail.links(dict(job='J'), 'ekip', names), [dict(no=3, who=['Claude', 'Codex'], how='b.ts', files=['arka/index.ts', 'b.ts'], missing=[])])
            self.assertEqual(trail.links(dict(job='J'), 'Claude', names), [])
            packs[0]['body'] = 'b.ts ve c.dart'
            self.assertEqual(trail.links(dict(job='J'), 'ekip', names)[0]['missing'], ['c.dart'])

    @unittest.skipIf(os.name == 'nt', 'Windows yardımcı süreç kullanmaz')
    def test_wake_helper_leaves_no_process_behind(self):
        import awake
        if not shutil.which('caffeinate' if sys.platform == 'darwin' else 'systemd-inhibit'):
            self.skipTest('yardımcı program yok')
        self.assertTrue(awake.request(True))
        group = awake.now['proc'].pid
        time.sleep(0.5)
        awake.close()
        time.sleep(0.5)
        with self.assertRaises(ProcessLookupError):
            os.killpg(group, 0)

    def test_notifications_come_once_and_only_when_needed(self):
        import config, notify, studio
        self.code_project()
        shown, clock = [], [1000.0]
        job = lambda: dict(job=uuid.uuid4().hex[:10], project=self.P, mode='Görev', people=['Claude'])

        def later(seconds=notify.WAIT + 1):
            clock[0] += seconds
            notify.tick()
            out, shown[:] = list(shown), []
            return out
        with mock.patch.object(notify, 'show', lambda *a: shown.append(a)), mock.patch.object(notify, 'queue', []), mock.patch.object(notify, 'asked', set()), \
             mock.patch.dict(notify.eye, at=-1e9), mock.patch.object(notify.time, 'monotonic', lambda: clock[0]):
            import jobs
            a = job()
            a['thread'] = a['job']
            jobs.event(a, 'Kullanıcı', 'Sırada', 'gizli metin')
            jobs.event(a, 'Studio', 'Bitti', 'x')
            self.assertEqual(later(1), [], 'Devamı gelebilir, biraz beklenir')
            self.assertEqual(later(), [(self.P, 'İş bitti.')])
            self.assertEqual(later(), [], 'Aynı haber yinelenmez')
            jobs.event(a, 'Kullanıcı', 'İptal', 'x')
            self.assertEqual(later(), [], 'Kullanıcının durdurduğu iş haber edilmez')
            jobs.event(a, 'Studio', 'Bitti', 'x')
            clock[0] += 1
            notify.seen()
            self.assertEqual(later(), [], 'Panel önündeyken bildirim çıkmaz')
            clock[0] += 1
            jobs.event(a, 'Studio', 'Bitti', 'x')
            self.assertEqual(len(later()), 1, 'Panelden ayrıldıktan hemen sonra biten iş kaybolmaz')
            # Aynı konuşmada sıradaki iş sürerken ara adım haber edilmez
            b = dict(job(), thread=a['thread'])
            jobs.event(b, 'Kullanıcı', 'Sırada', 'y')
            jobs.event(a, 'Studio', 'Bitti', 'x')
            self.assertEqual(later(), [])
            import autopilot
            jobs.event(b, 'Studio', 'Medium izni', 'x')
            self.assertEqual(later(), [], 'Bu arada cevaplanan izin haber edilmez')
            jobs.event(b, 'Studio', 'Kesildi', 'x')
            later()
            with mock.patch.dict(autopilot.pending, {'t': dict(job=b['job'], choice='')}):
                for _ in range(2):
                    jobs.event(b, 'Studio', 'Medium izni', 'x')
                self.assertEqual(later(), [(self.P, notify.TEXT['izin'])], 'Bir iş için izin bir kez haber edilir')
                jobs.event(b, 'Studio', 'Medium izni', 'x')
                self.assertEqual(later(), [])
            jobs.event(b, 'Studio', 'Bitti', 'x')
            later()
            key = self.offer(uuid.uuid4().hex[:10], {'a.txt': 'yeni\n'})
            e = self.pack_of(key)
            c = dict(job(), job=e['job'], thread=e['job'])
            jobs.event(c, 'Studio', 'Bitti', 'x')
            jobs.event(dict(job(), thread='z'), 'Studio', 'Kesildi', 'x')
            self.assertEqual(later(), [(self.P, '1 onay bekliyor, 1 iş yarıda kaldı.')], 'Peş peşe gelenler tek bildirimdir')
            config.hush('bekliyor', True)
            jobs.event(c, 'Studio', 'Bitti', 'x')
            jobs.event(dict(job(), thread='z'), 'Studio', 'Kesildi', 'x')
            self.assertEqual(later(), [(self.P, notify.TEXT['durdu'])], 'Susturulan tür haber edilmez, diğerleri edilir')
            config.hush('bekliyor', False)
            self.assertEqual(config.load()['quiet'], [])
            config.switch('notify', False)
            self.addCleanup(config.switch, 'notify', True)
            jobs.event(c, 'Studio', 'Bitti', 'x')
            self.assertEqual(later(), [])

    def test_terminal_runs_what_the_user_types(self):
        import jobs, shell
        self.code_project(**{'a.js': 'let a = 1\n'})

        def go(command, say=None):
            r = shell.room(self.P)
            before = len(r['text'])
            shell.act(dict(project=self.P, do='run', text=command))
            if say:
                time.sleep(1.5)
                shell.act(dict(project=self.P, do='say', text=say))
            end = time.monotonic() + 30
            while r['p'] and time.monotonic() < end:
                time.sleep(0.03)
            self.assertIsNone(r['p'], command)
            return r['text'][before:]
        py = f'& "{sys.executable}"' if os.name == 'nt' else f'"{sys.executable}"'
        root = shell.room(self.P)['cwd']
        self.assertIn('şğı', go('echo şğı'))
        go('mkdir alt')
        go('cd alt')
        self.assertEqual(Path(shell.room(self.P)['cwd']).name, 'alt', 'Klasör sonraki komuta taşınır')
        go('cd ..')
        go('rmdir alt')
        self.assertFalse((Path(root) / 'alt').exists(), 'Terminal klasörü kilitli tutmaz')
        self.assertIn('Çıkış kodu: 3', go(py + ' -c "import sys; sys.exit(3)"'))
        self.assertIn('Selam Ali', go(py + """ -c "print('Selam', input('Ad? '))" """, say='Ali'))
        text = shell.room(self.P)['text']
        self.assertNotIn('studio-', text, 'Klasör işareti kullanıcıya görünmez')
        shell.act(dict(project=self.P, do='run', text=py + ' -c "import time; time.sleep(60)"'))
        with self.assertRaises(ValueError):
            shell.act(dict(project=self.P, do='run', text='echo iki'))
        shell.act(dict(project=self.P, do='stop'))
        end = time.monotonic() + 15
        while shell.room(self.P)['p'] and time.monotonic() < end:
            time.sleep(0.05)
        view = shell.view(self.P, -1)
        self.assertTrue(view['text'].endswith('Durduruldu\n') and not view['running'])
        self.assertIsNone(shell.view(self.P, view['rev'])['text'], 'Değişmeyen çıktı yeniden gönderilmez')
        self.assertFalse(any('time.sleep(60)' in str(e) for e in jobs.rows()), 'Yazılan komut kayıtlara geçmez')
        with tempfile.TemporaryDirectory() as other:
            with mock.patch.object(shell.project, 'source', return_value=Path(other)):
                self.assertEqual(shell.room(self.P)['cwd'], str(Path(other)), 'Başka klasör bağlanınca terminal oraya geçer')
        shell.room(self.P)
        r = dict(text='', rev=0)
        for part in ('%1\r', '%50\r%100', '\r\nbitti\r', '\n\x1b[31mkırmızı\x1b[0m'):
            shell.add(r, part)
        self.assertEqual(r['text'], '%100\nbitti\nkırmızı')
        for bad in (dict(do='run', text=' '), dict(do='say', text='x'), dict(do='yok')):
            with self.assertRaises(ValueError):
                shell.act(dict(bad, project=self.P))

    def test_phone_sees_only_what_it_may(self):
        import config, jobs, phone, studio
        self.code_project(**{'a.js': 'let a = 1\n'})
        old = studio.PORT, studio.host
        with socket.socket() as c:
            c.bind(('127.0.0.1', 0))
            studio.PORT = min(c.getsockname()[1], 65000)
        studio.host = f'127.0.0.1:{studio.PORT}'

        def ask(path, body=None, cookie='', **head):
            site = phone.view()['address'][7:]
            c = http.client.HTTPConnection(*site.split(':'), timeout=10)
            c.request('POST' if body is not None else 'GET', path, body, {'Host': site, 'Origin': 'http://' + site, 'X-Studio': '1', 'Cookie': cookie, 'User-Agent': 'x iPhone x', **head})
            r = c.getresponse()
            out = r.status, r.read().decode('utf8'), r.getheader('Set-Cookie') or ''
            c.close()
            return out
        try:
            self.assertFalse(phone.view()['on'], 'Baştan kapalıdır')
            with mock.patch.object(phone, 'lan', return_value=''), self.assertRaises(ValueError):
                phone.act(dict(do='on'))
            with mock.patch.object(phone, 'lan', return_value='127.0.0.1'):
                code = phone.act(dict(do='on'))['code']
                self.assertRegex(code, r'^\d{8}$')
                self.assertIn('8 haneli', ask('/')[1])
                self.assertIn('content="same-origin"', ask('/')[1], 'Yoksa tarayıcı formu Origin: null ile gönderir')
                self.assertEqual([ask(p)[0] for p in ('/events', '/app.js', '/setup')], [401] * 3, 'Eşlenmeden hiçbir şey okunmaz')
                self.assertEqual(ask('/job', '{}')[0], 403)
                self.assertEqual(ask('/pair', 'code=1', Origin='http://kotu.example')[0], 403)
                self.assertEqual(ask('/', Host='kotu.example')[0], 403)
                self.assertIn('Kod yanlış', ask('/pair', 'code=00000')[1])
                status, _, cookie = ask('/pair', 'code=' + code)
                self.assertEqual(status, 303)
                self.assertTrue('HttpOnly' in cookie and 'SameSite=Strict' in cookie)
                cookie = cookie.split(';')[0]
                self.assertEqual(ask('/pair', 'code=' + code)[0], 403, 'Kod tek kullanımlıktır')
                self.assertNotIn(cookie[7:], config.config_path().read_text('utf8'), 'Anahtarın kendisi diske yazılmaz')
                status, text, _ = ask('/events', cookie=cookie)
                got = json.loads(text)
                self.assertEqual((status, got['phone'], got['prompts'], got['talks'], got['code'][self.P]['path']), (200, dict(remote=True, approve=False), None, '', ''))
                self.assertNotIn(json.dumps(str(config.projects_dir()))[1:-1], json.dumps({k: v for k, v in got.items() if k != 'events'}))
                self.assertFalse({'dataHome', 'repoPath'} & set(got['setup']) or any('maskedKey' in p or 'cliResolved' in p for p in got['setup']['providers'].values()))
                closed_get = ('/setup', '/report', *(f'/{x}?project=' + urllib.parse.quote(self.P) for x in ('run', 'card', 'terminal', 'progress')), '/../config.json')
                self.assertEqual([ask(p, cookie=cookie)[0] for p in closed_get], [403] * len(closed_get))
                closed_post = ('/run', '/card', '/terminal', '/access', '/settings', '/providers/save', '/phone', '/updates/install', '/shutdown', '/projects/add', '/link', '/decision', '/pause', '/mcp', '/back')
                self.assertEqual([ask(p, '{}', cookie)[0] for p in closed_post], [403] * len(closed_post))
                self.assertEqual(ask('/note', json.dumps(dict(project=self.P, text='Telefondan not')), cookie)[0], 200)
                self.assertTrue(any(e.get('body') == 'Telefondan not' for e in jobs.rows()))
                self.assertEqual(ask('/note', '{}', cookie, Origin='http://kotu.example')[0], 403)
                phone.act(dict(do='approve', on=True))
                self.assertEqual(ask('/decision', '{}', cookie)[0], 200, 'İzin verilince karar isteği panele ulaşır')
                phone.act(dict(do='approve', on=False))
                self.assertEqual(ask('/decision', '{}', cookie)[0], 403)
                phone.act(dict(do='forget', id=phone.devices()[0]['id']))
                self.assertEqual(ask('/events', cookie=cookie)[0], 401, 'Kaldırılan telefon giremez')
                phone.act(dict(do='code'))
                for _ in range(phone.TRIES):
                    last = ask('/pair', 'code=1')[1]
                self.assertIn('Çok fazla', last)
                self.assertEqual(phone.view()['code'], '')
                config.set_phone(devices=[dict(id='a', name='Eski', hash='b', at=1)])
                self.assertEqual(phone.devices(), [], 'Süresi dolan cihaz düşer')
            with mock.patch.object(phone, 'lan', return_value='10.0.0.9'):
                phone.tick()
            self.assertEqual((phone.view()['on'], phone.view()['why']), (False, 'ağ değişti'))
        finally:
            phone.stop()
            config.set_phone(devices=[], approve=False)
            studio.PORT, studio.host = old

    def test_sandboxed_commands_cannot_use_the_panel(self):
        import platform_runtime, studio
        old = studio.PORT, studio.host
        srv = studio.Server(('127.0.0.1', 0), studio.Handler)
        studio.PORT = srv.server_address[1]
        studio.host = f'127.0.0.1:{studio.PORT}'
        threading.Thread(target=srv.serve_forever, daemon=True).start()

        def status(path, body=None):
            req = urllib.request.Request(f'http://{studio.host}{path}', data=body, headers={'Origin': 'http://' + studio.host, 'X-Studio': '1'})
            try:
                with urllib.request.urlopen(req, timeout=10) as r:
                    return r.status
            except urllib.error.HTTPError as err:
                return err.code
        try:
            self.assertEqual(status('/'), 200)
            code = "import urllib.request,sys;print(urllib.request.urlopen(sys.argv[1]).status)"
            other = subprocess.run([sys.executable, '-c', code, f'http://{studio.host}/'], capture_output=True, text=True, timeout=30)
            self.assertEqual(other.stdout.strip(), '200', 'Kullanıcının kendi tarayıcısı girebilmeli: ' + other.stderr[-300:])
            with mock.patch.object(platform_runtime, 'trusted_client', return_value=False):
                self.assertEqual([status('/'), status('/events'), status('/decision', b'{}'), status('/run', b'{}'), status('/card', b'{}'), status('/card')], [403] * 6)
                self.assertEqual([status('/job', b'x' * 5000) for _ in range(150)], [403] * 150, 'Ret yanıtı her seferinde ulaşır')
                with socket.create_connection(('127.0.0.1', studio.PORT), timeout=10) as slow:  # Gövdeyi damla damla yollayan
                    slow.sendall(b'POST /job HTTP/1.1\r\nHost: x\r\nContent-Length: 60000\r\n\r\n')
                    began, slow_reply = time.monotonic(), b''
                    slow.settimeout(0.1)
                    while not slow_reply and time.monotonic() - began < 6:
                        with contextlib.suppress(TimeoutError):
                            slow.sendall(b'x')
                            slow_reply = slow.recv(100)
                    self.assertIn(b' 403 ', slow_reply)
                    self.assertLess(time.monotonic() - began, 3)
                self.assertEqual(status('/ping'), 200)
            if platform_runtime.IS_WIN:
                self.assertFalse(platform_runtime.trusted_client(1, studio.PORT), 'Sahibi bulunamayan bağlantı kabul edilmez')
                real = platform_runtime._identity
                for fake in (lambda h: (b'baska', False), lambda h: (real(h)[0], True), lambda h: None):
                    seen = []
                    with mock.patch.object(platform_runtime, '_identity', lambda h: real(h) if seen else (seen.append(1), fake(h))[1]), \
                            mock.patch.object(platform_runtime, '_client_pid', return_value=os.getppid() or 4), mock.patch.object(platform_runtime._kernel, 'OpenProcess', return_value=platform_runtime._kernel.GetCurrentProcess()):
                        self.assertFalse(platform_runtime.trusted_client(5, studio.PORT))
        finally:
            srv.shutdown()
            srv.server_close()
            studio.PORT, studio.host = old

    def test_run_button_opens_and_closes_the_app(self):
        import config, runner, shots
        code = self.code_project(**{'server/package.json': '{"scripts":{"start":"x","local":"y"}}', 'package.json': '{"scripts":{"dev":"vite"}}'})
        self.assertEqual([(s['dir'], s['cmd']) for s in runner.plan(self.P)], [('server', 'npm run local'), ('', 'npm run dev')])
        (code / 'package.json').write_text('{"dependencies":{"react-native":"1"},"scripts":{"start":"x"}}', 'utf8')
        self.assertFalse(runner.android(self.P))
        (code / 'android/app').mkdir(parents=True)
        (code / 'android/app/build.gradle').write_text('applicationId "com.deneme"', 'utf8')
        self.assertTrue(runner.android(self.P))
        for bad in ([dict(cmd='a', dir='../..')], [dict(cmd='a\nb')], [dict(cmd='a')] * 5):
            with self.assertRaises(ValueError):
                runner.save(self.P, bad)
        (code / 'node_modules').mkdir()  # Paket kurulumu denenmesin
        (code / 'uygulama.py').write_text("import time\nprint('ğüş http://localhost:5999/', flush=True)\ntime.sleep(60)\n", 'utf8')
        (code / 'bozuk.py').write_text("raise SystemExit('kırıldı')", 'utf8')

        def until(*want):
            end = time.monotonic() + 25
            while runner.runs[self.P]['state'] not in want and time.monotonic() < end:
                time.sleep(0.05)
            self.assertIn(runner.runs[self.P]['state'], want, list(runner.runs[self.P]['log']))
        (code / 'dolu.py').write_text("raise SystemExit('EADDRINUSE')", 'utf8')
        runner.save(self.P, [dict(name='Sunucu', cmd=f'"{sys.executable}" "dolu.py"')])
        runner.start(self.P)
        until('hata')
        self.assertIn('kapısı dolu', runner.state(self.P)['why'], 'Açılmayan uygulama açık görünmez')
        runner.save(self.P, [dict(name='Paketler', cmd=f'"{sys.executable}" -X utf8 "uygulama.py"')])
        self.assertEqual(len(config.load()['project_runs'][self.P]), 1)
        runner.start(self.P)
        until('açık', 'hata')
        self.assertEqual((runner.state(self.P)['state'], runner.state(self.P)['url']), ('açık', 'http://localhost:5999/'), list(runner.runs[self.P]['log']))
        self.assertTrue(any('ğüş' in x for x in runner.detail(self.P)['log']))
        q = runner.runs[self.P]['procs'][0]['p']
        with self.assertRaises(ValueError):
            runner.start(self.P)
        runner.stop(self.P)
        until('durdu')
        self.assertIsNotNone(q.wait(5))
        runner.save(self.P, [dict(cmd=f'"{sys.executable}" -X utf8 bozuk.py')])
        runner.start(self.P)
        until('hata')
        self.assertIn('açılmadan kapandı', runner.state(self.P)['why'])
        self.assertTrue(any('kırıldı' in x for x in runner.detail(self.P)['log']))
        runner.save(self.P, [])
        self.assertNotIn(self.P, config.load()['project_runs'])
        runner.runs[self.P].update(state='açık', android=True)
        self.addCleanup(runner.runs.clear)
        with mock.patch.object(shots, 'rows', side_effect=AssertionError('Uygulama açıkken ekran çekilmez')):
            shots.last = 0.0
            shots.tick()

    def fake_vectors(self, texts, limit=0):
        """Aynı konudaki sözleri yakın gösteren sahte model."""
        import array, math
        self.asked += [t for t in texts if t.startswith('search_document')]
        topics = [('kırmızı', 'renk', 'boya'), ('para', 'fatura', 'ödeme')]
        out = []
        for t in texts:
            v = [1.0 + 5 * any(w in t.casefold() for w in ws) for ws in topics] + [0.0] * 254
            long = math.hypot(*v)
            out.append(array.array('f', [x / long for x in v]).tobytes())
        return out

    def test_meaning_search_finds_other_words_only_in_allowed_records(self):
        import config, ledger, recall, sense
        a, b = ('Arama ' + uuid.uuid4().hex[:6] for _ in range(2))
        config.add_project(a), config.add_project(b)
        ledger.add(a, 'Claude', 'karar', 'Düğme kırmızı kalacak')
        ledger.add(a, 'Claude', 'karar', 'Fatura kesildi')
        ledger.add(b, 'Claude', 'karar', 'Başka projede boya seçildi')
        self.asked = []
        with mock.patch.object(sense, 'vectors', self.fake_vectors), mock.patch.object(sense, 'ready', return_value=True):
            texts = sense.material()
            while sense.index(texts):
                pass
            count = len(self.asked)
            self.assertFalse(sense.index(texts))
            self.assertEqual(len(self.asked), count, 'Aynı metin yeniden işlenmez')
            j = dict(project=a, thread='t', job='olmayan')
            found = recall.fetch(j, [('ARA', 'hangi renk')])[0]
            self.assertIn('kırmızı', found)
            self.assertNotIn('Başka projede', found)
            self.assertIn('Fatura kesildi', recall.fetch(j, [('ARA', 'ödeme')])[0])
            self.assertIn('ilgili yer', recall.cut('x ' * 500 + 'ilgili yer' + ' y' * 300, set(), 3), 'Uzun kaydın ilgili bölümü gösterilir')
            while sense.index({}):
                pass
            self.assertEqual(sense.near('renk', {sense.key(t) for t in texts}), [], 'Silinen kaydın vektörü kalmaz')
        self.assertIn('eşleşen kayıt yok', recall.fetch(j, [('ARA', 'ödeme')])[0], 'Model yoksa kelime araması sürer')

    def test_daily_backup_has_no_keys(self):
        import sense, studio, zipfile, platform_runtime
        studio.record('Kullanıcı', 'Sohbet', 'x', 'yedeklenecek söz')
        spot = platform_runtime.data_home() / 'yedek'
        spot.mkdir(parents=True, exist_ok=True)
        for n in range(1, 10):
            (spot / f'2020-01-0{n}.zip').write_bytes(b'')
        with zipfile.ZipFile(sense.backup()) as z:
            self.assertLessEqual(set(z.namelist()), {'history/events.jsonl', 'config.json'})
            self.assertIn('yedeklenecek söz', z.read('history/events.jsonl').decode())
        self.assertEqual(len(list(spot.iterdir())), sense.KEEP)

    def test_mac_archive_is_unpacked_safely(self):
        import io, kit, tarfile
        file = self.tmp / 'a.tgz'
        with tarfile.open(file, 'w:gz') as t:
            for name, mode in (('ust/llama-server', 0o755), ('../../kacak.txt', 0o644)):
                item = tarfile.TarInfo(name)
                item.size, item.mode = 3, mode
                t.addfile(item, io.BytesIO(b'abc'))
        kit.unzip(file, self.tmp / 'a')
        self.assertEqual(sorted(p.name for p in (self.tmp / 'a').iterdir()), ['kacak.txt', 'llama-server'])
        self.assertFalse((self.tmp.parent / 'kacak.txt').exists())

    def test_records_can_live_apart_and_waiting_notes_are_taken(self):
        import config, jobs
        with tempfile.TemporaryDirectory() as t, mock.patch.dict(os.environ, AI_STUDIO_RECORDS=t):
            self.assertEqual(config.projects_dir(), Path(t).absolute() / 'Projeler')
            self.assertNotEqual(config.config_path().parent, Path(t).absolute())
            with self.assertRaises(ValueError):
                config.checked_code_path(str(config.projects_dir()))
            box = config.history_dir() / 'bridge'
            box.mkdir()
            (box / 'a.json').write_text('{"text": "not", "uid": "u1"}', 'utf8')
            (box / 'b.json').write_text('bozuk', 'utf8')
            with mock.patch.object(jobs, 'note') as note:
                jobs.spool()
            note.assert_called_once_with({'text': 'not', 'uid': 'u1'})
            self.assertEqual([f.name for f in box.iterdir()], ['b.bad'])

    def test_mac_start_needs_no_name_lookup_and_no_eval(self):
        import desktop, studio
        with mock.patch('socket.getfqdn', side_effect=AssertionError('alan adı sorgusu')):
            studio.Server(('127.0.0.1', 0), studio.Handler).server_close()
        window = mock.Mock()
        with mock.patch.object(sys, 'platform', 'darwin'):
            desktop.run_js(window, '1')
        window.run_js.assert_called_once_with('1')
        window.evaluate_js.assert_not_called()

    def test_unreleased_menu_bar_is_only_in_the_test_environment(self):
        import config
        with mock.patch.dict(os.environ):
            os.environ.pop('AI_STUDIO_TEST', None)
            self.assertFalse(config.testing())
            os.environ['AI_STUDIO_TEST'] = '1'
            self.assertTrue(config.testing())
        here = ROOT / 'web'
        self.assertEqual((here / 'panel.html').read_bytes().count(b'<body>'), 1)
        self.assertIn('body:not(.test) #menubar', (here / 'app.css').read_text('utf8'))

    def test_readme_prompts_match_the_app(self):
        import providers
        readme = (ROOT / 'README.md').read_text('utf8')
        for agent, text in providers.setup_prompts().items():
            self.assertIn(text, readme, agent)

    @unittest.skipIf(os.name == 'nt', 'Yalnızca macOS/Linux')
    def test_posix_launcher(self):
        launcher = ROOT / 'Baslat.command'
        self.assertNotIn(b'\r', launcher.read_bytes())
        self.assertTrue(os.access(launcher, os.X_OK), 'Baslat.command çalıştırılabilir değil')
        with socket.socket() as s:
            s.bind(('127.0.0.1', 0))
            port = s.getsockname()[1]
        # Finder gibi dar bir PATH ile
        env = {'PATH': f'{Path(sys.executable).parent}:/usr/bin:/bin', 'HOME': str(Path.home()), 'AI_STUDIO_HOME': str(self.home)}
        try:
            r = subprocess.run([str(launcher), '--no-browser', '--port', str(port)], env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)
            self.assertIn(f'127.0.0.1:{port}/', r.stdout, r.stderr)
        finally:
            self.studio('--stop')


if __name__ == '__main__':
    unittest.main()
