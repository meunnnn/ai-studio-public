"""Telefondan erişim: aynı ev ağındaki eşlenmiş telefon konuşmaları görür, mesaj yazar, izin verilirse onaylar.
Baştan kapalıdır, panel kapanınca veya ağ değişince kapanır. Ayar, terminal, çalıştırma ve bağlantı ekranlarına telefondan ulaşılamaz.
Bağlantı şifresizdir (http): yalnızca güvenilen ev ağında açılmalıdır."""
from studio import *
import hashlib, hmac, html, ipaddress, secrets
import config, platform_runtime, studio

DAYS = 30        # Eşlenen telefon bu kadar gün hatırlanır
CODE_LIFE = 300  # Kodun ömrü (saniye)
TRIES = 5
GET = re.compile(r'/(?:|app\.js|app\.css|events|files|fresh|ledger|images/[\w.]+|videos/[\w.]+|pack/[a-f0-9]+)')
POST = {'/job', '/steer', '/later', '/cancel', '/note', '/effort', '/retry', '/finish', '/without', '/upload/image',
        '/board', '/ledger', '/inspect'}
DECIDE = {'/decision', '/back'}  # Yalnızca kullanıcı telefondan onayı açtıysa
now: dict = dict(server=None, ip='', port=0, code='', until=0.0, wrong=0, why='')
guard = threading.RLock()


def lan() -> str:
    """Bu bilgisayarın ev ağındaki adresi. Paket göndermeden, işletim sisteminin seçtiği çıkış adresinden okunur."""
    with contextlib.suppress(OSError), socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.connect(('192.0.2.1', 9))
        ip = ipaddress.ip_address(s.getsockname()[0])
        if ip.is_private and not ip.is_loopback and not ip.is_link_local:
            return str(ip)
    return ''


def digest(token: str) -> str:
    return hashlib.sha256(token.encode('utf8')).hexdigest()


def devices() -> list[dict]:
    old = time.time() - DAYS * 86400
    return [d for d in config.load()['phone']['devices'] if d['at'] > old]


def owner(cookie: str) -> bool:
    token = next((v for k, _, v in (c.strip().partition('=') for c in cookie.split(';')) if k == 'studio'), '')
    mark = digest(token)
    return bool(token) and any([hmac.compare_digest(d['hash'], mark) for d in devices()])


def device_name(agent: str) -> str:
    return next((n for k, n in (('iPhone', 'iPhone'), ('iPad', 'iPad'), ('Android', 'Android')) if k in agent), 'Tarayıcı')


def pair(code: str, agent: str) -> str:
    """Kod doğruysa bu telefona özel anahtar üretir. Diskte yalnızca anahtarın özeti durur."""
    with guard:
        if not now['code'] or time.time() > now['until']:
            raise ValueError('Kodun süresi dolmuş. Bilgisayardan yeni kod al')
        if not hmac.compare_digest(now['code'].encode(), code.strip().replace(' ', '').encode('utf8', 'replace')):
            now['wrong'] += 1
            if now['wrong'] >= TRIES:
                now['code'] = ''
                raise ValueError('Çok fazla yanlış deneme. Bilgisayardan yeni kod al')
            raise ValueError('Kod yanlış')
        now['code'] = ''
    token, name = secrets.token_urlsafe(32), device_name(agent)
    config.set_phone(devices=[*devices(), dict(id=secrets.token_hex(4), name=name, hash=digest(token), at=int(time.time()))][-10:])
    record('Kullanıcı', 'Kontrol', name + ' telefon erişimi için eşlendi')
    return token


# Panelin no-referrer kuralı formu 'Origin: null' ile göndertir; bu sayfada kendi adresine izin verilir
PAGE = '''<!doctype html><html lang="tr"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="referrer" content="same-origin"><title>AI Studio</title>
<body style="margin:0;background:#16171b;color:#ececec;font:17px/1.5 system-ui,sans-serif;display:flex;min-height:100vh;align-items:center;justify-content:center">
<form method="post" action="/pair" style="width:min(320px,86vw)"><h1 style="font-size:24px">AI Studio</h1><p>Bilgisayardaki panelde yazan 8 haneli kodu gir.</p>
<input name="code" inputmode="numeric" autocomplete="one-time-code" maxlength="9" autofocus aria-label="Kod" style="width:100%;box-sizing:border-box;font-size:26px;letter-spacing:4px;padding:12px;border-radius:12px;border:1px solid #555;background:#1f2024;color:inherit">
<p role="alert" style="color:#ff8d85">{}</p><button style="width:100%;padding:14px;font-size:17px;font-weight:600;border:0;border-radius:12px;background:#ececec;color:#16171b">Bağlan</button></form>'''


