# Kod incelemesi: Araya girme ve "Bitince gönder"
> Tarih: 31 Aralık 2026 · Sürüm: 1.2.0 · Ortam: Windows 11, Python 3.14, Claude Code ve Codex CLI

**İncelenen:** `src/jobs.py` (`steer`, `ready`), `src/later.py`, `web/app.js`  
**İnceleyenler:** kodu yazan Claude ve ondan bağımsız okuyan Codex. Codex yalnızca okudu, test çalıştırmadı. İlk incelemenin düzeltmelerini de ikinci kez okudu; o turda çıkan dört bulgunun düzeltmesi otomatik testlerle ve tarayıcıda denendi, yeniden Codex'e okutulmadı.

## Bulgular

| Önem | Sorun | Sonuç |
|---|---|---|
| Yüksek | Sıra dosyası yazılamadan panel kapanırsa mesaj iki kez gidebilirdi | İş kaydı mesajın kimliğini taşır, ikinci kez açılmaz. Test eklendi. |
| Yüksek | Yazılan taslak başka konuşmaya geçince orada kalıyordu, yanlış yere gidebilirdi | Taslak ve ekler artık konuşmaya bağlı. Tarayıcıda denendi. |
| Orta | Gönderim sürerken başka projeye geçilirse oradaki taslak silinebiliyordu | Yalnızca gönderilen metin, ait olduğu konuşmadan silinir. |
| Yüksek | İkinci incelemede: "Düzelt" düğmesi yeni konuşmada bekleyen taslağın üzerine yazıyordu | Metin taslağın altına eklenir. Tarayıcıda denendi. |
| Yüksek | İkinci incelemede: konuşmalar arasında gidip gelince seçilen dosya ve kaynak mesaj kayboluyordu | Taslakla birlikte saklanır. Tarayıcıda denendi. |
| Orta | İkinci incelemede: mikrofon izni beklenirken konuşma değişirse ses yanlış yere yazılabilirdi | Konuşma değiştiyse kayıt başlamaz. Mikrofonla elle denenmedi. |

## Kalan riskler

- Araya girilen adımın yarım yanıtı kaydedilir ama token sayısı sonraki yanıta eklenir.

## Karar

Yayına uygun.

Denemeler: [06-araya-girme-ve-sira-qa.md](06-araya-girme-ve-sira-qa.md)
