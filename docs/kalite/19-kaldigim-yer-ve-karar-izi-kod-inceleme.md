# Kod incelemesi: Kaldığım yer ve Kararın izi ekranı
> Tarih: 1 Ocak 2027 · Sürüm: 1.3.0 (hazırlanıyor) · Ortam: Windows 11, Python 3.14, Node 22

**İncelenen:** `web/app.js`, `web/app.css`  
**İnceleyenler:** kodu yazan Claude ve ondan bağımsız okuyan Codex. Codex yalnızca okudu, test çalıştırmadı. Düzeltmeleri ikinci kez okudu; o turdaki iki bulgu da düzeltildi: görünmeyen haber okundu sayılmaz, uzun konuşmada hesap hafifledi.

## Bulgular

| Önem | Sorun | Sonuç |
|---|---|---|
| Yüksek | Öneri yenilenince karttaki düğme eskisini açabiliyordu | İş ve öneri kimlikleri çizim anahtarına girdi. |
| Orta | Kart görülmeden yeniden uzaklaşınca haberler siliniyordu | Başlangıç, kart gösterilene kadar korunur. |
| Orta | Aynı konuşmada yeni iş başlayınca biten iş atlanıyordu | Konuşmanın bütün işlerine bakılır. |
| Orta | Kart her yenilemede yeniden hesaplanıyordu | Yalnızca bir şey değişince veya dakikada bir hesaplanır. |
| Düşük | Bekleyen öneride "Uyguladığı karar" yazıyordu | "İlgili karar" oldu. |

## Karar

Yayına uygun.

Denemeler: [19-kaldigim-yer-ve-karar-izi-qa.md](19-kaldigim-yer-ve-karar-izi-qa.md)
