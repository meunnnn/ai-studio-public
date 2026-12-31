# QA: Uygulama önizlemesi
> Tarih: 31 Aralık 2026 · Sürüm: 1.2.0 · Ortam: Windows 11, Python 3.14, Claude Code ve Codex CLI

Çalıştır ile açılan web uygulaması panelin içinde geniş, tablet ve telefon genişliğinde görünür.

## Otomatik testler

- Ayrı otomatik testi yoktur, tarayıcı davranışıdır.

## Elle denenenler

| Deneme | Sonuç | Durum |
|---|---|---|
| Yerel bir sayfayı açma, yol değiştirme, telefon genişliği | Üçü de çalıştı. | Geçti |
| Önizlenen sayfadan paneli okuma | Tarayıcı engelledi. | Geçti |
| Önizlenen sayfadan panele kapatma isteği | Panel reddetti, açık kaldı. | Geçti |

## Denenmeyenler ve sınırlar

- Çerçevede açılmayı yasaklayan uygulamalar burada görünmez, tarayıcıda açılmalıdır.
- Sayfaya işaret koyup ajana gönderme yoktur.

## Kendin kontrol et

1. Web projesini çalıştır, "Önizle"ye bas, Telefon'u seç.
