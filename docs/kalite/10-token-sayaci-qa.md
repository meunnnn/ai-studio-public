# QA: Token göstergesi
> Tarih: 31 Aralık 2026 · Sürüm: 1.2.0 · Ortam: Windows 11, Python 3.14, Claude Code ve Codex CLI

Her yanıtın Ayrıntılar bölümünde ve ajan kartında harcanan token görünür.

## Otomatik testler

- `test_live_steps_and_token_counts_come_from_the_stream`: iki CLI biçimi, bozuk sayı, süren oturumda fark

## Elle denenenler

| Deneme | Sonuç | Durum |
|---|---|---|
| Claude ve Codex'in gerçek yanıtları | Okunan, önbellekten okunan ve yazılan sayılar geldi. | Geçti |
| Codex'te süren oturum | CLI oturumun başından beri toplamı bildiriyor. Fark alınarak düzeltildi. | Düzeltildi |

## Denenmeyenler ve sınırlar

- Kota yüzdesine etkisi hesaplanmaz, sağlayıcılar bunu açıklamıyor.
- API ile bağlı modellerde ve Gemini'de sayı gösterilmez.

## Kendin kontrol et

1. Bir yanıtın Ayrıntılar'ına bas, token sayısını gör.
