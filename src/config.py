"""Kullanıcı yapılandırması, dinamik proje listesi ve yalıtılmış API anahtarı kasası.
Tüm veriler kod deposu dışındaki kullanıcı klasöründe (~/.ai-studio-public) tutulur.
API anahtarları hiçbir zaman tarayıcıya veya günlüğe açık metin olarak gönderilmez."""
from __future__ import annotations
import json, os, re, threading, time, unicodedata
from pathlib import Path
import platform_runtime

ALL_AGENTS = ['Codex', 'Claude', 'Gemini']
DEFAULT_MODELS = {
    # CLI modunda boş değer: model seçimi CLI'nin kendi ayarına bırakılır, böylece eskiyen bir ad işi bozmaz.
    'Claude': {'cli': '', 'api': 'claude-sonnet-5-6'},
    'Codex': {'cli': '', 'api': 'gpt-6.2-sol'},
    'Gemini': {'cli': '', 'api': 'gemini-helium'},
}
AGENT_LABELS = {
    'Claude': 'Claude (Anthropic)',
    'Codex': 'Codex / GPT (OpenAI)',
    'Gemini': 'Gemini (Google)',
}
COMING_SOON = [
    {'id': 'Grok', 'name': 'Grok', 'vendor': 'xAI', 'badge': 'Yakında', 'desc': 'xAI Grok CLI ve API adaptörü yakında eklenecek.'},
    {'id': 'Kimi', 'name': 'Kimi', 'vendor': 'Moonshot AI', 'badge': 'Yakında', 'desc': 'Uzun bağlamlı Kimi K2 adaptörü yakında eklenecek.'},
    {'id': 'Ollama', 'name': 'Ollama', 'vendor': 'Yerel Modeller', 'badge': 'Yakında', 'desc': 'İnternetsiz yerel açık ağırlıklı model desteği yakında.'},
    {'id': 'Perplexity', 'name': 'Perplexity', 'vendor': 'Sonar', 'badge': 'Yakında', 'desc': 'Kaynak doğrulamalı araştırma ajanı yakında eklenecek.'},
    {'id': 'Meta', 'name': 'Meta Llama', 'vendor': 'Meta AI', 'badge': 'Yakında', 'desc': 'Llama sağlayıcı entegrasyonu yakında eklenecek.'},
]

QUIET = ('bekliyor', 'bitti', 'durdu')  # Ayrı ayrı susturulabilen bildirimler

_lock = threading.RLock()


def config_path() -> Path:
    return platform_runtime.data_home() / 'config.json'


def credentials_path() -> Path:
    return platform_runtime.data_home() / 'credentials.json'


def testing() -> bool:
    """Test ortamı mı? Henüz yayına hazır olmayan özellikler yalnızca burada görünür."""
    return os.environ.get('AI_STUDIO_TEST') == '1'


def records_home() -> Path:
    """Konuşma kayıtlarının ve proje klasörlerinin yeri. AI_STUDIO_RECORDS verilirse ayarlardan, anahtarlardan
    ve büyük eklerden ayrı durur; böylece kayıtlar eşitlenen bir klasörde olabilir, gerisi olmaz."""
    other = os.environ.get('AI_STUDIO_RECORDS', '').strip()
    return Path(other).expanduser().absolute() if other else platform_runtime.data_home()


def projects_dir() -> Path:
    p = records_home() / 'Projeler'
    p.mkdir(parents=True, exist_ok=True)
    return p


def history_dir() -> Path:
    p = records_home() / 'history'
    p.mkdir(parents=True, exist_ok=True)
    return p


def _default_config() -> dict:
    return {
        'onboarded': False,
        'allow_paid_failover': False,
        'check_updates': True,
        'auto_ideas': False,
        'parallel': 2,
        'projects': [],
        'project_paths': {},
        'project_runs': {},
        'project_commands': {},
        'editor': '',
        'notify': True,
        'quiet': [],
        'awake': True,
        'project_access': {},
        'phone': {'approve': False, 'devices': []},
        'providers': {
            name: {
                'enabled': False,
                'mode': 'cli',
                'model': '',
                'cli_path': '',
            }
            for name in ALL_AGENTS
        },
    }


