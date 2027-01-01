# Kod incelemesi: Sağ panel
> Tarih: 1 Ocak 2027 · Sürüm: 1.3.0 (hazırlanıyor) · Ortam: Windows 11, Python 3.14, Node 22

**İncelenen:** `web/app.js`, `web/app.css`, `web/panel.html`  
**İnceleyenler:** kodu yazan Claude ve ondan bağımsız okuyan Codex. Codex yalnızca okudu, test çalıştırmadı. İlk düzeltmeleri de okudu. İkinci okumadaki bulguların düzeltmesi yeniden Codex'e okutulmadı, terminal tarayıcıda yeniden denendi.

## Bulgular

| Önem | Sorun | Sonuç |
|---|---|---|
| Yüksek | Satır yorumu yazılırken öneri geçersiz kalırsa onay düğmeleri açık kalıyordu (sunucu böyle kararları zaten reddediyor) | Düğmeler kapanır, yorum kopyalanabilsin diye durur. |
| Orta | Yeniden açılan terminalde eski durum yüzünden cevap, komut olarak gidebilirdi | Göndermeden önce durum yenilenir, değiştiyse gönderilmez. |
| Orta | Sol menü ve sağ panel, arkadaki alanı ayrı ayrı açıp kapatıyordu | Karar tek işlevde verilir. |
| Orta | Proje değişince terminalin kaydırma yeri kayboluyordu | Yer proje başına tutulur. |
| Düşük | Genel yenilemeler terminali gereğinden sık sorguluyordu | Terminal yalnızca kendi aralığında sorgular, gizliyken durur. |
| Orta | Terminale geç gelen eski yanıt yeni durumu ezebiliyor, kilit gönderim bitmeden kalkabiliyordu (ikinci okuma) | Yanıtlar sıra numarasıyla elenir, kilit gönderimin tamamını kapsar. |
| Orta | Süren bir işlem bitince geçersiz önerinin düğmeleri yeniden açılabiliyordu (ikinci okuma) | Geçersiz öneride düğmeler kapalı kalır. |

## Kalan riskler

- Ekran davranışları otomatik test edilmiyor.
- Sunucu tarafı ve telefon izinleri bu işte değişmedi.

## Karar

Yayına uygun.

Denemeler: [16-sag-panel-qa.md](16-sag-panel-qa.md)
