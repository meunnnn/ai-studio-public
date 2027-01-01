"""Masaüstü bildirimi: panel önde değilken iş bitince, durunca veya kullanıcıyı beklemeye başlayınca bir kez haber verir.
Bildirimde yalnızca proje adı ve durum yazar; kilit ekranında görünebileceği için konuşma metni yazılmaz."""
from studio import *
import collections, contextlib
import studio
import config, platform_runtime

WAIT, LONG = 3, 15  # Son olaydan sonra bu kadar beklenir, peş peşe gelenler tek bildirimde toplanır; en çok LONG saniye
TEXT = {'onay': 'Onayını bekleyen değişiklik var.', 'plan': 'Hazırlanan plan onayını bekliyor.', 'izin': 'Devam etmek için iznini bekliyor.', 'bitti': 'İş bitti.', 'durdu': 'İş yarıda kaldı.'}
MANY = {'onay': 'onay bekliyor', 'plan': 'plan onay bekliyor', 'izin': 'izin bekliyor', 'bitti': 'iş bitti', 'durdu': 'iş yarıda kaldı'}
queue: list[dict] = []
asked: set[str] = set()
eye = dict(at=-1e9)
tray = dict(thread=None, hwnd=0)


def seen() -> None:
    """Panel penceresi önde. Eski bildirim de artık gereksiz."""
    eye['at'] = time.monotonic()
    clear()


def note(j: dict, phase: str) -> None:
    """Günlüğe olay yazılırken çağrılır. Kullanıcının kendi durdurduğu iş (İptal) haber edilmez."""
    if phase == 'İptal':
        asked.discard(j['job'])
    kind = {'Bitti': 'bitti', 'Kesildi': 'durdu', 'Medium izni': 'izin'}.get(phase)
    if not kind or kind == 'izin' and j['job'] in asked:
        return
    with lock:
        asked.add(j['job']) if kind == 'izin' else asked.discard(j['job'])
        queue.append(dict(at=time.monotonic(), kind=kind, job=j['job'], thread=j['thread'], project=j['project']))


def sort(x: dict) -> str:
    """Haber verilecek durum; gerek yoksa boş."""
    import autopilot, board, jobs
    if x['kind'] == 'izin':  # Bu arada izin verildiyse veya iş durduysa haber eskidir
        return 'izin' if any(t['job'] == x['job'] and not t['choice'] for t in list(autopilot.pending.values())) else ''
    if x['kind'] != 'bitti':
        return x['kind']
    items = rows()
    done = {e['ref'] for e in items if e.get('ref')}
    if any(e.get('proposal') and e.get('job') == x['job'] and e['proposal'] not in done for e in items):
        return 'onay'
    plans = board.view()['plans']
    if any(p['job'] == x['job'] and p['state'] == 'öneri' for p in plans):
        return 'plan'
    if any(j['thread'] == x['thread'] for j in jobs.active()) or any(p['project'] == x['project'] and p['state'] == 'onaylandı' for p in plans):
        return ''  # Sırada devamı var, asıl haber o bitince verilir
    return 'bitti'


def tick() -> None:
    clock = time.monotonic()
    with lock:
        if not queue or clock - queue[-1]['at'] < WAIT and clock - queue[0]['at'] < LONG:
            return
        due, queue[:] = list(queue), []
    due = [x for x in due if x['at'] > eye['at']]  # Olaydan sonra panel öne geldiyse kullanıcı görmüştür
    if not due or not config.load()['notify']:
        return
    quiet = config.load()['quiet']
    found = [(k, x['project']) for x in due for k in [sort(x)] if k and (k if k in ('bitti', 'durdu') else 'bekliyor') not in quiet]
    if not found:
        return
    names = list(dict.fromkeys(p for _, p in found))
    if len(found) == 1:
        return show(names[0], TEXT[found[0][0]])
    count = collections.Counter(k for k, _ in found)
    show(names[0] if len(names) == 1 else 'AI Studio', ', '.join(f'{count[k]} {MANY[k]}' for k in MANY if count[k]) + '.')


def show(title: str, text: str) -> None:
    if os.environ.get('AI_STUDIO_NOTIFY') == 'off':  # Otomatik testler ekrana bildirim çıkarmaz
        return
    title, text = title[:60], text[:200]
    if platform_runtime.IS_WIN:
        t = threading.Thread(target=balloon, args=(title, text), daemon=True)
        with lock:
            clear()
            tray['thread'] = t
            t.start()
        return
    # Metin betiğe karışmaz, ayrı değişken olarak gider
    cmd = ['osascript', '-e', 'on run argv', '-e', 'display notification (item 2 of argv) with title (item 1 of argv)', '-e', 'end run', title, text] \
        if platform_runtime.IS_MAC else ['notify-send', '--app-name=AI Studio', '--', title, text]
    if shutil.which(cmd[0]):
        subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def clear() -> None:
    """Bildirim alanındaki simgeyi kaldırır."""
    with lock:
        old, tray['thread'] = tray['thread'], None
        hwnd, tray['hwnd'] = tray['hwnd'], 0
    if old:
        old.gone = True
    if hwnd:
        import ctypes
        ctypes.windll.user32.PostMessageW(ctypes.c_void_p(hwnd), 0x0010, 0, 0)  # WM_CLOSE