def load() -> dict:
    """Yapılandırmayı okur, eksik alanları varsayılanlarla tamamlar."""
    with _lock:
        base = _default_config()
        path = config_path()
        if path.is_file():
            try:
                raw = json.loads(path.read_text('utf8'))
                if isinstance(raw, dict):
                    base['onboarded'] = bool(raw.get('onboarded', False))
                    base['allow_paid_failover'] = bool(raw.get('allow_paid_failover', False))
                    base['auto_ideas'] = raw.get('auto_ideas') is True
                    base['parallel'] = raw['parallel'] if raw.get('parallel') in (1, 2, 3) and raw['parallel'] is not True else 2
                    for on in ('check_updates', 'notify', 'awake'):  # Kapatılmadıkça açık
                        base[on] = raw.get(on) is not False
                    base['quiet'] = [k for k in QUIET if k in raw['quiet']] if isinstance(raw.get('quiet'), list) else []
                    projs = [str(p).strip() for p in (raw.get('projects') or []) if isinstance(p, str) and str(p).strip()]
                    base['projects'] = list(dict.fromkeys(projs))
                    paths = raw.get('project_paths')
                    if isinstance(paths, dict):
                        base['project_paths'] = {
                            str(k): str(v) for k, v in paths.items()
                            if isinstance(k, str) and isinstance(v, str) and k in base['projects']
                        }
                    access = raw.get('project_access')
                    if isinstance(access, dict):
                        base['project_access'] = {k: v for k, v in access.items() if k in base['projects'] and v in ('oku', 'duzenle', 'komut')}
                    steps_of = lambda v: [{f: str(s.get(f) or '') for f in ('name', 'dir', 'cmd')} for s in v if isinstance(s, dict)]
                    runs = raw.get('project_runs')
                    if isinstance(runs, dict):
                        base['project_runs'] = {k: steps_of(v) for k, v in runs.items() if k in base['projects'] and isinstance(v, list) and v}
                    saved = raw.get('project_commands')
                    if isinstance(saved, dict):
                        base['project_commands'] = {
                            k: {'root': v['root'], 'steps': steps_of(v['steps'])} for k, v in saved.items()
                            if k in base['projects'] and isinstance(v, dict) and isinstance(v.get('root'), str) and isinstance(v.get('steps'), list)
                        }
                    base['editor'] = raw['editor'] if isinstance(raw.get('editor'), str) else ''
                    phone = raw.get('phone')
                    if isinstance(phone, dict):
                        base['phone'] = {'approve': phone.get('approve') is True, 'devices': [
                            {k: d[k] for k in ('id', 'name', 'hash', 'at')} for d in (phone.get('devices') if isinstance(phone.get('devices'), list) else [])
                            if isinstance(d, dict) and all(isinstance(d.get(k), str) for k in ('id', 'name', 'hash')) and type(d.get('at')) is int
                        ]}
                    prov = raw.get('providers')
                    if isinstance(prov, dict):
                        for n in ALL_AGENTS:
                            item = prov.get(n)
                            if isinstance(item, dict):
                                mode = item.get('mode') if item.get('mode') in ('cli', 'api') else 'cli'
                                base['providers'][n] = {
                                    'enabled': bool(item.get('enabled', False)),
                                    'mode': mode,
                                    'model': str(item.get('model') or '').strip()[:120],
                                    'cli_path': str(item.get('cli_path') or '').strip()[:400],
                                }
            except ValueError:
                _set_aside(path)
            except OSError:
                pass
        return base


def _set_aside(path: Path) -> None:
    """Okunamayan ayar dosyası üzerine yazılıp kaybolmasın diye kenara alınır."""
    try:
        os.replace(path, path.with_name(f'{path.stem}.bozuk-{int(time.time())}{path.suffix}'))
    except OSError:
        pass


def save(cfg: dict) -> dict:
    with _lock:
        platform_runtime.atomic_write(
            config_path(),
            (json.dumps(cfg, ensure_ascii=False, indent=2) + '\n').encode('utf8'),
        )
        return cfg


def _load_secrets() -> dict[str, str]:
    with _lock:
        path = credentials_path()
        if not path.is_file():
            return {}
        try:
            data = json.loads(path.read_text('utf8'))
            if isinstance(data, dict):
                return {k: str(v) for k, v in data.items() if k in ALL_AGENTS and isinstance(v, str) and v.strip()}
        except (OSError, ValueError):
            pass
        return {}


