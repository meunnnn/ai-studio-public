# Kod incelemesi: Çalıştır düğmesi
> Tarih: 31 Aralık 2026 · Sürüm: 1.2.0 · Ortam: Windows 11, Python 3.14, Claude Code ve Codex CLI

**İncelenen:** `src/runner.py`, `src/shots.py`, `web/app.js`  
**İnceleyenler:** kodu yazan Claude ve ondan bağımsız okuyan Codex. Codex yalnızca okudu, test çalıştırmadı. İlk incelemenin düzeltmelerini de ikinci kez okudu; o turda çıkan dört bulgunun düzeltmesi otomatik testlerle ve tarayıcıda denendi, yeniden Codex'e okutulmadı.

## Bulgular

| Önem | Sorun | Sonuç |
|---|---|---|
| Orta | Tek adımı "Sunucu" olan projede kapı doluysa açılmayan uygulama "Çalışıyor" görünüyordu | Açık süreç kalmadıysa hata gösterilir. Test eklendi. |
| Orta | İkinci incelemede: adımına "Paketler" adı verilen proje, çalıştığı halde bu hatayı alırdı | Paket kurulumu ada göre değil ayrı işaretle tanınır. Test eklendi. |

## Kalan riskler

- Komutlar kullanıcının kendi yetkisiyle, korumalı alan dışında çalışır.

## Karar

Yayına uygun.

Denemeler: [02-calistir-qa.md](02-calistir-qa.md)
