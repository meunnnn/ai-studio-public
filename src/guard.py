"""Güvenlik ve gizlilik kontrolü. Her değişiklikte statik gizli anahtar taraması çalışır;
birden çok ajan bağlıysa üyelik/sunucu/veri değişiklikleri ikinci bir ajan tarafından da denetlenir."""
from studio import *
import hashlib
import config, project, rounds


class Held(rounds.JobError):
    """Kontrolden geçmeyen değişiklik onaya sunulmaz."""


LIST = [
    'Kodda, ayarda, testte veya yorumda açıkta gerçek şifre, anahtar ya da belirteç yok',
    'Parola ve kurtarma kodu yalnızca tuzlu, yavaş özetle saklanıyor; yanıta, günlüğe veya hata iletisine yazılmıyor',
    'Her sunucu ucu oturumu ve kaydın sahibini sunucuda denetliyor; başkasının verisi okunamıyor, değiştirilemiyor, silinemiyor',
    'Anonim kullanıcının kimliği hiçbir yanıtta, listede, günlükte, hata iletisinde, dosya adında veya sıralamadan anlaşılacak biçimde görünmüyor',
    'Gereksiz kişisel veri toplanmıyor; fotoğraftaki konum ve cihaz bilgisi yüklenmeden veya kaydedilmeden siliniyor',
    'Dışarıdan gelen her veri doğrulanıyor: tür, uzunluk, dosya boyutu ve biçimi; sorgular parametreli, dosya yolu kullanıcı metninden kurulmuyor',
    'Oturum belirteci tahmin edilemez, süresi var, çıkışta sunucuda geçersiz oluyor ve cihazda güvenli saklanıyor',
    'Giriş, kayıt ve kurtarma denemeleri sınırlı; hata iletisi hesabın var olup olmadığını söylemiyor',
]
ASK = (
    'GÜVENLİK VE GİZLİLİK KONTROLÜ yap. Değişikliğin tamamını ve bağlandığı dosyaları oku. Hiçbir dosyayı değiştirme.\n'
    'İlk satıra bütün maddeler geçtiyse GEÇTİ, geçmeyen varsa DÜZELT yaz. Sonra aşağıdaki her madde için tek satır, tam bu biçimde:\n'
    '1 GEÇTİ · nerede sağlandığı (dosya:satır)\n'
    '1 KALDI · dosya:satır · sorun, nasıl kötüye kullanılacağı, nasıl düzeltileceği\n'
    '1 İLGİSİZ · neden\n'
    'Maddeler:\n' + '\n'.join(f'{i}. {t}' for i, t in enumerate(LIST, 1))
)
VALUE = r"""['"`](?=[^'"`\s]*\d)[^'"`\s${}<>]{8,}['"`]"""
RULES = [
    ('Açıkta özel anahtar', re.compile(r'-----BEGIN (?:[A-Z]+ )*PRIVATE KEY'), True),
    ('Açıkta erişim anahtarı', re.compile(r'\bAKIA[0-9A-Z]{16}\b|\bgh[pousr]_\w{30,}|\bgithub_pat_\w{30,}|\bsk-[\w-]{24,}|\bAIza[\w-]{30,}|\bxox[baprs]-[\w-]{10,}|\beyJ[\w-]{10,}\.eyJ[\w-]{10,}\.[\w-]{10,}'), True),
    ('Koda yazılmış şifre veya gizli değer', re.compile(r'(?i)\b[\w-]*(?:password|passwd|parola|sifre|şifre|secret|api[_-]?key|access[_-]?token|private[_-]?key|pepper)[\w-]*[\'"]?\s*[:=]\s*' + VALUE), True),
    ('Bağlantı adresinde şifre', re.compile(r'\b[a-z][a-z0-9+]*://[^/\s:@\'"`]+:(?!\$\{)[^/\s:@\'"`]{3,}@'), True),
    ('Gizli değer günlüğe yazılıyor', re.compile(r'(?i)\b(?:console\.\w+|print|log(?:ger)?(?:\.(?:log|info|warn|error|debug|write|trace))?)\s*\((?=[^)]*(?<![\'"\w])\w*(?:password|parola|token|secret|recovery|kurtarma)\w*\s*[,)}\].+])'), True),
    ('Sertifika denetimi kapatılmış', re.compile(r'rejectUnauthorized\s*:\s*false|NODE_TLS_REJECT_UNAUTHORIZED|setHostnameVerifier|TrustAllCerts'), True),
    ('Sorguya değişken metin olarak ekleniyor', re.compile(r'(?i)`\s*(?:select|insert|update|delete)\b[^`]*\$\{|[\'"]\s*(?:select|insert|update|delete)\b(?!\s*/)[^\'"]*[\'"]\s*\+'), True),
    ('Metin kod olarak çalıştırılıyor', re.compile(r'(?<![.\w])eval\s*\(|\bnew Function\s*\('), True),
    ('Tahmin edilebilir belirteç', re.compile(r'(?i)(?:token|session|oturum|secret|recovery|kurtarma)\w*[^\n;]{0,40}Math\.random\('), True),
    ('Şifresiz bağlantı (http)', re.compile(r'http://(?!localhost|127\.|10\.0\.2\.2|0\.0\.0\.0|192\.168\.|schemas\.|www\.w3\.|\$\{)[\w.-]+\.\w'), False),
]
TESTS = re.compile(r'(?:^|/)(?:__tests__|tests?|e2e|fixtures|ornek|örnek)/|\.(?:test|spec)\.\w+$|(?:^|/)(?:package-lock\.json|yarn\.lock|README[^/]*|[^/]*\.md)$', re.I)
PLACE = re.compile(r'(?:^|/)(?:server|sunucu|api|backend|auth|db|database|migrations?|sql|security)(?:/|\.\w+$)|(?:^|/)[^/]*(?:auth|login|logout|signin|signup|register|session|account|profile|token|password|recovery|anonym|user|member|oturum|uye|kullanici|hesap|profil|kimlik|sifre|sunucu|upload|yukle)[^/]*\.\w+$', re.I)
WORD = re.compile(r'(?i)\b(?:password|parola|şifre|token|session|oturum|credential|recovery|authorization|bearer|cookie|exif|anonim|anonymous|fetch\s*\(|createServer|DatabaseSync|bcrypt|scrypt|argon2)')