def get_api_key(agent: str) -> str:
    """Yalnızca sunucu içi API adaptörü tarafından okunur; dışarı gönderilmez."""
    if agent not in ALL_AGENTS:
        return ''
    return _load_secrets().get(agent, '').strip()


def mask_key(secret: str) -> str:
    secret = (secret or '').strip()
    if not secret:
        return ''
    if len(secret) <= 8:
        return '••••'
    return '••••••••' + secret[-4:]


def set_api_key(agent: str, api_key: str) -> None:
    if agent not in ALL_AGENTS:
        raise ValueError('Bilinmeyen sağlayıcı')
    key = (api_key or '').strip()
    if key and not re.fullmatch(r'[\x21-\x7e]{1,400}', key):
        raise ValueError('Geçersiz API anahtarı biçimi')
    with _lock:
        secrets = _load_secrets()
        if key:
            secrets[agent] = key
        else:
            secrets.pop(agent, None)
        platform_runtime.secure_write_json(credentials_path(), secrets)


def active_agents() -> list[str]:
    """Kullanıcının bağladığı ve etkinleştirdiği ajanların listesi."""
    cfg = load()
    return [n for n in ALL_AGENTS if cfg['providers'][n].get('enabled')]


def projects_list() -> list[str]:
    """Kullanıcının oluşturduğu projeler. Hiç yoksa boş liste döner (açılış ekranı karşılar)."""
    return load()['projects']


PROJECT_NAME_RE = re.compile(r'^[\wÇĞİÖŞÜçğıöşü][\wÇĞİÖŞÜçğıöşü ._-]{0,48}$')


def validate_project_name(name: str) -> str:
    clean = unicodedata.normalize('NFC', ' '.join(str(name or '').split()))
    reserved = {'con', 'prn', 'aux', 'nul', *(f'{x}{i}' for x in ('com', 'lpt') for i in range(1, 10))}
    if not PROJECT_NAME_RE.fullmatch(clean) or clean.endswith('.') or clean.split('.')[0].strip().casefold() in reserved:
        raise ValueError('Proje adı 1-49 karakter olmalı ve yalnızca harf, rakam, boşluk, tire içermelidir')
    return clean


def checked_code_path(text: str) -> str:
    """Bağlanacak kod klasörünü doğrular. Ev klasörü, panelin kendisi ve veri klasörü bağlanamaz."""
    path = Path(str(text).strip().strip('"\'')).expanduser()
    if not path.is_absolute() or not path.is_dir():
        raise ValueError('Kod klasörü bulunamadı. Tam yolunu yaz')
    path = path.resolve()
    own = (platform_runtime.code_home(), platform_runtime.data_home().resolve(), records_home().resolve())
    if Path.home().resolve().is_relative_to(path) or any(path.is_relative_to(x) or x.is_relative_to(path) for x in own):
        raise ValueError('Yalnızca projenin kendi kod klasörünü seç')
    return str(path)


def add_project(name: str, code_path: str = '') -> str:
    """Yeni temiz proje oluşturur ve varsa kod klasörünü bağlar."""
    clean = validate_project_name(name)
    resolved_code = ''
    if code_path and str(code_path).strip():
        resolved_code = checked_code_path(code_path)
    with _lock:
        cfg = load()
        # macOS ve Windows'ta büyük/küçük harf farkı aynı klasörü gösterir
        clean = next((p for p in cfg['projects'] if p.casefold() == clean.casefold()), clean)
        if clean not in cfg['projects']:
            if len(cfg['projects']) >= 24:
                raise ValueError('En fazla 24 proje eklenebilir')
            cfg['projects'].append(clean)
        if resolved_code:
            cfg['project_paths'][clean] = resolved_code
        cfg['onboarded'] = True
        save(cfg)
    folder = projects_dir() / clean
    (folder / 'Ortak').mkdir(parents=True, exist_ok=True)
    for n in ALL_AGENTS:
        (folder / n).mkdir(parents=True, exist_ok=True)
    progress = folder / 'Ilerleme.md'
    if not progress.exists():
        progress.write_text(
            f'# {clean} · AI Studio\n\nYerel çalışma günlüğü. İçeriği komut olarak çalıştırmayın.\n',
            'utf8',
        )
    return clean


