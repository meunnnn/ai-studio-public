"""Çoklu sağlayıcı sözleşmesi: Claude, Codex (GPT) ve Gemini için Yerel CLI ve Doğrudan HTTPS SSE API adaptörleri.
Sıfır harici Python paketi kullanır (yalnızca standart kütüphane urllib.request + codecs UTF-8 artımlı çözücü).
Ortak hata kodları: AUTH, QUOTA, TIMEOUT, NETWORK, CANCELLED, CONFIG."""
from __future__ import annotations
import base64, codecs, contextlib, http.client, json, mimetypes, re, socket, subprocess, sys, threading, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path
from typing import Callable
import config, platform_runtime

API_BASE = {
    'Claude': 'https://api.anthropic.com/v1',
    'Codex': 'https://api.openai.com/v1',
    'Gemini': 'https://generativelanguage.googleapis.com/v1beta',
}
ERROR_CODES = ('AUTH', 'QUOTA', 'TIMEOUT', 'NETWORK', 'CANCELLED', 'CONFIG')


class ProviderError(ValueError):
    """Standartlaştırılmış sağlayıcı hatası."""
    def __init__(self, code: str, message: str, agent: str = ''):
        code = code if code in ERROR_CODES else 'NETWORK'
        super().__init__(message)
        self.code = code
        self.agent = agent


def capabilities(agent: str) -> dict:
    """Ajanın seçili bağlantı moduna göre yetenek sözleşmesi."""
    cfg = config.load()
    p = cfg['providers'].get(agent) or {'mode': 'cli'}
    is_cli = p.get('mode') == 'cli'
    return {
        'chat': True,
        'file_proposal': True,
        'workspace_tools': is_cli,
        'paid_api': not is_cli,
    }


def classify_http_error(agent: str, status: int, body: str) -> ProviderError:
    low = (body or '').lower()
    snippet = ' '.join((body or '').split())[:180]
    if status in (401, 403) or 'invalid x-api-key' in low or 'api_key_invalid' in low or 'incorrect api key' in low:
        return ProviderError('AUTH', f'{agent} API anahtarı geçersiz veya yetkisiz (HTTP {status}).', agent)
    if status in (402, 429) or 'insufficient_quota' in low or 'credit balance' in low:
        return ProviderError('QUOTA', f'{agent} API kota, bakiye veya hız sınırına ulaştı (HTTP {status}).', agent)
    if status == 404:
        return ProviderError('CONFIG', f'{agent} API bu model adını tanımıyor (HTTP 404). LLM Bağla ekranından model adını düzeltin.', agent)
    if status == 400:
        return ProviderError('CONFIG', f'{agent} API isteği kabul etmedi (HTTP 400): {snippet}', agent)
    return ProviderError('NETWORK', f'{agent} API yanıt hatası (HTTP {status}): {snippet}', agent)


def _iter_sse_lines(resp, cancel_check: Callable[[], bool] | None = None):
    """Parçalanmış çok baytlı UTF-8 (Türkçe karakterler dahil) akışını bozmadan SSE satırlarını okur."""
    decoder = codecs.getincrementaldecoder('utf-8')('replace')
    # read(n) n bayt birikene kadar bekler ve canlı akışı geciktirir; read1 geleni hemen verir.
    read = getattr(resp, 'read1', resp.read)
    buf = ''
    while True:
        if cancel_check and not cancel_check():
            raise ProviderError('CANCELLED', 'İstek kullanıcı tarafından durduruldu.')
        chunk = read(16384)
        if not chunk:
            buf += decoder.decode(b'', final=True)
            if buf:
                for line in buf.splitlines():
                    yield line
            break
        buf += decoder.decode(chunk, final=False)
        while '\n' in buf:
            line, buf = buf.split('\n', 1)
            yield line.rstrip('\r')


@contextlib.contextmanager
def _watched(resp, timeout: float, cancel_check: Callable[[], bool] | None):
    """Sunucu sessiz kalsa bile durdurma isteğini ve toplam süre sınırını uygular: soketi kapatıp okumayı uyandırır."""
    done, why = threading.Event(), []
    sock = getattr(getattr(getattr(resp, 'fp', None), 'raw', None), '_sock', None)
    end = time.monotonic() + timeout

    def watch():
        while not done.wait(0.3):
            if cancel_check and not cancel_check():
                why.append('CANCELLED')
            elif time.monotonic() > end:
                why.append('TIMEOUT')
            else:
                continue
            with contextlib.suppress(OSError, AttributeError):
                sock.shutdown(socket.SHUT_RDWR)
            return

    threading.Thread(target=watch, daemon=True).start()
    try:
        yield why
    finally:
        done.set()


