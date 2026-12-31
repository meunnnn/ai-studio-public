# Kod incelemesi: Token göstergesi
> Tarih: 31 Aralık 2026 · Sürüm: 1.2.0 · Ortam: Windows 11, Python 3.14, Claude Code ve Codex CLI

**İncelenen:** `src/jobs.py` (`count`, `request`, `already`), `web/app.js` (`tokenText`, `spentToday`)  
**İnceleyenler:** kodu yazan Claude ve ondan bağımsız okuyan Codex. Codex yalnızca okudu, test çalıştırmadı. İlk incelemenin düzeltmelerini de ikinci kez okudu; o turda çıkan dört bulgunun düzeltmesi otomatik testlerle ve tarayıcıda denendi, yeniden Codex'e okutulmadı.

## Bulgular

| Önem | Sorun | Sonuç |
|---|---|---|
| Orta | Süren Codex oturumunda aynı token her yanıtta yeniden sayılıyordu | Oturum başına son toplam saklanır, yalnızca fark yazılır. Test eklendi. |

## Kalan riskler

- Durdurulan işlerin tokeni, oturum sürdürülmezse sayılmaz.

## Karar

Yayına uygun.

Denemeler: [10-token-sayaci-qa.md](10-token-sayaci-qa.md)
