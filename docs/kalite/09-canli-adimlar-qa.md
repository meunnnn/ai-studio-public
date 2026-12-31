# QA: Canlı adım listesi
> Tarih: 31 Aralık 2026 · Sürüm: 1.2.0 · Ortam: Windows 11, Python 3.14, Claude Code ve Codex CLI

Ajan çalışırken okuduğu, yazdığı dosyalar ve çalıştırdığı komutlar sırayla görünür.

## Otomatik testler

- `test_live_steps_and_token_counts_come_from_the_stream`: tekrarlar, komut sonucu, 30 adım sınırı

## Elle denenenler

| Deneme | Sonuç | Durum |
|---|---|---|
| Claude ile test çalıştırma | Okunan iki dosya ve süren komut anında göründü. | Geçti |
| Codex ile test çalıştırma | Komut adımı göründü. | Geçti |

## Denenmeyenler ve sınırlar

- Gemini'nin adımları gerçek kullanımda görülmedi.

## Kendin kontrol et

1. Bir iş başlat, adımların aktığını gör.
