# Kod incelemesi: Kapanabilen sol menü ve takılan testler
> Tarih: 1 Ocak 2027 · Sürüm: 1.3.0 (hazırlanıyor) · Ortam: Windows 11, Python 3.14, Node 22

**İncelenen:** `src/checks.py`, `src/terminal.py`, `web/panel.html`, `web/app.css`, `web/app.js`, `tests/test_runtime_and_providers.py`  
**İnceleyenler:** kodu yazan Claude ve ondan bağımsız okuyan Codex. Codex yalnızca okudu, test çalıştırmadı. Bulgularının düzeltmeleri yeniden Codex'e okutulmadı.

## Bulgular

| Önem | Sorun | Sonuç |
|---|---|---|
| Orta | Bağlantı kesilince testteki yeniden deneme bütün istekleri kapsıyordu | Asıl neden giderildi: panel reddettiği isteğin gövdesini okumadan bağlantıyı kapatıyordu, yanıt bazen kayboluyordu. Yeniden deneme kaldırıldı, aynı ret 150 kez sınanıyor. |
| Orta | Telefonda menü açılınca odak, gizli olan yeni düğmeye gidiyordu | Odak proje düğmesine gider. |
| Düşük | Takılan ölçümün saklanmadığı gerçek önbellekle sınanmıyordu | Test eklendi. |
| Düşük | Menü testi yalnızca kodda düğmelerin varlığına bakıyor | Davranış tarayıcıda elle denendi, otomatik tarayıcı testi sonraya kaldı. |

## Kalan riskler

- Süresi dolan komut en çok 300 saniye, test kontrolü 400 saniye bekler. Sessizliğe bakıp erken durdurmak uzun süren sağlam testleri de keserdi.

## Karar

Yayına uygun.

Denemeler: [14-menu-ve-takilan-test-qa.md](14-menu-ve-takilan-test-qa.md)
