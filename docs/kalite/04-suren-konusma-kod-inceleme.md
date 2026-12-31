# Kod incelemesi: Süren konuşma
> Tarih: 31 Aralık 2026 · Sürüm: 1.2.0 · Ortam: Windows 11, Python 3.14, Claude Code ve Codex CLI

**İncelenen:** `src/jobs.py` (`seat`, `session_of`, `perform`), `src/project.py` (`home`), `src/ledger.py` (`fresh`)  
**İnceleyenler:** kodu yazan Claude ve ondan bağımsız okuyan Codex. Codex yalnızca okudu, test çalıştırmadı. İlk incelemenin düzeltmelerini de ikinci kez okudu; o turda çıkan dört bulgunun düzeltmesi otomatik testlerle ve tarayıcıda denendi, yeniden Codex'e okutulmadı.

## Bulgular

| Önem | Sorun | Sonuç |
|---|---|---|
| Orta | Devam eden ajan, zaten bildiği defter kayıtları için gereksiz ikinci tur alıyordu | Ajana daha önce gönderilenler sayılır. |
| Yüksek | Durdurulan iş 15 saniyede kapanmazsa yenisi aynı klasörde başlayabilirdi | Aynı konuşmanın eski işi kapanmadan yenisi başlamaz. Test eklendi. |

## Kalan riskler

- Oturum 12 saat veya 15 tur sonra yenilenir.

## Karar

Yayına uygun.

Denemeler: [04-suren-konusma-qa.md](04-suren-konusma-qa.md)
