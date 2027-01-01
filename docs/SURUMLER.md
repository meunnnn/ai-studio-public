# Sürümler

Yeni sürüm çıkarmak için: `updates.py` içindeki `VERSION` değerini artır, buraya aynı numarayla bir bölüm ekle, `v1.2.3` biçiminde bir etiket gönder. Bölümdeki maddeler uygulamada "yeni sürüm" kutusunda gösterilir, bu yüzden kısa tut.

Güncelleme isteğe bağlıdır. Zorunlu olması için başlığa `zorunlu` yaz: `## 1.2.3 · zorunlu`. O zaman daha eski sürümü kullananlar devam edebilmek için güncellemek zorunda kalır ve zorunlu sürümden öncesine dönülemez.

## 1.3.0

- Kaldığım yer: döndüğünde seni bekleyenleri, sürenleri ve sen yokken olanları tek kartta görürsün
- Kararın izi: bir kararın önceki haline, itirazına, uygulandığı değişikliğe ve test sonucuna tek tıkla gidersin. Kayıtlı bağ yoksa uydurulmaz
- Sağ panel: değişiklikler, terminal ve önizleme sohbetin yanında açılır
- Proje kartı: projeyi Cursor'da, VS Code'da veya klasörde açar, kaydettiğin komutları tek tıkla çalıştırır
- Bildirimler: panel önde değilken iş bitince, yarıda kalınca veya seni bekleyince haber verir. Türlerini ayrı ayrı kapatabilirsin
- İş sürerken bilgisayar kendiliğinden uyumaz. Kota veya onay beklerken uyuyabilir
- Ayarlar tek sayfada: gönderme tuşunu ve yeni konuşmanın çalışma modunu da seçersin
- Sol menü kapatılabilir
- Sonraki mesaj dosyaları değiştirmediyse bekleyen değişikliğin açıklaması korunur
- Süresi dolan kontrol artık geçmiş gibi görünmez

## 1.2.0

- Güvenlik: Windows'ta ajanın korumalı alanda çalıştırdığı komut veya test artık panele bağlanamaz
- Canlı adımlar: ajanın okuduğu, yazdığı dosyaları ve çalıştırdığı komutları iş sürerken görürsün
- Bitince gönder: ajan çalışırken yazdığın mesaj sıraya girer, iş bitince kendiliğinden gider
- Token göstergesi: her yanıtta ve ajan kartında ne kadar harcandığı yazar
- Terminal: proje menüsünden projenin klasöründe komut çalıştırır, çıktıyı ekibe sorabilirsin
- Önizleme: Çalıştır ile açılan web uygulamasını panelin içinde, telefon genişliğinde de görürsün
- Telefondan erişim: aynı ev ağındaki telefondan konuşmaları görür, mesaj yazarsın. Baştan kapalıdır
- Yazdığın taslak ve ekler artık konuşmaya aittir, başka konuşmaya geçince karışmaz
- Süren konuşma: aynı konuşmada ajan önceki oturumunu hatırlar, dosyaları baştan okumaz; yalnızca yeni olanlar gönderilir
- Araya girme: ajan çalışırken yeni mesaj gönderirsen iş durur ve kaldığı yerden yeni mesajına göre sürer
- Görev modu tek ajanla açılır, daha hızlıdır ve kotayı bir kez harcar. İstersen daha çok ajan seçersin
- Satır yorumu: onay ekranında bir satıra tıklayıp yorum yazarsın, yorumların tek mesajla ajana gider
- Önceki sürümler: bekleyen değişikliğin sonraki mesajlarla yenilenen eski hallerine tek düğmeyle dönersin
- Aynı anda birden çok iş: her konuşma kendi çalışma kopyasında yürür, bir ajan aynı anda iki konuşmada çalışabilir. Sayıyı LLM Bağla ekranından 1 ile 3 arasında seçersin
- Ajan yetkisi: proje menüsünden her proje için yalnızca okuma, düzenleme ya da komut çalıştırma izni verirsin. Komut izniyle ajanlar testleri kendisi çalıştırıp sonucunu gösterir
- Çalıştır düğmesi: projenin sunucusunu, emülatörünü ve uygulamasını tek tıkla açar, günlüğünü gösterir, hatayı ekibe sorabilirsin
- Ajanlar internette arama yapıp sayfa okuyabilir: mesajda bağlantı ya da araştırma isteği varsa kendiliğinden açılır, tek tıkla kapatılır
- Ekip tek dosyada 60 KB'a kadar yazabilir (önceki sınır 12 KB)
- Boyut ya da biçim kontrolünden kalan ekip işinde **Devam et** taslağı yeniden düzelttirir
- Ekip ve roller: her alanda ana, destek ve yedek ajanı kaydırıcılarla seç, işler role göre dağılsın
- Autopilot'ta hangi ajanların çalışacağını seçebilirsin
- Kod çalıştırılmadan incelendiyse onay ekranında belirgin uyarı
- Kayıtlarda CLI'nin gerçekten kullandığı model adı
- İlk kurulumda sıradaki adım ve eksikler açıkça yazıyor
- Karar verdikten sonra konuşma da güncelleniyor

## 1.0.0

- Claude, Codex ve Gemini tek panelde, kendi hesabınla
- Windows ve Mac için indirilen uygulama
- Otomatik kontroller, dosya seçerek onaylama ve bekleyen değişikliği güncel koda uyarlama
- Android emülatöründe önce ve sonra ekranı
- Ekip hafızasında anlamına göre arama ve günlük yedek
- Projen için öneriler ve sesle yazma
- Yeni sürüm bildirimi, sürüm seçme ve önceki sürüme dönme
