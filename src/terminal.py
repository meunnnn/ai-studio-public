"""Ajanların komut aracı. Yalnızca kullanıcının "komut da çalıştırsın" dediği projelerde açılır.
Komutlar işin kopyasında, Codex'in korumalı alanında çalışır: gerçek klasöre yazamaz, internete çıkamaz.
Claude aracı panelin kendi adresindeki küçük bir MCP ucundan kullanır; adres işe özeldir ve iş bitince kapanır."""
from studio import *
import base64, secrets
import checks, config, platform_runtime, project, providers, rounds

LIMIT = 300      # Bir komut en çok bu kadar sürer (saniye)
SHOW = 12000     # Ajana dönen çıktı (karakter)
TOOL = 'mcp__panel__komut'
rooms: dict[str, dict] = {}

ACCESS = {
    'oku': 'Yalnızca oku',
    'duzenle': 'Düzenle, onayla',
    'komut': 'Düzenle, komut çalıştır, onayla',
}


def sealed() -> bool:
    """Korumalı alan gerçekten internetsiz mi? Windows'ta Codex ağı güvenlik duvarı kuralıyla keser; duvar kapalıysa kural işlemez."""
    if not platform_runtime.IS_WIN:
        return True
    import winreg
    root = r'SYSTEM\CurrentControlSet\Services\SharedAccess\Parameters\FirewallPolicy'
    try:
        for name in ('DomainProfile', 'StandardProfile', 'PublicProfile'):
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, root + '\\' + name) as k:
                if winreg.QueryValueEx(k, 'EnableFirewall')[0] != 1:
                    return False
        return True
    except OSError:
        return False


OPEN_NET = ('Windows Güvenlik Duvarı kapalı. Bu haldeyken ajanların komutları internete çıkabilir, dosyaların dışarı sızabilir. '
            'Windows Güvenliği > Güvenlik duvarı ve ağ koruması bölümünden üç ağı da aç, sonra yeniden dene')


def trail(spot: dict, kind: str, text: str) -> dict:
    """Panelde canlı akan adım listesi: hangi dosya, hangi komut."""
    steps = spot.setdefault('steps', [])
    one = dict(kind=kind, text=' '.join(text.split())[:120])
    if steps and steps[-1]['kind'] == kind and steps[-1]['text'] == one['text'] and 'code' not in steps[-1]:
        return steps[-1]
    steps.append(one)
    spot['count'] = spot.get('count', 0) + 1
    del steps[:-30]
    return one


def access(p: str) -> str:
    return config.load()['project_access'].get(p) or 'duzenle'


def able(j: dict, n: str) -> bool:
    """Bu işte bu ajan komut çalıştırabilir mi?
    Korumalı alan diski okumayı engellemez; canlı sayfa açabilen Claude'a aynı işte komut verilmez."""
    if not (sealed() and j.get('code') and n in ('Codex', 'Claude') and access(j['project']) == 'komut' and providers.capabilities(n)['workspace_tools']):
        return False
    return n == 'Codex' or bool(not j.get('web') and checks.shield())


def rule() -> str:
    return (
        ' Komut çalıştırabilirsin: testleri, tür denetimini, kod kurallarını ve küçük deneme betiklerini çalıştır, hatayı kendin görüp düzelt. '
        'Kurulu paketler hazırdır (npm test, npx tsc gibi). Komutlar korumalı alanda çalışır: yalnızca bu klasöre yazabilir, internete çıkamaz, paket kuramaz. '
        'Sürekli açık kalan sunucu veya izleme komutu başlatma. Bir şeyi denemediysen denedim deme; çalıştırdıysan sonucu gerçek çıktıya göre yaz.'
    )


def lab(room: Path) -> Path:
    """Yalnızca okuyan adım komutlarını ayrı kopyada çalıştırır, onaya giden dosyalara dokunamaz."""
    spot = room.parent / ('deneme-' + secrets.token_hex(4))
    shutil.copytree(room, spot, ignore=lambda d, names: [x for x in names if platform_runtime.is_link_or_junction(Path(d) / x)])
    return spot


