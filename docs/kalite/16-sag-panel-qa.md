# QA: Sağ panel
> Tarih: 1 Ocak 2027 · Sürüm: 1.3.0 (hazırlanıyor) · Ortam: Windows 11, Python 3.14, Node 22

Değişiklikler, Terminal ve Önizleme sohbetin yanında açılır. Sohbetteki yer, yazılan mesaj ve çalışan komut kaybolmaz.

## Elle denenenler

Örnek proje ve örnek konuşmayla, panelin kendi tarayıcısında denendi. Otomatik tarayıcı testi yok.

| Deneme | Sonuç | Durum |
|---|---|---|
| Sohbetin ortasındayken İncele'ye basmak | Değişiklik yanda açıldı, okunan satır ve taslak yerinde kaldı. | Geçti |
| Yandan onaylamak | Değişiklik uygulandı, sohbet yerinden oynamadı. | Geçti |
| Onaylar sayfasına geçip dönmek | Onay ekranı tek yerde göründü, satır yorumu korundu. | Geçti |
| Yorum yazarken öneri başka yerden karara bağlanınca | Düğmeler kapandı, yorum silinmedi. | Geçti |
| Terminalde yarım satır bırakıp paneli kapatmak, proje değiştirmek | Satır ve kaydırma yeri geri geldi. | Geçti |
| Panel kapalıyken program bitince cevap göndermek | Yazılan, komut olarak çalışmadı, uyarı çıktı. | Geçti |
| Önizlemeden başka sekmeye geçip dönmek | Sayfa yeniden yüklenmedi. | Geçti |
| Uygulama durunca | Önizleme boş sayfa yerine açıklama gösterdi. | Geçti |
| 375 ve 900 piksel genişlik | Panel tam ekran açıldı, arkası kapandı, Escape ile dönüldü. | Geçti |

## Denenmeyenler ve sınırlar

- Gerçek telefonla denenmedi. Telefon erişiminde yalnızca Değişiklikler sekmesi açılır.
- Başka projeye geçince önizleme sayfası baştan yüklenir.
- Panelin genişliği elle ayarlanamıyor.

## Kendin kontrol et

1. Sohbette İncele'ye bas, sağda açılan değişikliğe bak.
2. Terminal sekmesinde komut çalıştır, paneli kapatıp yeniden aç.