class Remote(studio.Handler):
    """Aynı panelin dar hali: izin listesinde olmayan her yol kapalıdır."""
    timeout = 60

    def known(self) -> bool:
        return True

    def site(self) -> str:
        return f"{now['ip']}:{now['port']}"

    def inside(self) -> bool:
        """Geçerse istek, panelin kendi denetimlerinden de yerel adresle geçer."""
        if self.headers.get('Host') != self.site() or not owner(self.headers.get('Cookie') or ''):
            return False
        self.headers.replace_header('Host', studio.host)
        return True

    def form(self, text: str = '', status: int = 200) -> None:
        self.send(PAGE.format(html.escape(text)).encode('utf8'), 'text/html', status)

    def do_GET(self):
        route = urllib.parse.urlsplit(self.path).path
        with contextlib.suppress(ConnectionError):
            if self.headers.get('Host') != self.site():
                return self.send_error(403)
            if not self.inside():
                return self.form() if route == '/' else self.send_error(401)
            if not GET.fullmatch(route):
                return self.send_error(403)
            if route == '/events':
                boot_seen, _, count = self.headers.get('X-Since', '').partition(':')
                return self.send(json.dumps(narrow(studio.snapshot(int(count) if boot_seen == studio.boot and count.isdecimal() else 0)), ensure_ascii=False).encode('utf8'))
            super().do_GET()

    def do_POST(self):
        with contextlib.suppress(ConnectionError):
            if self.headers.get('Host') != self.site() or self.headers.get('Origin') != 'http://' + self.site():
                return self.send_error(403)
            if self.path == '/pair':
                return self.join()
            allowed = self.path in POST or self.path in DECIDE and config.load()['phone']['approve']
            if not self.inside() or not allowed:
                return self.send_error(403)
            self.headers.replace_header('Origin', 'http://' + studio.host)
            super().do_POST()

    def join(self) -> None:
        try:
            size = int(self.headers.get('Content-Length') or '0')
            raw = self.rfile.read(size) if 0 < size <= 200 else b''
            token = pair((urllib.parse.parse_qs(raw.decode('ascii', 'replace')).get('code') or [''])[0], self.headers.get('User-Agent') or '')
        except ValueError as err:
            return self.form(str(err), 403)
        self.send_response(303)
        self.send_header('Location', '/')
        self.send_header('Set-Cookie', f'studio={token}; HttpOnly; SameSite=Strict; Path=/; Max-Age={DAYS * 86400}')
        self.send_header('Content-Length', '0')
        self.end_headers()


def narrow(x: dict) -> dict:
    """Telefona gitmeyenler: bilgisayardaki yollar, anahtar izleri, kurulum metinleri."""
    setup = {k: v for k, v in x['setup'].items() if k not in ('dataHome', 'repoPath')}
    setup['providers'] = {n: {k: v for k, v in p.items() if k not in ('cliPath', 'cliResolved', 'maskedKey')} for n, p in setup['providers'].items()}
    return dict(x, setup=setup, prompts=None, talks='', runs={}, code={p: dict(name=c['name'], path='', android=False) for p, c in x['code'].items()},
                phone=dict(remote=True, approve=config.load()['phone']['approve']))


def start() -> None:
    with guard:
        if now['server']:
            return
        ip = lan()
        if not ip:
            raise ValueError('Bilgisayar bir ev ağına bağlı görünmüyor')
        for port in range(studio.PORT + 10, studio.PORT + 15):
            try:
                server = studio.Server((ip, port), Remote)
                break
            except OSError:
                continue
        else:
            raise ValueError('Telefon için boş kapı bulunamadı')
        now.update(server=server, ip=ip, port=port, why='')
    threading.Thread(target=server.serve_forever, daemon=True).start()
    record('Kullanıcı', 'Kontrol', 'Telefondan erişim açıldı')
    fresh_code()


def stop(why: str = '') -> None:
    with guard:
        server = now['server']
        now.update(server=None, code='', why=why)
    if server:
        server.shutdown()
        server.server_close()
        record('Studio' if why else 'Kullanıcı', 'Kontrol', 'Telefondan erişim kapandı' + (': ' + why if why else ''))


def fresh_code() -> None:
    with guard:
        now.update(code=f'{secrets.randbelow(10 ** 8):08d}', until=time.time() + CODE_LIFE, wrong=0)


def tick() -> None:
    """Bilgisayar başka bir ağa geçerse erişim kendiliğinden kapanır."""
    if now['server'] and lan() != now['ip']:
        stop('ağ değişti')


def view() -> dict:
    cfg = config.load()['phone']
    code = now['code'] if now['server'] and time.time() < now['until'] else ''
    return dict(remote=False, on=bool(now['server']), address=f"http://{now['ip']}:{now['port']}" if now['server'] else '', code=code, why=now['why'],
                approve=cfg['approve'], devices=[dict(id=d['id'], name=d['name'], at=d['at']) for d in devices()])


def act(x: dict) -> dict:
    do = x['do']
    if do == 'on':
        start()
    elif do == 'off':
        stop()
    elif do == 'code' and now['server']:
        fresh_code()
    elif do == 'approve':
        config.set_phone(approve=x['on'] is True)
        record('Kullanıcı', 'Kontrol', 'Telefondan onay ' + ('açıldı' if x['on'] is True else 'kapatıldı'))
    elif do == 'forget':
        config.set_phone(devices=[d for d in devices() if d['id'] != x['id']])
        record('Kullanıcı', 'Kontrol', 'Eşlenmiş telefon kaldırıldı')
    else:
        raise ValueError('Bilinmeyen işlem')
    return view()