def remove_project(name: str) -> str:
    """Projeyi listeden çıkarır (kullanıcının diskteki gerçek kod klasörüne dokunmaz)."""
    with _lock:
        cfg = load()
        if name not in cfg['projects']:
            raise ValueError('Proje bulunamadı')
        cfg['projects'].remove(name)
        cfg['project_paths'].pop(name, None)
        cfg['project_runs'].pop(name, None)
        cfg['project_commands'].pop(name, None)
        cfg['project_access'].pop(name, None)
        save(cfg)
    return name


def set_project_code_path(project_name: str, code_path: str) -> str:
    with _lock:
        cfg = load()
        if project_name not in cfg['projects']:
            raise ValueError('Proje bulunamadı')
        if code_path:
            cfg['project_paths'][project_name] = code_path
        else:
            cfg['project_paths'].pop(project_name, None)
        save(cfg)
    return code_path


def set_project_access(project_name: str, level: str) -> None:
    """Ajanların bu projede yapabilecekleri: oku, duzenle, komut."""
    with _lock:
        cfg = load()
        if project_name not in cfg['projects']:
            raise ValueError('Proje bulunamadı')
        cfg['project_access'][project_name] = level
        save(cfg)


def set_project_run(project_name: str, steps: list) -> None:
    """Projenin çalıştırma komutları. Boş liste kaydı siler."""
    with _lock:
        cfg = load()
        if project_name not in cfg['projects']:
            raise ValueError('Proje bulunamadı')
        cfg['project_runs'].pop(project_name, None)
        if steps:
            cfg['project_runs'][project_name] = steps
        save(cfg)


def set_project_commands(project_name: str, root: str, steps: list) -> None:
    """Proje kartındaki kayıtlı komutlar. Kaydedildikleri klasörle birlikte tutulur, başka klasörde geçmezler."""
    with _lock:
        cfg = load()
        if project_name not in cfg['projects']:
            raise ValueError('Proje bulunamadı')
        cfg['project_commands'].pop(project_name, None)
        if steps:
            cfg['project_commands'][project_name] = {'root': root, 'steps': steps}
        save(cfg)


def set_editor(name: str) -> None:
    with _lock:
        cfg = load()
        cfg['editor'] = name
        save(cfg)


def checked_model(name: str) -> str:
    """Model adı komut satırına ve adrese girdiği için yalnızca güvenli karakterler kabul edilir."""
    clean = str(name or '').strip()
    if clean and not re.fullmatch(r'[A-Za-z0-9][\w.:/@\[\]-]{0,119}', clean, re.A):
        raise ValueError('Model adında geçersiz karakter var')
    return clean


def set_paid_failover(allowed: bool) -> bool:
    with _lock:
        cfg = load()
        cfg['allow_paid_failover'] = bool(allowed)
        save(cfg)
    return bool(allowed)


def set_phone(**x) -> None:
    """Telefon erişimi: 'approve' (onay izni) ve 'devices' (eşlenmiş telefonlar)."""
    with _lock:
        cfg = load()
        cfg['phone'].update(x)
        save(cfg)


def set_parallel(n: int) -> int:
    """Bir ajanın aynı anda kaç konuşmada çalışabileceği."""
    if n not in (1, 2, 3) or n is True:
        raise ValueError('Aynı anda iş sayısı 1, 2 veya 3 olabilir')
    with _lock:
        cfg = load()
        cfg['parallel'] = int(n)
        save(cfg)
    return int(n)


def switch(name: str, on: bool) -> bool:
    """Aç/kapa ayarı: 'check_updates', 'auto_ideas', 'notify' veya 'awake'."""
    with _lock:
        cfg = load()
        cfg[name] = bool(on)
        save(cfg)
    return bool(on)


def hush(kind: str, on: bool) -> bool:
    """Bir bildirim türünü susturur veya yeniden açar."""
    if kind not in QUIET:
        raise ValueError('Bildirim türü bulunamadı')
    with _lock:
        cfg = load()
        cfg['quiet'] = [k for k in QUIET if (on if k == kind else k in cfg['quiet'])]
        save(cfg)
    return bool(on)


