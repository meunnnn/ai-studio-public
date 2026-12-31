# Kod incelemesi: İnternette arama ve sayfa okuma
> Tarih: 31 Aralık 2026 · Sürüm: 1.2.0 · Ortam: Windows 11, Python 3.14, Claude Code ve Codex CLI

**İncelenen:** `src/jobs.py` (`WEB`, `web_rule`), `src/autopilot.py`, `web/app.js`  
**İnceleyenler:** kodu yazan Claude ve ondan bağımsız okuyan Codex. Codex yalnızca okudu, test çalıştırmadı. İlk incelemenin düzeltmelerini de ikinci kez okudu; o turda çıkan dört bulgunun düzeltmesi otomatik testlerle ve tarayıcıda denendi, yeniden Codex'e okutulmadı.

## Bulgular

| Önem | Sorun | Sonuç |
|---|---|---|
| Orta | Komut izni olan işte Claude canlı sayfa açarsa okuduğu dosyalar dışarı sızabilirdi | İnternet açık işlerde Claude'a komut verilmez. Codex sayfaları arama dizininden okur. |

## Kalan riskler

- Aramalara kod veya kişisel bilgi yazmama kuralı bir talimattır, teknik engel değildir.

## Karar

Yayına uygun.

Denemeler: [01-internet-qa.md](01-internet-qa.md)