def shown(text: str) -> str:
    text = re.sub(r'\x1b\[[0-9;?]*[A-Za-z]', '', text).strip()
    return text if len(text) <= SHOW else text[:SHOW // 3] + '\n… [ortası atlandı] …\n' + text[-SHOW * 2 // 3:]


def run(x: dict, command: str) -> tuple[str, bool]:
    """Komutu korumalı alanda çalıştırır: (ajanın göreceği metin, başarılı mı)."""
    command = command.strip()
    if not command or len(command) > 8000:
        return 'Komut boş veya çok uzun', False
    guard = checks.shield() if sealed() else []
    if not guard:
        return 'Korumalı alan yok, komut çalıştırılmadı', False
    if platform_runtime.IS_WIN:
        text = '$ProgressPreference="SilentlyContinue";[Console]::OutputEncoding=[Text.Encoding]::UTF8\n' + command + \
               '\n$tamam=$?; if($null -ne $LASTEXITCODE){exit $LASTEXITCODE}; if(-not $tamam){exit 1}'
        cmd = ['powershell', '-NoProfile', '-NonInteractive', '-OutputFormat', 'Text', '-ExecutionPolicy', 'Bypass', '-EncodedCommand', base64.b64encode(text.encode('utf-16-le')).decode('ascii')]
    else:
        cmd = ['/bin/sh', '-c', command]
    x['spot']['doing'] = 'Çalıştırıyor: ' + ' '.join(command.split())[:80]
    step = trail(x['spot'], 'komut', command)
    step['code'] = None
    began = time.monotonic()
    p = rounds.start([*guard, *cmd], env=platform_runtime.isolated_cli_env({'CI': '1', 'FORCE_COLOR': '0'}), cwd=x['room'], stdin=subprocess.DEVNULL,
                     stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding='utf8', errors='replace')
    rounds.track(x['job'], p)
    late = False
    try:
        with checks.reading():
            try:
                out, _ = p.communicate(timeout=LIMIT)
            except subprocess.TimeoutExpired:
                late = True
                platform_runtime.kill_contained(p)
                try:
                    out, _ = p.communicate(timeout=5)
                except (subprocess.TimeoutExpired, ValueError):
                    out = ''
    finally:
        rounds.untrack(x['job'], p)
        platform_runtime.release_contained(p)
        x['spot']['doing'] = ''
    code = step['code'] = 'süre doldu' if late else p.returncode
    x['ran'].append(dict(cmd=command[:300], code=code, seconds=round(time.monotonic() - began, 1)))
    head = (f'{LIMIT} saniyede bitmedi, durduruldu. Aynı komutu olduğu gibi yineleme. Test komutuysa çıktıda sonucu görünmeyen dosyayı tek başına çalıştırıp takılan yeri bul; '
            'geçen satırlar tüm testlerin geçtiği anlamına gelmez.') if late else f'Çıkış kodu: {p.returncode}'
    return head + '\n' + (shown(out) or '(çıktı yok)'), code == 0


@contextlib.contextmanager
def opened(job: str, room: Path, spot: dict, ran: list):
    """İş boyunca geçerli, tahmin edilemeyen adres."""
    token = secrets.token_urlsafe(32)
    rooms[token] = dict(job=job, room=str(room), spot=spot, ran=ran)
    import studio
    try:
        yield {'mcpServers': {'panel': {'type': 'http', 'url': f'http://127.0.0.1:{studio.PORT}/mcp', 'headers': {'Authorization': 'Bearer ' + token}}}}
    finally:
        rooms.pop(token, None)


def owner(header: str) -> dict | None:
    return rooms.get(header.removeprefix('Bearer ')) if header.startswith('Bearer ') else None


def reply(x: dict, msg: dict) -> dict | None:
    """Tek MCP iletisinin yanıtı; bildirimlere yanıt verilmez."""
    if 'id' not in msg:
        return None
    say = lambda **k: dict(jsonrpc='2.0', id=msg['id'], **k)
    kind, args = msg.get('method'), msg.get('params') or {}
    if kind == 'initialize':
        return say(result=dict(protocolVersion=str(args.get('protocolVersion') or '2025-06-18'), capabilities=dict(tools={}), serverInfo=dict(name='panel', version='1')))
    if kind == 'ping':
        return say(result={})
    if kind == 'tools/list':
        shell = 'Windows PowerShell' if platform_runtime.IS_WIN else 'sh'
        return say(result=dict(tools=[dict(
            name='komut', description=f'Çalışma klasöründe {shell} komutu çalıştırır, çıkış kodunu ve çıktıyı döndürür. Yalnızca bu klasöre yazılabilir, internet yoktur, en çok {LIMIT} saniye sürer.',
            inputSchema=dict(type='object', properties=dict(command=dict(type='string', description='Çalıştırılacak komut')), required=['command']),
        )]))
    if kind == 'tools/call':
        if args.get('name') != 'komut':
            return say(error=dict(code=-32602, message='Bilinmeyen araç'))
        try:
            text, good = run(x, str((args.get('arguments') or {}).get('command') or ''))
        except (OSError, ValueError, rounds.CallError, subprocess.SubprocessError) as err:
            text, good = 'Komut başlatılamadı: ' + (str(err)[:200] or type(err).__name__), False
        return say(result=dict(content=[dict(type='text', text=text)], isError=not good))
    return say(error=dict(code=-32601, message='Desteklenmiyor'))


def answer(page, x: dict) -> None:
    """Panelin HTTP ucu. Uzun komutta bağlantı düşmesin diye beklerken boş satır yollanır."""
    size = int(page.headers.get('Content-Length') or '0')
    if not 0 < size <= 200_000:
        return page.send_error(413)
    try:
        msg = json.loads(page.rfile.read(size))
    except ValueError:
        return page.send_error(400)
    if not isinstance(msg, dict):
        return page.send_error(400)
    if msg.get('method') != 'tools/call':
        got = reply(x, msg)
        return page.send(json.dumps(got, ensure_ascii=False).encode('utf8') if got else b'', status_code=200 if got else 202)
    out = []
    t = threading.Thread(target=lambda: out.append(reply(x, msg)), daemon=True)
    t.start()
    page.send_response(200)
    page.send_header('Content-Type', 'text/event-stream; charset=utf-8')
    page.send_header('Cache-Control', 'no-store')
    page.end_headers()
    while t.is_alive():
        t.join(10)
        if t.is_alive():
            page.wfile.write(b': bekleniyor\n\n')
            page.wfile.flush()
    page.wfile.write(b'event: message\ndata: ' + json.dumps(out[0] if out else dict(jsonrpc='2.0', id=msg.get('id'), error=dict(code=-32603, message='Komut yarıda kaldı')), ensure_ascii=False).encode('utf8') + b'\n\n')


def allow(p: str, level: str) -> str:
    if level not in ACCESS:
        raise ValueError('Bilinmeyen yetki')
    if level == 'komut' and not sealed():
        raise ValueError(OPEN_NET)
    config.set_project_access(p, level)
    record('Kullanıcı', 'Kontrol', f'{p} projesinde ajan yetkisi: {ACCESS[level]}')
    return level
