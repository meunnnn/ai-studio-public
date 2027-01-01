# Kod incelemesi: Proje kartı
> Tarih: 1 Ocak 2027 · Sürüm: 1.3.0 (hazırlanıyor) · Ortam: Windows 11, Python 3.14, Node 22

**İncelenen:** `src/card.py`, `src/shell.py`, `src/config.py`, `src/runner.py`, `src/studio.py`, `web/app.js` (`cardDialog`), `web/app.css`  
**İnceleyenler:** kodu yazan Claude ve ondan bağımsız okuyan Codex. Codex yalnızca okudu, test çalıştırmadı. İlk düzeltmeleri ikinci kez okudu; o turda çıkan bulguların düzeltmesi otomatik testlerle denendi, yeniden Codex'e okutulmadı.

## Bulgular

| Önem | Sorun | Sonuç |
|---|---|---|
| Yüksek | Projeye başka klasör bağlanınca eski komutlar yeni klasörde çalışabiliyordu | Komutlar kaydedildikleri klasörle tutulur, başka klasörde geçmez. Test eklendi. |
| Yüksek | Kart açıkken klasör değişirse eski karttan işlem yapılabiliyordu | Her istek kartın gördüğü halin özetini taşır, uymuyorsa reddedilir. Test eklendi. |
| Orta | İki pencere birbirinin komut listesini ezebiliyordu | Aynı özetle eski pencerenin kaydı reddedilir. Test eklendi. |
| Orta | Windows'ta klasöre geçilemezse komut yine de sürebiliyordu | Geçiş başarısızsa betik durur, terminalde de geçerli. |
| Düşük | Bozuk kayıt isteği listeyi silebiliyordu | Yalnızca açıkça gönderilen boş liste siler. Test eklendi. |
| Düşük | macOS ve Linux'ta editör arama sınırlı | Açma komutları test edildi, özel editör yolu sonraya kaldı. |
| Yüksek | Kartın gösterdiği bilgiler ve özeti farklı anlara ait olabiliyordu (ikinci okuma) | İkisi aynı kilit altında okunur. |
| Orta | Reddedilen isteği yavaş gönderen, paneli uzun süre meşgul edebiliyordu (ikinci okuma) | Okuma toplam bir saniyeyle sınırlı. Test eklendi. |
| Orta | Klasör tam o anda kaybolursa komut proje klasöründe çalışabiliyordu (ikinci okuma) | Kayıtlı komutta geri dönüş kaldırıldı. |

## Kalan riskler

- Projeye B klasörü bağlanıp orada komut kaydedilirse A klasörünün komutları silinir.
- Kayıtlı komutlar kullanıcının tam yetkisiyle çalışır. Ajanlar ve telefon bu uca ulaşamaz.
- Çalıştır düğmesinin komutları hâlâ proje adına bağlı, klasör değişince kalıyor.

## Karar

Yayına uygun.

Denemeler: [15-proje-karti-qa.md](15-proje-karti-qa.md)