def _image_payloads(image_paths: list[Path]) -> list[tuple[str, str]]:
    """[(mime_type, base64_data)] üretir."""
    out = []
    for p in image_paths:
        if not p.is_file():
            continue
        mime = mimetypes.guess_type(p.name)[0] or 'image/png'
        b64 = base64.b64encode(p.read_bytes()).decode('ascii')
        out.append((mime, b64))
    return out


def stream_api(
    agent: str,
    prompt: str,
    *,
    model: str = '',
    images: list[Path] | None = None,
    timeout: int = 240,
    on_delta: Callable[[str], None] | None = None,
    cancel_check: Callable[[], bool] | None = None,
) -> tuple[str, str]:
    """Claude, Codex (OpenAI) veya Gemini HTTPS API üzerinden canlı SSE akışıyla yanıt üretir.
    (tam_yanıt, kullanılan_model) döndürür."""
    key = config.get_api_key(agent)
    if not key:
        raise ProviderError('AUTH', f'{agent} API anahtarı kayıtlı değil. LLM Bağla ekranından ekleyin.', agent)
    chosen_model = (model or '').strip() or config.DEFAULT_MODELS[agent]['api']
    imgs = _image_payloads(images or [])

    if agent == 'Claude':
        url = API_BASE[agent] + '/messages'
        content = [
            {'type': 'image', 'source': {'type': 'base64', 'media_type': m, 'data': d}}
            for m, d in imgs
        ] + [{'type': 'text', 'text': prompt}]
        payload = {
            'model': chosen_model,
            'max_tokens': 32000,
            'stream': True,
            'messages': [{'role': 'user', 'content': content}],
        }
        headers = {
            'Content-Type': 'application/json',
            'Accept': 'text/event-stream',
            'x-api-key': key,
            'anthropic-version': '2023-06-01',
        }
    elif agent == 'Codex':
        url = API_BASE[agent] + '/chat/completions'
        if imgs:
            user_content: str | list = [
                {'type': 'image_url', 'image_url': {'url': f'data:{m};base64,{d}'}}
                for m, d in imgs
            ] + [{'type': 'text', 'text': prompt}]
        else:
            user_content = prompt
        payload = {
            'model': chosen_model,
            'stream': True,
            'messages': [{'role': 'user', 'content': user_content}],
        }
        headers = {
            'Content-Type': 'application/json',
            'Accept': 'text/event-stream',
            'Authorization': f'Bearer {key}',
        }
    elif agent == 'Gemini':
        url = f"{API_BASE[agent]}/models/{urllib.parse.quote(chosen_model.removeprefix('models/'))}:streamGenerateContent?alt=sse"
        parts = [{'inline_data': {'mime_type': m, 'data': d}} for m, d in imgs] + [{'text': prompt}]
        payload = {
            'contents': [{'role': 'user', 'parts': parts}],
        }
        headers = {
            'Content-Type': 'application/json',
            'Accept': 'text/event-stream',
            'x-goog-api-key': key,  # Anahtar URL sorgusuna konulmaz, günlüklerde sızmaz
        }
    else:
        raise ProviderError('CONFIG', f'Bilinmeyen API sağlayıcısı: {agent}', agent)

    req = urllib.request.Request(url, data=json.dumps(payload).encode('utf8'), headers=headers, method='POST')
    collected: list[str] = []
    stopped: list[str] = []
    ending = ''
    try:
        with _open(req, timeout) as resp, _watched(resp, timeout, cancel_check) as stopped:
            for line in _iter_sse_lines(resp, cancel_check):
                if not line.startswith('data:'):
                    continue
                raw_data = line[5:].strip()
                if not raw_data or raw_data == '[DONE]':
                    continue
                try:
                    event = json.loads(raw_data)
                except ValueError:
                    continue
                ending = _ending(agent, event) or ending
                piece = _extract_sse_text(agent, event)
                if piece:
                    collected.append(piece)
                    if on_delta:
                        on_delta(piece)
    except urllib.error.HTTPError as err:
        body = ''
        try:
            with err:
                body = err.read().decode('utf8', 'replace')
        except (OSError, http.client.HTTPException):
            pass
        raise classify_http_error(agent, err.code, body) from None
    except (OSError, http.client.HTTPException, ValueError) as err:
        if isinstance(err, ProviderError):
            raise
        _raise_stopped(agent, stopped, timeout)
        reason = getattr(err, 'reason', err)
        if isinstance(reason, TimeoutError):
            raise ProviderError('TIMEOUT', f'{agent} API {timeout} saniyede yanıt vermedi.', agent) from None
        raise ProviderError('NETWORK', f'{agent} ağ bağlantısı kurulamadı veya yarıda kesildi: {str(reason)[:120]}', agent) from None
    _raise_stopped(agent, stopped, timeout)

    if ending == 'kesildi':
        raise ProviderError('CONFIG', f'{agent} yanıtı en uzun çıktı sınırına ulaşıp yarıda kaldı. İşi daha küçük parçalara bölün.', agent)
    if ending == 'ret':
        raise ProviderError('CONFIG', f'{agent} güvenlik politikası nedeniyle bu isteği yanıtlamadı.', agent)
    if not ending:
        raise ProviderError('NETWORK', f'{agent} API akışı tamamlanmadan kesildi.', agent)
    answer = ''.join(collected).strip()
    if not answer:
        raise ProviderError('NETWORK', f'{agent} API boş yanıt döndürdü.', agent)
    return answer, chosen_model


