"""AI Studio masaüstü uygulaması: aynı yerel paneli tarayıcı yerine kendi penceresinde açar.
Paketlenmiş uygulama Python'u içinde taşır (build_app.py). Pencere pywebview ile çizilir:
Windows'ta WebView2 (Edge), macOS'ta WebKit. Pencere açılamazsa panel tarayıcıda açılır."""
from __future__ import annotations
import json, os, sys, threading, time, traceback, webbrowser
from pathlib import Path


def log_to_file() -> None:
    """Pencereli uygulamanın konsolu yoktur; iletiler veri klasöründeki günlüğe gider."""
    import platform_runtime
    sys.stdout = sys.stderr = (platform_runtime.data_home() / 'uygulama.log').open('w', encoding='utf8', buffering=1)


def restore_dll_search() -> None:
    """Paketin DLL klasörü, uygulamanın açtığı CLI'lere miras kalmasın."""
    if os.name == 'nt' and getattr(sys, 'frozen', False):
        import ctypes
        ctypes.windll.kernel32.SetDllDirectoryW(None)


def main() -> int:
    if '--check' in sys.argv[:-1]:  # Güncelleme, yeni paketi yerine koymadan önce bununla dener
        import studio, updates, webview
        Path(sys.argv[sys.argv.index('--check') + 1]).write_text(updates.VERSION, 'utf8')
        return 0
    import updates
    if '--after-update' in sys.argv:
        updates.wait_for_previous()
    if getattr(sys, 'frozen', False):
        log_to_file()
    import studio
    check = sys.argv[sys.argv.index('--self-test') + 1] if '--self-test' in sys.argv[:-1] else ''

    port, server = studio.running_port(), None
    if port:
        if studio.tell(port, '/front'):  # Uygulama zaten açık: penceresini öne getir
            return 0
    else:
        port = next((p for p in range(8765, 8785) if studio.port_free(p)), 0)
        studio.PORT, studio.host = port, f'127.0.0.1:{port}'
        server = studio.prepare()
    address = f'http://127.0.0.1:{port}/'

    try:
        import webview
    except ImportError:
        webview = None
    if webview is None:
        return in_browser(studio, server, address)

    window = webview.create_window('AI Studio', address, width=1360, height=880, min_size=(420, 520),
                                   background_color='#15161A', text_select=True)
    webview.settings['ALLOW_DOWNLOADS'] = True
    webview.settings['OPEN_EXTERNAL_LINKS_IN_BROWSER'] = True
    closing = threading.Event()

    def show():
        window.restore()
        window.show()

    def ask_first():
        """İş sürerken pencere hemen kapanmaz; panel sorar, onaylanırsa sunucuyla birlikte kapanır."""
        import jobs
        if closing.is_set() or not server or not any(not jobs.idle(j['job']) for j in jobs.active()):
            closing.set()
            return True
        threading.Thread(target=lambda: run_js(window, 'setTimeout(shutDown,0)'), daemon=True).start()
        return False

    def run_server():
        server.serve_forever()
        if not closing.is_set():  # Panelin menüsünden kapatıldı
            closing.set()
            time.sleep(0.3)
            window.destroy()

    if server:
        studio.front = show
        window.events.closing += ask_first
        threading.Thread(target=run_server, daemon=True).start()
    try:
        webview.start(self_test if check else None, (window, check) if check else None,
                      gui='edgechromium' if os.name == 'nt' else None,
                      private_mode=False, storage_path=str(studio.platform_runtime.data_home() / 'pencere'))
    except Exception:
        traceback.print_exc()
        if check:
            Path(check).write_text(json.dumps({'ok': False, 'error': traceback.format_exc()}), 'utf8')
        elif not closing.is_set():
            return in_browser(studio, server, address)
    closing.set()
    if server:
        studio.finish()
    return 0


def run_js(window, script: str):
    """evaluate_js betiği eval ile çalıştırır; panelin güvenlik kuralı bunu macOS'ta engeller. Orada betik doğrudan verilir."""
    return window.run_js(script) if sys.platform == 'darwin' else window.evaluate_js(script)


def in_browser(studio, server, address: str) -> int:
    webbrowser.open(address)
    if server:
        server.serve_forever()
        studio.finish()
    return 0


def self_test(window, target: str) -> None:
    """Derlenen paketin gerçekten açıldığını kanıtlar: pencere, panel, sunucu ve CLI teşhisi."""
    out: dict = {'ok': False}
    try:
        window.events.loaded.wait(120)  # pywebview kendi başına en çok 20 saniye bekler, yoğun bilgisayarda ilk açılış uzun sürebilir
        for _ in range(60):
            out['title'] = run_js(window, "document.querySelector('.setup-hero h1')?.textContent||''")
            if out['title']:
                break
            time.sleep(0.5)
        run_js(window, "fetch('/doctor',{method:'POST',headers:{'X-Studio':'1'}}).then(r=>r.json()).then(j=>window.kontrol=j.id);0")
        for _ in range(80):
            out['doctor'] = run_js(window, 'window.kontrol?JSON.stringify(window.kontrol):""')
            if out['doctor']:
                break
            time.sleep(0.5)
        report = json.loads(out['doctor'])
        out['doctor'] = {k: report[k] for k in ('ok', 'system', 'python_version', 'server')}
        out['prompt'] = run_js(window, 'promptsCache.Claude')
        out['engine'] = run_js(window, 'navigator.userAgent')
        out['ok'] = bool(out['title'] and report['ok'] and report['server']['ai_studio'] and ('uygulaması açık' in out['prompt']) == bool(getattr(sys, 'frozen', False)))
        time.sleep(float(os.environ.get('AI_STUDIO_TEST_HOLD', '0')))
    except Exception:
        out['error'] = traceback.format_exc()
    Path(target).write_text(json.dumps(out, ensure_ascii=False, indent=1), 'utf8')
    window.destroy()


if __name__ == '__main__':
    restore_dll_search()
    raise SystemExit(main())
