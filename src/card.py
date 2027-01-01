"""Proje kartı: projeyi editörde veya klasörde açar, kullanıcının kayıtlı komutlarını panel içi terminalde çalıştırır.
Hepsini yalnızca kullanıcı başlatır. Ajanlar ve telefon bu uca ulaşamaz."""
from studio import *
import hashlib
import config, jobs, platform_runtime, project, runner, shell

OLD = 'Proje kartı bu arada değişti. Kapatıp yeniden aç'
MOST = 12  # Proje başına kayıtlı komut
# ad: (görünen ad, Windows'ta Programs altındaki dosya, macOS uygulaması, Linux komutu)
EDITORS = {
    'cursor': ('Cursor', 'cursor/Cursor.exe', 'Cursor.app', 'cursor'),
    'code': ('VS Code', 'Microsoft VS Code/Code.exe', 'Visual Studio Code.app', 'code'),
}


def editor(name: str) -> Path | None:
    """Kurulu editörün kendisi. Windows'taki .cmd kısayolu kullanılmaz: klasör adındaki & gibi işaretler komut sayılırdı."""
    _, win, mac, linux = EDITORS[name]
    if platform_runtime.IS_WIN:
        roots = [Path(os.environ[k]) / more for k, more in (('LOCALAPPDATA', 'Programs'), ('ProgramFiles', '.')) if os.environ.get(k)]
        spots = [r / win for r in roots]
        short = shutil.which(linux)
        if short:  # Başka yere kurulmuş olabilir: kısayol, programın bin klasöründe durur
            spots += [up / Path(win).name for up in list(Path(short).parents)[:5]]
    elif platform_runtime.IS_MAC:
        spots = [Path('/Applications') / mac, Path.home() / 'Applications' / mac]
    else:
        found = shutil.which(linux)
        spots = [Path(found)] if found else []
    return next((f for f in spots if f.exists()), None)


def home(p: str) -> Path:
    src = project.source(p)
    if not src:
        raise ValueError('Kod klasörü bulunamadı. Önce projeye kod klasörü bağla')
    return src


def launch(cmd: list, where: Path) -> None:
    """Panelden bağımsız açar; panel kapanınca editör açık kalır."""
    env = platform_runtime.isolated_cli_env()
    for k in [k for k in env if k.startswith('VSCODE_') or k == 'ELECTRON_RUN_AS_NODE']:
        del env[k]  # Panel bir editörün terminalinden açıldıysa editör pencere açmaz
    more = dict(creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP) if platform_runtime.IS_WIN else dict(start_new_session=True)
    try:
        subprocess.Popen(cmd, env=env, cwd=where.parent if platform_runtime.IS_WIN else where,
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **more)
    except OSError:
        raise ValueError(Path(cmd[0]).name + ' açılamadı')


def reveal(p: str, name: str) -> str:
    """name: 'folder' veya bir editör."""
    src = home(p)
    if name == 'folder':
        if platform_runtime.IS_WIN:
            os.startfile(src)
        else:
            launch(['open' if platform_runtime.IS_MAC else 'xdg-open', str(src)], src)
        return name
    app = editor(name) if name in EDITORS else None
    if not app:
        raise ValueError('Bu editör bilgisayarda bulunamadı')
    launch(['open', '-a', str(app), str(src)] if platform_runtime.IS_MAC else [str(app), str(src)], src)
    config.set_editor(name)
    return name


def commands(p: str) -> list[dict]:
    """Başka klasör bağlanınca eski komutlar geçmez; aynı klasör yeniden bağlanınca geri gelir."""
    x = config.load()['project_commands'].get(p)
    return x['steps'] if x and x['root'] == str(home(p)) else []


def mark(p: str) -> str:
    """Kartta görünenlerin özeti: klasör veya liste değiştiyse eski kart işlem yapamaz."""
    return hashlib.sha256(json.dumps([str(home(p)), commands(p)]).encode()).hexdigest()[:24]


def save(p: str, steps) -> list[dict]:
    """Yalnızca açıkça gönderilen boş liste kayıtları siler."""
    if not isinstance(steps, list) or not all(isinstance(s, dict) for s in steps):
        raise ValueError('Komut listesi okunamadı')
    for s in steps:
        if str(s.get('cmd') or '').strip() and not str(s.get('name') or '').strip():
            s['name'] = str(s['cmd']).strip()[:30]
    out = runner.checked(p, steps, MOST)
    if len({s['name'] for s in out}) < len(out):
        raise ValueError('Her komutun adı farklı olmalı')
    config.set_project_commands(p, str(home(p)), out)
    record('Kullanıcı', 'Kontrol', p + ' projesinin kayıtlı komutları güncellendi')
    return out


def go(p: str, want) -> str:
    """Yalnızca kayıtlı ve kullanıcının ekranda gördüğü haliyle aynı olan komutu başlatır."""
    step = next((s for s in commands(p) if s == want), None)
    if not step:
        raise ValueError(OLD)
    return shell.start(p, step['cmd'], (home(p) / runner.checked(p, [step])[0]['dir']).resolve())


def ideas(p: str) -> list[dict]:
    """package.json içindeki sık kullanılan komutlar. Kendiliğinden kaydedilmez, kullanıcı ekler."""
    src, have = home(p), {(s['dir'], s['cmd']) for s in commands(p)}
    names = (('test', 'Testler'), ('lint', 'Kod kuralları'), ('build', 'Derle'))
    out = []
    for sub, tail in (('', ''), *((d, ' · ' + d) for d in ('server', 'sunucu', 'backend', 'api'))):
        has = runner.scripts(src / sub).get('scripts')
        for key, label in names:
            one = dict(name=label + tail, dir=sub, cmd='npm run ' + key)
            if isinstance(has, dict) and isinstance(has.get(key), str) and (sub, one['cmd']) not in have:
                out.append(one)
    return out[:4]


def view(p: str) -> dict:
    found = [dict(id=k, name=v[0]) for k, v in EDITORS.items() if editor(k)]
    last = config.load()['editor']
    found.sort(key=lambda x: x['id'] != last)  # Son kullanılan editör önde
    with lock, config._lock:  # Gösterilenler ve özeti aynı ana ait olmalı
        return dict(path=str(home(p)), editors=found, commands=commands(p), ideas=ideas(p), mark=mark(p))


def act(x: dict):
    p, do = x['project'], x['do']
    if p not in jobs.projects():
        raise ValueError('Proje bulunamadı')
    with lock, config._lock:  # Denetim ile işlem arasında klasör değişemez
        if x.get('mark') != mark(p):
            raise ValueError(OLD)
        if do == 'open':
            return reveal(p, str(x.get('with') or ''))
        if do == 'save':
            return save(p, x.get('steps'))
        if do == 'run':
            return go(p, x.get('step'))
    raise ValueError('Bilinmeyen işlem')