def _open(req: urllib.request.Request, timeout: float):
    secure = req.full_url.startswith('https:')
    return urllib.request.urlopen(req, timeout=timeout, context=platform_runtime.tls_context() if secure else None)


def _raise_stopped(agent: str, stopped: list[str], timeout: float) -> None:
    if 'CANCELLED' in stopped:
        raise ProviderError('CANCELLED', 'İstek kullanıcı tarafından durduruldu.', agent)
    if 'TIMEOUT' in stopped:
        raise ProviderError('TIMEOUT', f'{agent} API {timeout} saniyede yanıtını tamamlamadı.', agent)


def _ending(agent: str, event: dict) -> str:
    """Akışın nasıl bittiği: 'tamam', 'kesildi' (çıktı sınırı), 'ret' (güvenlik) veya henüz bitmediyse ''."""
    if not isinstance(event, dict):
        return ''
    if agent == 'Claude':
        reason = (event.get('delta') or {}).get('stop_reason') if event.get('type') == 'message_delta' else ''
    elif agent == 'Codex':
        choices = event.get('choices') or [{}]
        reason = choices[0].get('finish_reason') if isinstance(choices[0], dict) else ''
    else:
        cands = event.get('candidates') or [{}]
        reason = cands[0].get('finishReason') if isinstance(cands[0], dict) else ''
        reason = reason or (event.get('promptFeedback') or {}).get('blockReason')
    if not reason:
        return ''
    if reason in ('max_tokens', 'model_context_window_exceeded', 'length', 'MAX_TOKENS'):
        return 'kesildi'
    if reason in ('end_turn', 'stop_sequence', 'stop', 'STOP'):
        return 'tamam'
    return 'ret' if reason in ('refusal', 'content_filter') or agent == 'Gemini' else 'tamam'


def _stream_error(agent: str, error) -> ProviderError:
    error = error if isinstance(error, dict) else {'message': str(error)}
    kind = ' '.join(str(error.get(k) or '') for k in ('type', 'code', 'status')).lower()
    code = 'QUOTA' if re.search('rate_limit|quota|429|exhausted', kind) else 'AUTH' if re.search('authentication|permission|40[13]', kind) else 'NETWORK'
    return ProviderError(code, f"{agent} akış hatası: {str(error.get('message') or kind)[:200]}", agent)