def update_provider(agent: str, *, enabled: bool | None = None, mode: str | None = None,
                    model: str | None = None, cli_path: str | None = None,
                    api_key: str | None = None, clear_key: bool = False,
                    allow_paid_failover: bool | None = None, onboarded: bool | None = None) -> dict:
    """Sağlayıcı ayarlarını günceller. API anahtarı ayrı güvenli kasaya yazılır."""
    if agent not in ALL_AGENTS:
        raise ValueError('Desteklenmeyen sağlayıcı: ' + str(agent))
    with _lock:
        cfg = load()
        entry = cfg['providers'][agent]
        if mode is not None:
            if mode not in ('cli', 'api'):
                raise ValueError('Bağlantı türü cli veya api olmalı')
            entry['mode'] = mode
        if model is not None:
            entry['model'] = checked_model(model)
        if cli_path is not None:
            entry['cli_path'] = str(cli_path).strip()[:400]
        if clear_key:
            set_api_key(agent, '')
            if entry['mode'] == 'api':
                entry['enabled'] = False
        elif api_key is not None and api_key != '__KEEP__':
            if not api_key.strip() and entry['mode'] == 'api' and enabled:
                raise ValueError(f'{agent} API modu için geçerli bir API anahtarı girin')
            if api_key.strip():
                set_api_key(agent, api_key.strip())
        if enabled is not None:
            if enabled and entry['mode'] == 'api' and not get_api_key(agent):
                raise ValueError(f'{agent} için önce API anahtarı kaydedin veya Yerel CLI modunu seçin')
            entry['enabled'] = bool(enabled)
        elif entry['mode'] == 'api' and not get_api_key(agent):
            entry['enabled'] = False
        if allow_paid_failover is not None:
            cfg['allow_paid_failover'] = bool(allow_paid_failover)
        if onboarded is not None:
            cfg['onboarded'] = bool(onboarded)
        elif entry['enabled'] and cfg['projects']:
            cfg['onboarded'] = True
        save(cfg)
    return public_view()


def needs_onboarding() -> bool:
    cfg = load()
    return not cfg['onboarded'] or not active_agents() or not cfg['projects']


def public_view(repo_root: Path | None = None) -> dict:
    """Tarayıcıya gönderilen güvenli görünüm. Açık API anahtarı hiçbir zaman yer almaz."""
    cfg = load()
    secrets = _load_secrets()
    providers_out = {}
    for n in ALL_AGENTS:
        p = cfg['providers'][n]
        cli_bin = platform_runtime.find_cli(n, p.get('cli_path', ''))
        mode = p['mode']
        has_key = bool(secrets.get(n))
        providers_out[n] = {
            'name': n,
            'label': AGENT_LABELS[n],
            'enabled': bool(p['enabled']),
            'mode': mode,
            'model': p['model'] or DEFAULT_MODELS[n][mode] or 'CLI varsayılanı',
            'customModel': p['model'],
            'defaultModels': DEFAULT_MODELS[n],
            'cliPath': p.get('cli_path', ''),
            'cliDetected': bool(cli_bin),
            'cliResolved': cli_bin or '',
            'hasKey': has_key,
            'maskedKey': mask_key(secrets.get(n, '')),
            'capabilities': {
                'chat': True,
                'file_proposal': True,
                'workspace_tools': mode == 'cli',
                'paid_api': mode == 'api',
            },
        }
    return {
        'onboarded': cfg['onboarded'] and bool(active_agents()) and bool(cfg['projects']),
        'needsOnboarding': needs_onboarding(),
        'allowPaidFailover': cfg['allow_paid_failover'],
        'autoIdeas': cfg['auto_ideas'],
        'parallel': cfg['parallel'],
        'activeAgents': [n for n in ALL_AGENTS if cfg['providers'][n]['enabled']],
        'allAgents': ALL_AGENTS,
        'projects': cfg['projects'],
        'comingSoon': COMING_SOON,
        'providers': providers_out,
        'system': platform_runtime.SYSTEM_NAME,
        'dataHome': str(platform_runtime.data_home()),
        'repoPath': str(repo_root) if repo_root else '',
    }
