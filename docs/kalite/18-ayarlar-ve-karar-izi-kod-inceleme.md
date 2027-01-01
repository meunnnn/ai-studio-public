# Kod incelemesi: Ayarlar sayfası ve Kararın izi verisi
> Tarih: 1 Ocak 2027 · Sürüm: 1.3.0 (hazırlanıyor) · Ortam: Windows 11, Python 3.14, Node 22

**İncelenen:** `src/trail.py`, `src/ledger.py`, `src/project.py`, `src/drift.py`, `src/config.py`, `src/notify.py`, `web/app.js`, `web/app.css`  
**İnceleyenler:** kodu yazan Claude ve ondan bağımsız okuyan Codex. Codex yalnızca okudu, test çalıştırmadı. Düzeltmeleri ikinci kez okudu; o turdaki iki bulgu da düzeltildi.

## Bulgular

| Önem | Sorun | Sonuç |
|---|---|---|
| Yüksek | Dosya adı içermeyen bildirim bütün pakete bağlanıyordu | Doğrulanan dosya yoksa bağ kurulmaz. Test eklendi. |
| Yüksek | Söylenen dosyalardan biri eksikken sonuç tam görünebiliyordu | Eksik dosya ayrı tutulur, sonuç "kısmen" olur. Test eklendi. |
| Orta | Aynı adlı iki dosya karışabiliyordu | Tam yol istenir, belirsizse bağ kurulmaz. Test eklendi. |
| Orta | Ekipte ikinci bildirim birincisini siliyordu | Bildirimler birleşir. Test eklendi. |
| Düşük | Gönderme tuşu açıklaması davranışa uymuyordu | Açıklama seçime göre değişir. |

## Kalan riskler

- Ajan bildirimi yazmayı unutursa bağ oluşmaz. Yanlış bağ yerine eksik bağ tercih edildi.

## Karar

Yayına uygun.

Denemeler: [18-ayarlar-ve-karar-izi-qa.md](18-ayarlar-ve-karar-izi-qa.md)