def scan(found):
    out = []
    for name, (old, new) in found.items():
        txt = project.text_of(new) if new is not None else None
        if not txt or len(txt) > 800000:
            continue
        before = set((project.text_of(old) or '').splitlines()) if old is not None else set()
        test = bool(TESTS.search(name))
        for i, row in enumerate(txt.splitlines(), 1):
            if row in before or len(row) > 4000:
                continue
            for what, rule, block in RULES:
                if rule.search(row) and not (test and what in ('Koda yazılmış şifre veya gizli değer', 'Bağlantı adresinde şifre', 'Şifresiz bağlantı (http)')):
                    out.append(dict(file=name, line=i, what=what, block=block))
    return sorted(out, key=lambda x: not x['block'])[:40]


def sensitive(found):
    for name, (old, new) in found.items():
        if TESTS.search(name):
            continue
        if PLACE.search(name):
            return True
        before = set((project.text_of(old) or '').splitlines()) if old is not None else set()
        if new is not None and any(WORD.search(row) for row in (project.text_of(new) or '').splitlines() if row not in before):
            return True
    return False


def read(ans):
    got = {}
    for row in ans.splitlines():
        m = re.match(r'^[\s>*#\-]*(\d)[.)]?\**\s*[·:.\-–|]?\s*\**\s*(GEÇTİ|KALDI|[İI]LG[İI]S[İI]Z)\b\**\s*[·:.\-–|]*\s*(.*)$', row)
        if m and 1 <= int(m[1]) <= len(LIST):
            got.setdefault(int(m[1]), dict(no=int(m[1]), state={'G': 'geçti', 'K': 'kaldı'}.get(m[2][0], 'ilgisiz'), why=m[3].strip().strip('*')[:400]))
    out = [got.get(i) or dict(no=i, state='eksik', why='Bu madde yanıtlanmadı') for i in range(1, len(LIST) + 1)]
    if re.match(r'[\s>*#`]*DÜZELT\b', ans) and all(x['state'] in ('geçti', 'ilgisiz') for x in out):
        out[-1] = dict(no=len(LIST), state='eksik', why='Genel karar DÜZELT ama hangi maddenin kaldığı yazılmadı')
    return out


def good(ans):
    return all(x['state'] in ('geçti', 'ilgisiz') for x in read(ans))


def spell(res):
    return '\n'.join(
        [f"{x['file']}:{x['line']} · {x['what']}" for x in res['scan'] if x['block']]
        + [f"{LIST[x['no'] - 1]} → {x['why']}" for x in res['items'] if x['state'] not in ('geçti', 'ilgisiz')]
    )


def run(j, base, look, fix, tag=''):
    import jobs
    can_peer_review = len(config.active_agents()) >= 2

    def measure():
        found = project.changes(base)
        res = dict(scan=scan(found), items=[], by='')
        mark_ = hashlib.sha256(repr([(name, hashlib.sha256(new or b'-').hexdigest()) for name, (_, new) in sorted(found.items())]).encode()).hexdigest()[:6]
        if sensitive(found) and can_peer_review:
            for again in ('', ' tekrar'):
                ans, by = look(f'güvenlik{tag} {mark_}{again}')
                if not by:
                    break
                res.update(items=read(ans) if ans else read(''), by=by)
                if not any(x['state'] == 'eksik' for x in res['items']):
                    break
        return res

    late = sum(bool(e.get('held')) and e.get('tag', '') == tag for e in rows() if e.get('job') == j['job'])
    k = 1
    res = measure()
    while spell(res) and k <= 1 + late:
        fix(f'güvenlik düzeltme{tag} {k}', spell(res))
        k += 1
        res = measure()
    left = spell(res)
    if left:
        with lock:
            if not jobs.valid(j):
                raise jobs.Cancelled()
            jobs.event(j, 'Studio', 'Güvenlik', 'Güvenlik ve gizlilik kontrolünden geçmeyenler:\n' + left, held=True, tag=tag)
        raise Held('Güvenlik ve gizlilik kontrolünden geçmedi, bu yüzden onayına gelmedi.')
    return dict(scan=[x for x in res['scan']], items=res['items'], by=res['by']), k > 1


def carry(e, base, why):
    old = e.get('guard')
    if not old:
        return {}
    return dict(guard=dict(scan=scan(project.changes(base)), items=old['items'], by=old['by'], **({'note': why} if old['items'] else {})))


def notes(ans):
    left = [x for x in read(ans) if x['state'] == 'kaldı']
    return 'DÜZELT\n' + '\n'.join('BULGU: önemli · ' + x['why'] for x in left) if left else 'GEÇTİ'


def hint(text, base):
    about = re.search(r'(?i)üye|kayıt ol|giriş|oturum|sunucu|backend|api|parola|şifre|kimlik|gizli|profil|veri taban|hesap|token|login', text) or any((base / 'kod' / x).is_dir() for x in ('server', 'sunucu', 'backend', 'api'))
    return '\nBu işte değişiklik onaya gitmeden önce şu listeden geçer, baştan uy:\n' + '\n'.join('- ' + t for t in LIST) + '\n' if about else ''
