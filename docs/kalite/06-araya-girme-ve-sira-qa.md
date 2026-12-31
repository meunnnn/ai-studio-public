# QA: Araya girme ve "Bitince gönder"
> Tarih: 31 Aralık 2026 · Sürüm: 1.2.0 · Ortam: Windows 11, Python 3.14, Claude Code ve Codex CLI

Ajan çalışırken yazılan mesaj ya hemen araya girer ya da iş bitince kendiliğinden gider.

## Otomatik testler

- `test_same_talk_continues_the_session_and_can_be_steered`: araya girme
- `test_message_waits_until_the_running_job_ends`: sıra, dosyadan geri gelme, durdurulan iş, gönderilemeyen mesaj, iki kez gitmeme, sınır

## Elle denenenler

| Deneme | Sonuç | Durum |
|---|---|---|
| Claude ve Codex çalışırken araya girme | İş durdu, aynı oturumda yeni mesajla sürdü. | Geçti |
| İki ajana iş verip ikinci mesajı sıraya koyma | İkisinde de iş bitince gitti ve doğru yanıtlandı. | Geçti |
| Arayüzde sıraya alma | Mesaj kutunun üstünde göründü, kutu boşaldı. | Geçti |

## Denenmeyenler ve sınırlar

- Panel kapalıyken bekleyen mesaj yalnızca otomatik testle denendi.
- Görsel ekli mesaj sıraya alınamaz.

## Kendin kontrol et

1. Ajan çalışırken yaz, "Bitince gönder"e bas.
2. İşi durdur, bekleyen mesajın kendiliğinden gitmediğini gör.
