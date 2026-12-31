# QA: Tek ajanlı hızlı görev
> Tarih: 31 Aralık 2026 · Sürüm: 1.2.0 · Ortam: Windows 11, Python 3.14, Claude Code ve Codex CLI

Görev modu tek ajanla açılır. Hassas değişikliklerde ikinci ajan kontrolü sürer.

## Otomatik testler

- Ajan seçimi arayüzdedir, ayrı otomatik testi yoktur. Sözdizimi ve arka uç testleri geçer.

## Elle denenenler

| Deneme | Sonuç | Durum |
|---|---|---|
| Yeni konuşma açma | Yalnızca bir ajan seçili geldi. | Geçti |
| Diğer modlara geçip dönme | İki seçim ayrı hatırlandı. | Geçti |

## Denenmeyenler ve sınırlar

- Tek bağlı ajanı Gemini olan kurulum denenmedi.

## Kendin kontrol et

1. Yeni konuşma aç, tek ajanın seçili olduğunu gör, ikinciyi ekle.