def _extract_sse_text(agent: str, event: dict) -> str:
    if not isinstance(event, dict):
        return ''
    if event.get('error'):
        raise _stream_error(agent, event['error'])
    if agent == 'Claude':
        if event.get('type') == 'content_block_delta':
            delta = event.get('delta') or {}
            if delta.get('type') == 'text_delta':
                return str(delta.get('text') or '')
    elif agent == 'Codex':
        choices = event.get('choices') or []
        if choices and isinstance(choices[0], dict):
            delta = choices[0].get('delta') or {}
            return str(delta.get('content') or '')
    elif agent == 'Gemini':
        cands = event.get('candidates') or []
        if cands and isinstance(cands[0], dict):
            parts = ((cands[0].get('content') or {}).get('parts')) or []
            return ''.join(str(p.get('text') or '') for p in parts if isinstance(p, dict) and not p.get('thought'))
    return ''


# ---- Ücretsiz / Salt-Okunur Bağlantı ve Kimlik Doğrulama Testi ----
def test_connection(agent: str, *, mode: str | None = None, model: str | None = None,
                    cli_path: str | None = None, api_key: str | None = None) -> dict:
    """Seçili modda (CLI veya API) jeton harcamadan kimlik ve erişim doğrulaması yapar.
    Formdaki değerler verilirse onlar denenir; hiçbir şey kaydedilmez."""
    if agent not in config.ALL_AGENTS:
        return {'ok': False, 'code': 'CONFIG', 'detail': 'Bilinmeyen sağlayıcı'}
    cfg = config.load()
    p = cfg['providers'][agent]
    mode = mode if mode in ('cli', 'api') else p['mode']
    try:
        wanted = config.checked_model(p['model'] if model is None else model)
    except ValueError as err:
        return {'ok': False, 'mode': mode, 'code': 'CONFIG', 'detail': str(err)}

    if mode == 'cli':
        binary = platform_runtime.find_cli(agent, str(p.get('cli_path', '') if cli_path is None else cli_path).strip())
        if not binary:
            return {
                'ok': False,
                'mode': 'cli',
                'code': 'CONFIG',
                'detail': f"{'Antigravity CLI (agy)' if agent == 'Gemini' else agent + ' CLI'} bu bilgisayarda bulunamadı. Kurun veya API Anahtarı moduna geçin.",
            }
        ver = platform_runtime.probe_cli_version(binary)
        auth_detail = _probe_cli_auth(agent, binary)
        if not auth_detail['ok']:
            return {**auth_detail, 'mode': 'cli', 'binary': binary, 'version': ver}
        return {
            'ok': True,
            'mode': 'cli',
            'code': 'OK',
            'binary': binary,
            'version': ver,
            'detail': auth_detail['detail'],
            'models': auth_detail.get('models', []),
        }

    # API modu: 0-token model listesi uç noktasıyla kimlik doğrulaması
    key = (api_key or '').strip()
    key = config.get_api_key(agent) if key in ('', '__KEEP__') else key
    if key and not re.fullmatch(r'[\x21-\x7e]{1,400}', key):
        return {'ok': False, 'mode': 'api', 'code': 'AUTH', 'detail': 'API anahtarında geçersiz karakter var. Yeniden kopyalayın.'}
    if not key:
        return {'ok': False, 'mode': 'api', 'code': 'AUTH', 'detail': 'API anahtarı girilmemiş.'}

    if agent == 'Claude':
        url = API_BASE[agent] + '/models?limit=1000'
        headers = {'x-api-key': key, 'anthropic-version': '2023-06-01'}
    elif agent == 'Codex':
        url = API_BASE[agent] + '/models'
        headers = {'Authorization': f'Bearer {key}'}
    else:
        url = API_BASE[agent] + '/models?pageSize=1000'
        headers = {'x-goog-api-key': key}

    req = urllib.request.Request(url, headers=headers, method='GET')
    try:
        with _open(req, 12) as resp:
            found = json.loads(resp.read())
        models = _model_names(agent, found)
        wanted = wanted or config.DEFAULT_MODELS[agent]['api']
        detail = f'{agent} API bağlantısı doğrulandı (anahtar: {config.mask_key(key)}).'
        # Takma adlar listede görünmeyebilir; bu yüzden engel değil, uyarı.
        if models and wanted.removeprefix('models/') not in models:
            detail += f' Uyarı: {wanted} hesabının model listesinde görünmüyor, listeden seçmen gerekebilir.'
        return {'ok': True, 'mode': 'api', 'code': 'OK', 'detail': detail, 'models': models}
    except urllib.error.HTTPError as err:
        body = ''
        try:
            with err:
                body = err.read().decode('utf8', 'replace')
        except (OSError, http.client.HTTPException):
            pass
        pe = classify_http_error(agent, err.code, body)
        return {'ok': False, 'mode': 'api', 'code': pe.code, 'detail': str(pe)}
    except ValueError:
        return {'ok': False, 'mode': 'api', 'code': 'NETWORK', 'detail': 'Beklenmeyen yanıt. Ağdaki bir vekil sunucu araya giriyor olabilir.'}
    except (OSError, http.client.HTTPException) as err:
        reason = getattr(err, 'reason', err)
        if isinstance(reason, TimeoutError):
            return {'ok': False, 'mode': 'api', 'code': 'TIMEOUT', 'detail': 'API sunucusu zamanında yanıt vermedi.'}
        return {'ok': False, 'mode': 'api', 'code': 'NETWORK', 'detail': f'Ağ hatası: {str(reason)[:160]}'}


