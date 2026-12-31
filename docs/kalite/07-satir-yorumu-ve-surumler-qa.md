# QA: Satır yorumu ve önceki sürümler
> Tarih: 31 Aralık 2026 · Sürüm: 1.2.0 · Ortam: Windows 11, Python 3.14, Claude Code ve Codex CLI

Onay ekranında satıra yorum yazılır, yorumlar tek mesajla ajana gider. Bekleyen değişikliğin eski haline dönülür.

## Otomatik testler

- `test_pending_change_can_go_back_to_an_earlier_version`: eski sürüme dönüş, kararı verilmiş öneride ret

## Elle denenenler

| Deneme | Sonuç | Durum |
|---|---|---|
| Bir satıra yorum yazıp gönderme | Ajan yorumu uyguladı, yeni sürüm geldi. | Geçti |
| "Bu sürüme dön" | Önceki hal yeniden bekleyen değişiklik oldu. | Geçti |

## Denenmeyenler ve sınırlar

- Çok büyük farklarda (yüzlerce dosya) hız ölçülmedi.

## Kendin kontrol et

1. Onaylar'da bir satıra tıkla, yorum yaz, gönder.
