# QA: Ayarlar sayfası ve Kararın izi verisi
> Tarih: 1 Ocak 2027 · Sürüm: 1.3.0 (hazırlanıyor) · Ortam: Windows 11, Python 3.14, Node 22

Ayarlar dört bölümlü tek sayfada: Genel, Bildirimler, Ajanlar, Projeler. Ayrıca bir karar, onu uygulayan belirli değişikliğe ve o değişikliğin kontrol sonucuna bağlanır. Bu izi gösteren ekran sonraki adımdır.

## Otomatik testler

- `test_a_decision_is_tied_only_to_changes_that_carry_it`: yalnızca değişikliği yazan ajanın bildirimi ve pakette gerçekten bulunan dosya bağ kurar; onay, geri alma ve dosya seçme sonrası durum doğrudur
- `test_split_and_renewed_changes_keep_an_honest_trail`: bölünen, yenilenen ve önceki sürüme dönen değişiklik; aynı adlı dosyalar; ekip bildirimleri
- `test_notifications_come_once_and_only_when_needed`: bildirim türleri ayrı ayrı susturulur

## Elle denenenler

| Deneme | Sonuç | Durum |
|---|---|---|
| Dört bölüm | İçerikler geldi, anahtarlar sunucudaki gerçek durumu gösterdi. | Geçti |
| Gönderme tuşu | Ctrl + Enter seçiliyken Enter göndermedi, seçim geri alınınca gönderdi. | Geçti |
| Yeni konuşmanın modu | Seçilen modla açıldı. | Geçti |
| Proje kartı | Ayarlar'dan açıldı. | Geçti |
| 375 piksel genişlik | Yana taşma yok. | Geçti |

## Denenmeyenler ve sınırlar

- Gerçek bir ajanın UYGULANDI satırı yazdığı iş çalıştırılmadı.
- Bağ ajanın bildirimine dayanır. Dosyanın değiştiği doğrulanır, kararın içerik olarak yerine geldiği doğrulanmaz.
- Eski kararlar için bağ üretilmez.
- Ayarlar sayfası telefonda açılmaz.

## Kendin kontrol et

1. Sol altta Ayarlar'a bas, dört bölümü gez.
2. Bildirimler bölümünde "İş bittiğinde" seçeneğini kapat.
