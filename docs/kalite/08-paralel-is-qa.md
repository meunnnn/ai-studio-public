# QA: Aynı anda birden çok iş
> Tarih: 31 Aralık 2026 · Sürüm: 1.2.0 · Ortam: Windows 11, Python 3.14, Claude Code ve Codex CLI

Bir ajan 1 ile 3 konuşmada aynı anda çalışır. Her konuşmanın kendi kopyası vardır.

## Otomatik testler

- `test_agent_works_on_separate_talks_at_once`: ayrı koltuklar, sınır, Gemini CLI'de tek iş

## Elle denenenler

| Deneme | Sonuç | Durum |
|---|---|---|
| Dört küçük işi birlikte gönderme | Yaklaşık 30 saniyede bitti. | Geçti |
| Ayarı arayüzden değiştirme | Kaydedildi ve geri okundu. | Geçti |
| Üç kod incelemesini birlikte çalıştırma | İkisi birlikte, üçüncüsü sırayla yürüdü. | Geçti |

## Denenmeyenler ve sınırlar

- Büyük projede üç kopyanın disk ve bellek yükü ölçülmedi.

## Kendin kontrol et

1. LLM Bağla ekranından sayıyı seç, iki konuşmada iş başlat.
