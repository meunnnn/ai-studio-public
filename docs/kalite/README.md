# Kalite kayıtları

1.2.0 ve sonrasının her özelliği için iki dosya var: ne denendiğini anlatan QA kaydı ve kod incelemesi. Denenmeyenler de açıkça yazılıdır.

| Özellik | QA | Kod incelemesi |
|---|---|---|
| İnternette arama ve sayfa okuma | [QA](01-internet-qa.md) | [İnceleme](01-internet-kod-inceleme.md) |
| Çalıştır düğmesi | [QA](02-calistir-qa.md) | [İnceleme](02-calistir-kod-inceleme.md) |
| Ajan yetkisi ve komut çalıştırma | [QA](03-ajan-yetkisi-qa.md) | [İnceleme](03-ajan-yetkisi-kod-inceleme.md) |
| Süren konuşma | [QA](04-suren-konusma-qa.md) | [İnceleme](04-suren-konusma-kod-inceleme.md) |
| Tek ajanlı hızlı görev | [QA](05-hizli-gorev-qa.md) | [İnceleme](05-hizli-gorev-kod-inceleme.md) |
| Araya girme ve "Bitince gönder" | [QA](06-araya-girme-ve-sira-qa.md) | [İnceleme](06-araya-girme-ve-sira-kod-inceleme.md) |
| Satır yorumu ve önceki sürümler | [QA](07-satir-yorumu-ve-surumler-qa.md) | [İnceleme](07-satir-yorumu-ve-surumler-kod-inceleme.md) |
| Aynı anda birden çok iş | [QA](08-paralel-is-qa.md) | [İnceleme](08-paralel-is-kod-inceleme.md) |
| Canlı adım listesi | [QA](09-canli-adimlar-qa.md) | [İnceleme](09-canli-adimlar-kod-inceleme.md) |
| Token göstergesi | [QA](10-token-sayaci-qa.md) | [İnceleme](10-token-sayaci-kod-inceleme.md) |
| Panel içi terminal | [QA](11-terminal-qa.md) | [İnceleme](11-terminal-kod-inceleme.md) |
| Uygulama önizlemesi | [QA](12-onizleme-qa.md) | [İnceleme](12-onizleme-kod-inceleme.md) |
| Telefondan erişim | [QA](13-telefon-qa.md) | [İnceleme](13-telefon-kod-inceleme.md) |
| Kapanabilen sol menü ve takılan testler (1.3.0) | [QA](14-menu-ve-takilan-test-qa.md) | [İnceleme](14-menu-ve-takilan-test-kod-inceleme.md) |
| Proje kartı (1.3.0) | [QA](15-proje-karti-qa.md) | [İnceleme](15-proje-karti-kod-inceleme.md) |
| Sağ panel (1.3.0) | [QA](16-sag-panel-qa.md) | [İnceleme](16-sag-panel-kod-inceleme.md) |
| Bildirim ve uyanık tutma (1.3.0) | [QA](17-bildirim-ve-uyanik-tutma-qa.md) | [İnceleme](17-bildirim-ve-uyanik-tutma-kod-inceleme.md) |
| Ayarlar sayfası ve Kararın izi verisi (1.3.0) | [QA](18-ayarlar-ve-karar-izi-qa.md) | [İnceleme](18-ayarlar-ve-karar-izi-kod-inceleme.md) |
| Kaldığım yer ve Kararın izi ekranı (1.3.0) | [QA](19-kaldigim-yer-ve-karar-izi-qa.md) | [İnceleme](19-kaldigim-yer-ve-karar-izi-kod-inceleme.md) |
| Gerçek iş denemesi (1.3.0) | [QA](20-gercek-is-denemesi-qa.md) | [İnceleme](20-gercek-is-denemesi-kod-inceleme.md) |
| Tasarım sadeleştirme | [QA](21-tasarim-sadelestirme-qa.md) | [İnceleme](21-tasarim-sadelestirme-kod-inceleme.md) |

## İncelemede bulunup değiştirilmeyen

- Bağlı klasördeki son dosya da dışarıdan silinirse panel bunu deftere yazmaz. Boş görünen klasör çoğu zaman geçici olarak okunamayan bir eşitleme klasörüdür; yanlış "hepsi silindi" kaydı daha zararlı olur.
