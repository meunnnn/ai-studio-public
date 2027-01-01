# Kod incelemesi: Gerçek iş denemesinden çıkan düzeltmeler
> Tarih: 1 Ocak 2027 · Sürüm: 1.3.0 · Ortam: Windows 11, Python 3.14, Node 22

**İncelenen:** `src/project.py`, `web/app.js`  
**İnceleyenler:** kodu yazan Claude ve ondan bağımsız okuyan Codex. Codex yalnızca okudu, test çalıştırmadı ve 1.3.0'ın tamamında yayına engel görmedi. Son iki küçük bulgusu da düzeltildi.

## Denemede bulunanlar

| Önem | Sorun | Sonuç |
|---|---|---|
| Orta | İnceleyen ajan kararın bir ekranda karşılanmadığını yazdığı halde iz "Uygulandı" diyordu | "Uygulandı, bu işte açık bulgu var" yazar ve bulguları gösterir. |
| Düşük | Dosya değiştirmeyen sonraki yanıt, bekleyen değişikliğin açıklamasının yerine geçiyordu | İlk açıklama korunur. Test eklendi. |
| Düşük | Yenilenip onaylanan iş "Sen yokken" bölümünde görünüyordu | Kullanıcının karara bağladığı iş haber sayılmaz. |
| Düşük | İzdeki açıklama dosya adlarını iki kez yazıyordu | Bir kez yazılır. |

## Karar

Yayına uygun.

Denemeler: [20-gercek-is-denemesi-qa.md](20-gercek-is-denemesi-qa.md)
