# Güvenlik ve Gizlilik

AI Studio, LLM aboneliklerini ve API anahtarlarını üçüncü bir sunucuya vermeden kendi bilgisayarında kullanman için tasarlandı.

## Nasıl korunur?

1. **Yalnızca yerel erişim.** Sunucu `127.0.0.1` dışında hiçbir arayüzü dinlemez. Yazma istekleri `Host`, `Origin` ve `X-Studio` başlıklarıyla doğrulanır; başka bir web sitesi panele komut gönderemez. Aynı bilgisayarda aynı kullanıcıyla çalışan programlar bu sınırın dışındadır. Windows'ta korumalı alan `127.0.0.1` bağlantısını kesmediği için panel, bağlanan sürecin sahibine de bakar: ajanın korumalı alandaki komutu veya testi paneli kullanamaz, yani kendi değişikliğini onaylayamaz. Aynı bilgisayarda açık olan başka yerel sunuculara (örneğin geliştirme sunucun) ulaşabilir.
2. **Onaysız dosya değişmez.** Ajanlar bağlı kod klasörünün `~/.ai-studio-public` altındaki kopyasında çalışır. Gerçek dosyalar yalnızca **Onaylar** ekranında **Onayla** dediğinde değişir ve **Geri al** ile döndürülebilir.
3. **Ajan yetkileri dar tutulur.** Kabuk komutu Claude'da yalnızca kullanıcının proje menüsünden "Düzenle, komut çalıştır, onayla" yetkisini verdiği projelerde açılır ve panel tarafından Codex'in korumalı alanında çalıştırılır; Antigravity CLI'de her zaman kapalıdır. Korumalı alan yazmayı ve ağı sınırlar, ama Windows'ta diskin geri kalanının okunmasını engellemez. Windows'ta ağ, Güvenlik Duvarı kuralıyla kesilir; duvar kapalıysa panel hiçbir ajana komut izni vermez. Bu yüzden canlı sayfa açabilen Claude'a internet açık işlerde komut verilmez, Codex ise sayfaları canlı istek göndermeden arama dizininden okur. İnternette arama ve sayfa okuma yalnızca "İnternet açık" etiketi taşıyan işlerde açılır; ajanlara aramalara proje kodu veya kişisel bilgi yazmamaları söylenir, ama bu teknik bir engel değildir. **Çalıştır** düğmesindeki komutlar kullanıcının kendi yetkisiyle, korumalı alan dışında çalışır; yalnızca kullanıcı başlatır, ajanlar bu komutları değiştiremez veya çalıştıramaz. Codex kendi korumalı alanında, yalnızca çalışma kopyasına yazabilecek biçimde çalışır. Bu sınırları ilgili CLI uygular; Antigravity CLI sistemin geçici klasörüne de yazabilir. Projenin test ve kod kuralı komutları projenin kendi kodunu çalıştırdığı için yalnızca Codex'in korumalı alanında açılır; Codex yoksa hiç çalıştırılmaz.
4. **API anahtarları yerelde kalır.** `~/.ai-studio-public/credentials.json` içinde, şifrelenmeden, yalnızca senin işletim sistemi kullanıcının okuyabileceği izinlerle saklanır (macOS/Linux `0600`, Windows ACL). Tarayıcıya yalnızca son 4 hanesi gönderilir.
5. **Yanlışlıkla ücret oluşmaz.** CLI modunda ortamdaki `OPENAI_*`, `ANTHROPIC_*`, `GEMINI_API_KEY` ve benzeri değişkenler alt sürece geçirilmez. Kotası biten işin ücretli API'ye devri varsayılan olarak kapalıdır.
6. **Güncelleme sen istemeden kurulmaz.** İndirilen paket GitHub'ın bildirdiği SHA-256 özetiyle karşılaştırılır ve yerine konmadan önce denenir. Paketler henüz kod imzası taşımaz; güven, depo hesabının güvenliğine dayanır.

## Nereye veri gider?

Yazdığın mesajlar, eklediğin görseller ve ilgili proje içeriği yalnızca senin bağladığın sağlayıcıya (Anthropic, OpenAI veya Google) gider ve onların koşullarına tabidir. AI Studio telemetri toplamaz. Sesle yazmada ses kaydı bu bilgisayarda işlenir ve hemen silinir. İsteğe bağlı ek paketler yalnızca sen istersen iner; adresleri ve SHA-256 özetleri `kit.py` içinde sabittir, özeti tutmayan dosya kullanılmaz.

Panel, yeni sürüm var mı diye günde iki kez GitHub'ın herkese açık sürüm listesini okur. Bu istekte projelerine, hesabına veya kullanımına ait bilgi yoktur; GitHub her web isteğinde olduğu gibi yalnızca IP adresini görür. **Ayarlar → Yeni sürümleri kendiliğinden denetle** ile kapatılır.

## Açık bildirimi

Herkese açık Issue açma. Deponun **Security → Report a vulnerability** sayfasından özel bildirim gönder.