def clicked() -> None:
    if studio.front:
        safely(studio.front)
    else:
        import webbrowser
        webbrowser.open(f'http://{studio.host}/')


def balloon(title: str, text: str) -> None:
    """Windows bildirimi. Simge, panele dönülene kadar kalır; bildirim böylece bildirim merkezinde de durur."""
    import ctypes
    from ctypes import wintypes as w
    me = threading.current_thread()
    user, shell, kernel = ctypes.WinDLL('user32'), ctypes.WinDLL('shell32'), ctypes.WinDLL('kernel32')
    proc_type = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, w.HWND, w.UINT, w.WPARAM, w.LPARAM)

    class Window(ctypes.Structure):
        _fields_ = [('style', w.UINT), ('proc', proc_type), ('a', ctypes.c_int), ('b', ctypes.c_int), ('instance', w.HINSTANCE),
                    ('icon', w.HANDLE), ('cursor', w.HANDLE), ('brush', w.HANDLE), ('menu', w.LPCWSTR), ('name', w.LPCWSTR)]

    class Icon(ctypes.Structure):
        _fields_ = [('size', w.DWORD), ('hwnd', w.HWND), ('id', w.UINT), ('flags', w.UINT), ('message', w.UINT), ('icon', w.HANDLE),
                    ('tip', w.WCHAR * 128), ('state', w.DWORD), ('mask', w.DWORD), ('info', w.WCHAR * 256), ('timeout', w.UINT),
                    ('title', w.WCHAR * 64), ('kind', w.DWORD), ('guid', ctypes.c_byte * 16), ('big', w.HANDLE)]
    user.DefWindowProcW.argtypes, user.DefWindowProcW.restype = [w.HWND, w.UINT, w.WPARAM, w.LPARAM], ctypes.c_ssize_t
    user.CreateWindowExW.argtypes = [w.DWORD, w.LPCWSTR, w.LPCWSTR, w.DWORD, *[ctypes.c_int] * 4, w.HWND, w.HANDLE, w.HINSTANCE, w.LPVOID]
    user.CreateWindowExW.restype = w.HWND
    user.DestroyWindow.argtypes = [w.HWND]
    user.LoadIconW.argtypes, user.LoadIconW.restype = [w.HINSTANCE, w.LPVOID], w.HANDLE
    user.GetMessageW.argtypes = [ctypes.POINTER(w.MSG), w.HWND, w.UINT, w.UINT]
    kernel.GetModuleHandleW.argtypes, kernel.GetModuleHandleW.restype = [w.LPCWSTR], w.HINSTANCE
    user.UnregisterClassW.argtypes = [w.LPCWSTR, w.HINSTANCE]
    shell.ExtractIconW.argtypes, shell.ExtractIconW.restype = [w.HINSTANCE, w.LPCWSTR, w.UINT], w.HANDLE
    shell.Shell_NotifyIconW.argtypes = [w.DWORD, ctypes.POINTER(Icon)]
    user.DestroyIcon.argtypes = [w.HANDLE]
    here, name = kernel.GetModuleHandleW(None), f'AIStudioBildirim{threading.get_ident()}'

    def handle(hwnd, message, a, b):
        if message == 0x0401 and b & 0xFFFF in (0x0405, 0x0202):  # Bildirime veya simgeye tıklandı
            threading.Thread(target=clicked, daemon=True).start()
            user.DestroyWindow(hwnd)
            return 0
        if message == 0x0002:
            user.PostQuitMessage(0)
            return 0
        return user.DefWindowProcW(hwnd, message, a, b)
    keep = proc_type(handle)
    kind = Window(proc=keep, instance=here, name=name)
    if not user.RegisterClassW(ctypes.byref(kind)):
        return
    hwnd = user.CreateWindowExW(0, name, 'AI Studio', 0, 0, 0, 0, 0, None, None, here, None)
    own = shell.ExtractIconW(here, sys.executable, 0)
    own = own if own and own > 1 else None
    icon = Icon(size=ctypes.sizeof(Icon), hwnd=hwnd, id=1, flags=0x1 | 0x2 | 0x4 | 0x10, message=0x0401,
                icon=own or user.LoadIconW(None, 32512), tip='AI Studio', info=text, title=title, kind=0x80)  # 0x80: rahatsız etme saatine uyar
    try:
        with lock:
            if not hwnd or getattr(me, 'gone', False) or tray['thread'] is not me:
                return
            if not shell.Shell_NotifyIconW(0, ctypes.byref(icon)):
                return
            tray['hwnd'] = hwnd
        message = w.MSG()
        while user.GetMessageW(ctypes.byref(message), None, 0, 0) > 0:
            user.DispatchMessageW(ctypes.byref(message))
    finally:
        with lock:
            if tray['hwnd'] == hwnd:
                tray.update(hwnd=0, thread=None)
        shell.Shell_NotifyIconW(2, ctypes.byref(icon))
        user.DestroyWindow(hwnd)
        user.UnregisterClassW(name, here)
        if own:
            user.DestroyIcon(own)


def close() -> None:
    """Panel kapanırken simge geride kalmaz."""
    old = tray['thread']
    clear()
    if old:
        old.join(2)
