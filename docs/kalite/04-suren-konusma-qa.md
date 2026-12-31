# QA: Süren konuşma
> Tarih: 31 Aralık 2026 · Sürüm: 1.2.0 · Ortam: Windows 11, Python 3.14, Claude Code ve Codex CLI

Aynı konuşmada ajan önceki oturumunu sürdürür, baştan başlamaz. Yalnızca yeni olanlar gönderilir.

## Otomatik testler

- `test_same_talk_continues_the_session_and_can_be_steered`: oturum kimliği, aynı klasör, kısa istem, kaybolan oturumda baştan başlama

## Elle denenenler

| Deneme | Sonuç | Durum |
|---|---|---|
| Claude ve Codex'e bir kelime söyleyip sonraki mesajda sorma | İkisi de hatırladı. | Geçti |
| İstem uzunluğu | Yeni konuşmada 11.104 ile 11.157, sürende 1.221 karakter. | Geçti |
| Aynı kısa soruda önbellek dışı okunan token | Claude: yeni konuşmada 9.449, sürende 1.010. Codex: yeni konuşmada 6.931, sürende 625. | Geçti |

## Denenmeyenler ve sınırlar

- Uzun süren gerçek bir projede kazanç ölçülmedi. Rakamlar küçük bir örnek projeden ve tek denemedendir.
- Toplam okunan token azalmaz, önbellekten okunan kısım büyür.

## Kendin kontrol et

1. Bir konuşmada bir şey söyle, ikinci mesajda ona değin.
