# Kod incelemesi: Panel içi terminal
> Tarih: 31 Aralık 2026 · Sürüm: 1.2.0 · Ortam: Windows 11, Python 3.14, Claude Code ve Codex CLI

**İncelenen:** `src/shell.py`, `src/studio.py`, `web/app.js` (`terminalDialog`)  
**İnceleyenler:** kodu yazan Claude ve ondan bağımsız okuyan Codex. Codex yalnızca okudu, test çalıştırmadı. İlk incelemenin düzeltmelerini de ikinci kez okudu; o turda çıkan dört bulgunun düzeltmesi otomatik testlerle ve tarayıcıda denendi, yeniden Codex'e okutulmadı.

## Bulgular

| Önem | Sorun | Sonuç |
|---|---|---|
| Yüksek | Projeye başka klasör bağlanınca terminal eski klasörde kalıyordu | Klasör değişince sıfırlanır. Test eklendi. |
| Orta | Hızlı yazılan ikinci komut, ilkinin yanıtı gelince silinebiliyordu | Kutu gönderim anında temizlenir. |
| Orta | Terminal bulunduğu klasörü kilitliyor, silinmesini engelliyordu | Kabuk veri klasöründe başlar, sonra geçer. |

## Kalan riskler

- Komutlar kullanıcının tam yetkisiyle çalışır. Ajanlar ve telefon bu uca ulaşamaz.

## Karar

Yayına uygun.

Denemeler: [11-terminal-qa.md](11-terminal-qa.md)