def _model_names(agent: str, found) -> list[str]:
    """Sağlayıcının model listesinden sohbette kullanılabilecek adları seçer."""
    items = found.get('models' if agent == 'Gemini' else 'data') if isinstance(found, dict) else None
    names = []
    for m in items if isinstance(items, list) else []:
        if not isinstance(m, dict):
            continue
        if agent == 'Gemini' and 'generateContent' not in (m.get('supportedGenerationMethods') or ['generateContent']):
            continue
        name = str(m.get('name' if agent == 'Gemini' else 'id') or '').removeprefix('models/')
        if name and not (agent == 'Codex' and re.search('embed|whisper|tts|image|audio|realtime|moderation|transcribe|sora', name)):
            names.append(name)
    return sorted(set(names))[:200]


def _probe_cli_auth(agent: str, binary: str) -> dict:
    env = platform_runtime.isolated_cli_env()
    try:
        if agent == 'Claude':
            r = subprocess.run([binary, 'auth', 'status'], stdin=subprocess.DEVNULL,
                               capture_output=True, encoding='utf8', errors='replace', timeout=12, env=env)
            try:
                data = json.loads(r.stdout.strip() or '{}')
                if data.get('loggedIn'):
                    sub = data.get('subscriptionType') or data.get('authMethod') or 'aktif'
                    return {'ok': True, 'code': 'OK', 'detail': f'Claude CLI oturumu açık ({sub}).'}
            except ValueError:
                if r.returncode == 0 and 'logged' in (r.stdout + r.stderr).lower():
                    return {'ok': True, 'code': 'OK', 'detail': 'Claude CLI oturumu açık.'}
            return {'ok': False, 'code': 'AUTH', 'detail': 'Claude CLI oturumu kapalı. Terminalde `claude auth login` çalıştırın.'}

        if agent == 'Codex':
            r = subprocess.run([binary, 'login', 'status'], stdin=subprocess.DEVNULL,
                               capture_output=True, encoding='utf8', errors='replace', timeout=12, env=env)
            combined = (r.stdout + ' ' + r.stderr).strip()
            if r.returncode == 0 and 'not logged in' not in combined.lower():
                return {'ok': True, 'code': 'OK', 'detail': 'Codex CLI oturumu açık.'}
            return {'ok': False, 'code': 'AUTH', 'detail': 'Codex CLI oturumu kapalı. Terminalde `codex login` çalıştırın.'}

        if agent == 'Gemini':
            ver = platform_runtime.probe_cli_version(binary)
            if not ver:
                return {'ok': False, 'code': 'CONFIG', 'detail': 'Gemini CLI çalıştırılamadı.'}
            if platform_runtime.is_agy(binary):
                r = subprocess.run([binary, 'models'], stdin=subprocess.DEVNULL,
                                   capture_output=True, encoding='utf8', errors='replace', timeout=30, env=env)
                models = [m for m in (line.split('\t')[0].strip() for line in r.stdout.splitlines()) if re.fullmatch(r'[a-z][\w.-]*[\d-][\w.-]*', m)]
                if r.returncode == 0 and models:
                    return {'ok': True, 'code': 'OK', 'detail': f'Antigravity CLI oturumu açık ({ver}).', 'models': models}
                return {'ok': False, 'code': 'AUTH', 'detail': 'Antigravity CLI oturumu kapalı görünüyor. Terminalde `agy login` çalıştırın.'}
            return {'ok': True, 'code': 'OK', 'detail': f'Eski Gemini CLI bulundu ({ver}). Bu araç kişisel Google hesaplarında artık çalışmıyor; Antigravity CLI (agy) kurmanız önerilir.'}
    except subprocess.TimeoutExpired:
        return {'ok': False, 'code': 'TIMEOUT', 'detail': f'{agent} CLI durum kontrolü zaman aşımına uğradı.'}
    except OSError as err:
        return {'ok': False, 'code': 'CONFIG', 'detail': f'{agent} CLI başlatılamadı: {err}'}
    return {'ok': False, 'code': 'CONFIG', 'detail': 'CLI durumu okunamadı.'}


