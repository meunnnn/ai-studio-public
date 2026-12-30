"""Salt-okunur, sıfır maliyetli ortam ve LLM bağlantı teşhis aracı (`python studio.py --doctor [--json]`).
Hiçbir gizli API anahtarını açık metin olarak döndürmez; hem terminal hem arayüz aynı çıktıyı kullanır."""
from __future__ import annotations
import socket, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import config, platform_runtime, providers


def port_status(host: str = '127.0.0.1', port: int = 8765) -> dict:
    """Port boş mu yoksa AI Studio zaten çalışıyor mu?"""
    try:
        with socket.create_connection((host, port), timeout=0.8):
            pass
        info = platform_runtime.studio_at(port)
        if info and info.get('home') == platform_runtime.home_mark():
            note = f'AI Studio açık: http://{host}:{port}/'
        elif info:
            note = f'{port} portunda başka bir veri klasörünü kullanan AI Studio açık'
        else:
            note = f'{port} portunu başka bir program kullanıyor; `studio.py --open` sıradaki boş portu seçer'
        return {'port': port, 'listening': True, 'ai_studio': bool(info), 'note': note}
    except OSError:
        return {'port': port, 'listening': False, 'ai_studio': False, 'note': f'{port} portu boş, sunucu başlatılabilir'}


def run_diagnostics(repo_root: Path | None = None, port: int = 8765) -> dict:
    cfg = config.load()
    py_ok = sys.version_info >= (3, 11)
    agents_report = {}
    # Oturum kontrolü jeton harcamaz. CLI'ler yavaş açılabildiği için üçü aynı anda sorulur.
    with ThreadPoolExecutor(len(config.ALL_AGENTS)) as pool:
        logins = dict(zip(config.ALL_AGENTS, pool.map(lambda n: providers.test_connection(n, mode='cli'), config.ALL_AGENTS)))
    for agent in config.ALL_AGENTS:
        p = cfg['providers'][agent]
        cli_path = platform_runtime.find_cli(agent, p.get('cli_path', ''))
        key = config.get_api_key(agent)
        agents_report[agent] = {
            'enabled': bool(p['enabled']),
            'mode': p['mode'],
            'model': p['model'] or config.DEFAULT_MODELS[agent][p['mode']] or 'CLI varsayılanı',
            'cli_found': bool(cli_path),
            'cli_path': cli_path or '',
            'cli_version': logins[agent].get('version', ''),
            'cli_logged_in': bool(logins[agent]['ok']),
            'cli_detail': logins[agent]['detail'],
            'api_key_saved': bool(key),
            'api_key_masked': config.mask_key(key),
            'capabilities': providers.capabilities(agent),
        }
    return {
        'ok': py_ok,
        'system': platform_runtime.SYSTEM_NAME,
        'python_version': f'{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}',
        'python_supported': py_ok,
        'repo_dir': str(repo_root or Path(__file__).resolve().parent),
        'data_home': str(platform_runtime.data_home()),
        'ambient_api_env_vars': platform_runtime.has_ambient_api_env(),
        'clean_env_protection': True,
        'server': port_status('127.0.0.1', port),
        'onboarded': not config.needs_onboarding(),
        'active_agents': config.active_agents(),
        'projects': cfg['projects'],
        'providers': agents_report,
    }


def format_human(report: dict) -> str:
    lines = [
        '=== AI Studio · Ortam ve Bağlantı Teşhisi (--doctor) ===',
        f"İşletim Sistemi : {report['system']}",
        f"Python Sürümü   : {report['python_version']} ({'Uygun' if report['python_supported'] else '3.11+ Gerekli!'})",
        f"Uygulama Klasörü: {report['repo_dir']}",
        f"Yerel Veri Yeri : {report['data_home']}",
        f"Sunucu Durumu   : {report['server']['note']}",
        f"Aktif Ajanlar   : {', '.join(report['active_agents']) or 'Henüz bağlanmadı'}",
        f"Projeler        : {', '.join(report['projects']) or 'Henüz oluşturulmadı'}",
        '',
        '--- LLM Sağlayıcı Durumu ---',
    ]
    for name, info in report['providers'].items():
        cli_txt = f"CLI bulundu ({info['cli_version'] or info['cli_path']}): {info['cli_detail']}" if info['cli_found'] else 'CLI bulunamadı'
        api_txt = f"API anahtarı kayıtlı ({info['api_key_masked']})" if info['api_key_saved'] else 'API anahtarı yok'
        state_txt = f"ETKİN [{info['mode'].upper()}]" if info['enabled'] else 'Devre dışı'
        lines.append(f"- {name:7s}: {state_txt:14s} | {cli_txt} | {api_txt}")
    if report['ambient_api_env_vars']:
        lines.append('')
        lines.append(
            'Not: Ortamda şu API değişkenleri algılandı (CLI abonelik modunda ücretli çağrıyı önlemek için yalıtılır): '
            + ', '.join(report['ambient_api_env_vars'])
        )
    lines.append('')
    lines.append('Panel adresi: ' + f"http://127.0.0.1:{report['server']['port']}/#kurulum")
    return '\n'.join(lines)
