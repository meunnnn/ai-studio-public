# QA: Proje kartı
> Tarih: 1 Ocak 2027 · Sürüm: 1.3.0 (hazırlanıyor) · Ortam: Windows 11, Python 3.14, Node 22

Kullanıcı projeyi Cursor, VS Code veya dosya yöneticisinde açar, yolunu kopyalar, sık kullandığı komutları kaydedip tek tıkla panel içi terminalde çalıştırır.

## Otomatik testler

- `test_project_card_opens_and_runs_only_what_the_user_saved`: kayıt sınırları, kaydedilmemiş komutun reddi, doğru klasör, klasör değişince eski kartın ve komutların geçmemesi, silinen alt klasör, editöre giden ortam, macOS ve Linux açma komutları
- `test_phone_sees_only_what_it_may`, `test_sandboxed_commands_cannot_use_the_panel`: kart telefona ve ajan komutlarına kapalı

## Elle denenenler

| Deneme | Sonuç | Durum |
|---|---|---|
| Önerilen komutu ekle, kaydet, çalıştır | Komut terminalde doğru klasörde çalıştı, çıktısı göründü. | Geçti |
| Bütün satırları kaldırıp kaydet | Liste boşaldı. | Geçti |
| Telefon genişliğinde düzenleme | Satırlar alt alta dizildi, taşma olmadı. | Geçti |
| Adında boşluk ve & olan klasörü VS Code ile açma | Gerçek VS Code ayrı bir profille doğru klasörü açtı. | Geçti |

## Denenmeyenler ve sınırlar

- Cursor ve klasör penceresi gerçek ekranda denenmedi, yalnızca kurulu programın bulunduğu doğrulandı.
- macOS ve Linux'ta elle denenmedi. Standart dışı klasöre kurulan editör bulunmayabilir.
- Projede aynı anda tek terminal komutu çalışır. Sürekli açık kalan uygulama için Çalıştır düğmesi kullanılır.

## Kendin kontrol et

1. Proje menüsünden Proje kartı'nı aç, editör düğmesine bas.
2. Bir komut ekle, kaydet, Çalıştır'a bas.