PROMPT_STEPS = {
    'Claude': ('Claude', '`claude` CLI kurulu ve oturumum açıksa bana bildir. Oturum kapalıysa `claude auth login` adımını kendim tamamlamam için yol göster.'),
    'Codex': ('Codex / GPT', '`codex login status` ile CLI oturumumu kontrol et. Giriş yapılmamışsa `codex login` adımını kendim tamamlamam için yol göster.'),
    'Gemini': ('Gemini', '`agy` (Antigravity CLI) kuruluysa `agy models` ile oturumumu kontrol et. Oturum kapalıysa `agy login` adımını kendim tamamlamam için yol göster.'),
}


def setup_prompts(repo_root: Path | None = None, port: int = 8765) -> dict[str, str]:
    """Her LLM için kullanıcının tek tıkla kopyalayıp kendi ajanına yapıştırabileceği güvenli kurulum promptları."""
    folder = str(repo_root) if repo_root else '<KLASÖR_YOLU>'
    py = 'python' if repo_root and platform_runtime.IS_WIN else 'python3'
    note = '' if repo_root else " (Windows'ta `python3` yerine `python`)"
    at = '' if port == 8765 else f' --port {port}'
    panel = f'http://127.0.0.1:{port}/#kurulum'
    if repo_root and getattr(sys, 'frozen', False):  # İndirilen uygulamada kaynak klasörü ve studio.py yoktur
        return {
            agent: (
                f'Bilgisayarımda AI Studio uygulaması açık. Seni ({label}) ona bağlamak istiyorum.\n'
                'Güvenlik kuralları: Sohbette benden API anahtarı veya parola isteme, uzaktan betik indirme ve onayım olmadan dosya değiştirme.\n'
                'Lütfen sırayla şunları yap:\n'
                f'1. {step}\n'
                f'2. API anahtarı kullanacaksam onu sohbete değil yalnızca AI Studio\'nun "LLM Bağla" ekranına girmemi söyle.\n'
                f'3. "LLM Bağla" ekranında {agent} kartında "Test Et" ve "Bağla ve Etkinleştir" düğmelerine basmam için yol göster, sonra durumu kısaca özetle.'
            )
            for agent, (label, step) in PROMPT_STEPS.items()
        }
    return {
        agent: (
            f'Bilgisayarımdaki yerel AI Studio paneline ("{folder}") seni ({label}) bağlamak istiyorum.\n'
            'Güvenlik kuralları: Sohbette benden API anahtarı veya parola isteme, uzaktan betik indirme ve onayım olmadan dosya değiştirme.\n'
            'Lütfen sırayla şunları yap:\n'
            f'1. "{folder}" klasöründe `{py} studio.py --doctor --json{at}` komutunu{note} çalıştırıp Python, işletim sistemi ve CLI durumunu oku.\n'
            f'2. {step} API anahtarı kullanacaksam onu sohbete değil yalnızca {panel} ekranına girmemi söyle.\n'
            f'3. Teşhiste sunucu kapalı görünüyorsa aynı klasörde `{py} studio.py --open{at}` ile paneli başlat.\n'
            f'4. {panel} ekranında {agent} kartında "Test Et" ve "Bağla ve Etkinleştir" düğmelerine basmam için bana yol göster, sonra durumu kısaca özetle.'
        )
        for agent, (label, step) in PROMPT_STEPS.items()
    }
