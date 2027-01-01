# QA: Kaldığım yer ve Kararın izi ekranı
> Tarih: 1 Ocak 2027 · Sürüm: 1.3.0 (hazırlanıyor) · Ortam: Windows 11, Python 3.14, Node 22

Yeni konuşma ekranında tek kart, seni bekleyenleri, sürenleri ve sen yokken olanları gösterir. Bir karardan itirazına, değişikliğine ve kontrol sonucuna gidilir.

## Otomatik testler

- Bağ verisi: `test_a_decision_is_tied_only_to_changes_that_carry_it`, `test_split_and_renewed_changes_keep_an_honest_trail`
- Ekranların otomatik tarayıcı testi yok, aşağıdakiler tarayıcıda denendi.

## Tarayıcıda denenenler

Örnek kayıtlarla, ajan çalıştırmadan.

| Deneme | Sonuç | Durum |
|---|---|---|
| Bir saat uzak kalıp dönme | Bekleyen onay, devir, biten işler ve yeni kararlar göründü. | Geçti |
| Kartı görmeden yeniden uzaklaşma | Eski haberler korundu. | Geçti |
| Gördüm | Haberler kalktı, bekleyen iş kaldı. | Geçti |
| Öneri yenilenince kart | Düğme yeni öneriyi açtı. | Geçti |
| Kararın izi | Önceki hali, itiraz, dosyalar, eksik dosya, onay ve test sonucu göründü. | Geçti |
| Bağı olmayan karar | "Bağ yok" yazdı. | Geçti |
| 375 piksel genişlik | Yana taşma yok, gönder düğmesi göründü. | Geçti |

## Denenmeyenler ve sınırlar

- Gerçek telefonda ve gerçek bir ajan işiyle denenmedi.
- Son görülme zamanı tarayıcıda tutulur, telefon ve bilgisayar ayrı sayılır.
- Uzaklaşma 15 dakikadan sonra sayılır.

## Kendin kontrol et

1. Paneli 15 dakikadan uzun kapalı tut, açınca yeni konuşma ekranına bak.
2. İşler, Kararlar bölümünde bir kararın İzi gör düğmesine bas.
