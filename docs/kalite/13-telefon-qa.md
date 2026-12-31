# QA: Telefondan erişim
> Tarih: 31 Aralık 2026 · Sürüm: 1.2.0 · Ortam: Windows 11, Python 3.14, Claude Code ve Codex CLI

Aynı ağdaki eşlenmiş telefon konuşmaları görür, mesaj yazar, izin verilirse onaylar. Baştan kapalıdır.

## Otomatik testler

- `test_phone_sees_only_what_it_may`: eşleme, yanlış kod, tek kullanım, kapalı yollar, gizlenen alanlar, onay izni, cihaz kaldırma, ağ değişimi

## Elle denenenler

| Deneme | Sonuç | Durum |
|---|---|---|
| Eşleme sayfası, ilk deneme | Tarayıcı formu `Origin: null` ile gönderdi, 403 geldi. Otomatik test bunu yakalamamıştı. | Kaldı |
| Aynı sayfa, düzeltmeden sonra | Kodla girildi. | Geçti |
| Telefon boyutunda mesaj gönderme | Claude yanıtladı. | Geçti |
| Onay kapalıyken ve açıkken | Kapalıyken düğmeler yok, açıkken onaylama ve geri alma çalıştı. | Geçti |
| Terminal adresini isteme | 403. | Geçti |

## Denenmeyenler ve sınırlar

- Gerçek bir telefonla ve gerçek ev ağında denenmedi. Denemeler telefon boyutundaki tarayıcıyla, bilgisayarın içinden yapıldı.
- Windows Güvenlik Duvarı'nın izin penceresi görülmedi.

## Kendin kontrol et

1. Ayarlar > Telefondan erişim'i aç, telefonda adresi gir, kodu yaz.
2. Onay iznini kapatıp açarak düğmeleri kontrol et.
3. Erişimi kapat, telefonda sayfanın açılmadığını gör.
