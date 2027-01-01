"""Ajan gerçekten çalışırken bilgisayar kendiliğinden uyumaz. Kota, sıra veya onay beklerken uyuyabilir.
Ekranın kapanması, kilit ve elle uyutma etkilenmez; güç planı değişmez. Panel kapanırsa istek de kalkar."""
from studio import *
import contextlib
import config, platform_runtime

LINGER = 20  # İki adım arasındaki kısa boşlukta bırakıp yeniden istemez (saniye)
now = dict(on=False, last=0.0, proc=None, retry=0.0)


def needed() -> bool:
    """Süren bir iş var mı: bir ajan yazıyor ya da panel testleri çalıştırıyor. Yalnızca bekleyen iş sayılmaz."""
    import autopilot, crew, jobs, project, shots
    with lock:
        if crew.seats or project.busy or project.splitting or shots.busy:
            return True
        still = {k[0] for k in crew.waiting} | {t['job'] for t in autopilot.pending.values()}
        return any(t.is_alive() and key not in still for key, t in list(jobs.threads.items()))


def request(on: bool) -> bool:
    """Windows'ta istek onu yapan iş parçacığına bağlıdır; tick hep aynı parçacıktan çağrılır."""
    if platform_runtime.IS_WIN:
        import ctypes
        return bool(ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | (1 if on else 0)))
    close()
    if on:  # Panel beklenmedik biçimde ölse de bu süreçler onunla biter
        pid = str(os.getpid())
        cmd = ['caffeinate', '-i', '-w', pid] if platform_runtime.IS_MAC else \
            ['systemd-inhibit', '--what=idle', '--who=AI Studio', '--why=Ajanlar çalışıyor', 'tail', '--pid=' + pid, '-f', '/dev/null']
        if not shutil.which(cmd[0]):
            return False
        now['proc'] = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    return True


def tick() -> None:
    clock = time.monotonic()
    if needed():
        now['last'] = clock
    want = bool(now['last']) and clock - now['last'] < LINGER and config.load()['awake']
    if now['on'] and now['proc'] and now['proc'].poll() is not None:
        now.update(on=False, retry=clock + 60)
    if want != now['on'] and (not want or clock >= now['retry']):
        done = request(want)
        now.update(on=want and done, retry=0.0 if done else clock + 60)


def close() -> None:
    q, now['proc'] = now['proc'], None
    if q:
        with contextlib.suppress(OSError, subprocess.TimeoutExpired):
            os.killpg(q.pid, signal.SIGKILL)  # systemd-inhibit'in altındaki süreç de kapanır
        with contextlib.suppress(OSError, subprocess.TimeoutExpired):
            q.wait(5)
