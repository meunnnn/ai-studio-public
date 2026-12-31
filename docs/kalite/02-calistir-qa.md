# QA: Çalıştır düğmesi
> Tarih: 31 Aralık 2026 · Sürüm: 1.2.0 · Ortam: Windows 11, Python 3.14, Claude Code ve Codex CLI

Projenin sunucusunu, emülatörünü ve uygulamasını tek yerden açar, günlüğünü gösterir, kapatır.

## Otomatik testler

- `test_run_button_opens_and_closes_the_app`: komut bulma, geçersiz klasör ve komut, açılış, günlük, durdurma, kırık komut, dolu kapı

## Elle denenenler

| Deneme | Sonuç | Durum |
|---|---|---|
| Gerçek bir React Native projesi, ekran kartıyla | Emülatör, sunucu ve uygulama 49 saniyede açıldı. | Geçti |
| Aynı proje, yazılım çizimiyle | 2 dakika 44 saniyede açıldı, paket hazırlığı dahil. | Geçti |
| Küçük bir web sunucusu | Adres günlükten bulundu, önizleme açıldı. | Geçti |
| Yanlış yazılmış sunucu dosyası | Düğme kırmızı oldu, neden günlükte göründü. | Geçti |

## Denenmeyenler ve sınırlar

- macOS'ta gerçek proje ile denenmedi.
- İlk emülatör denemesinde bilgisayar kapandı. Neden bulunamadı, sonraki iki deneme sorunsuz geçti.

## Kendin kontrol et

1. Proje adının yanındaki ▷ simgesine bas, komutları gör, çalıştır.
2. Durdur'a bas, uygulamanın kapandığını gör.
