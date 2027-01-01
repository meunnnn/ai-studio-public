# Kod incelemesi: Bildirim ve uyanık tutma
> Tarih: 1 Ocak 2027 · Sürüm: 1.3.0 (hazırlanıyor) · Ortam: Windows 11, Python 3.14, Node 22

**İncelenen:** `src/notify.py`, `src/awake.py`, `src/jobs.py`, `src/studio.py`, `src/config.py`, `web/app.js`  
**İnceleyenler:** kodu yazan Claude ve ondan bağımsız okuyan Codex. Codex yalnızca okudu, test çalıştırmadı. Düzeltmeleri ikinci kez okudu; o turdaki iki bulgu da düzeltildi.

## Bulgular

| Önem | Sorun | Sonuç |
|---|---|---|
| Yüksek | Kapanışta bildirim parçacığı, kapanışın tuttuğu kilidi bekliyordu | Bildirim kilitten önce kapatılır. |
| Orta | Linux'ta yardımcının alt süreci geride kalabiliyordu | Süreç grubunun tamamı kapatılır. Test eklendi. |
| Orta | Yeni gelen olaylar, panel az önce öndeydi diye silinebiliyordu | Yalnızca olaydan sonra panel öne geldiyse haber verilmez. Test eklendi. |
| Orta | Cevaplanmış izin için bildirim çıkabiliyordu | Göstermeden önce iznin hâlâ beklediği denetlenir. Test eklendi. |
| Düşük | İzin kayıtları birikiyordu | İş bitince silinir. |
| Düşük | Bildirim parçacığı başlarken yarış vardı | Eskisini kaldırma, kayıt ve başlatma aynı kilit altında. |

## Kalan riskler

- Bildirim ulaşmasa da iş ve onaylar panelde aynen durur.

## Karar

Yayına uygun.

Denemeler: [17-bildirim-ve-uyanik-tutma-qa.md](17-bildirim-ve-uyanik-tutma-qa.md)
