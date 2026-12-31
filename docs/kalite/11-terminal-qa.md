# QA: Panel içi terminal
> Tarih: 31 Aralık 2026 · Sürüm: 1.2.0 · Ortam: Windows 11, Python 3.14, Claude Code ve Codex CLI

Kullanıcı projenin gerçek klasöründe komut yazar, çıktıyı görür, durdurur, çıktıyı ekibe sorar.

## Otomatik testler

- `test_terminal_runs_what_the_user_types`: Türkçe çıktı, klasör değiştirme, soru soran program, çıkış kodu, durdurma, kayda geçmeme

## Elle denenenler

| Deneme | Sonuç | Durum |
|---|---|---|
| Örnek projede testleri çalıştırma | Çıktı ve çıkış kodu göründü. | Geçti |
| Hatalı komut ve yarım sözdizimi | Hata okunur metin olarak geldi. | Geçti |
| Sürekli çalışan komutu durdurma | Süreç kapandı. | Geçti |

## Denenmeyenler ve sınırlar

- macOS'ta elle denenmedi, otomatik test üç sistemde de çalışır.
- Tam ekran programlar (vim, htop gibi) desteklenmez.

## Kendin kontrol et

1. Proje menüsünden Terminal'i aç, bir komut yaz.
