# QA: Kapanabilen sol menü ve takılan testler
> Tarih: 1 Ocak 2027 · Sürüm: 1.3.0 (hazırlanıyor) · Ortam: Windows 11, Python 3.14, Node 22

Sol menü gizlenip geri açılır, seçim hatırlanır. Süresi dolan kontrol artık "çalışmadı" ile karışmaz, ajan da takılan komutu olduğu gibi yinelemez.

## Otomatik testler

- `test_menu_can_be_hidden_in_the_real_app`: menü düğmeleri asıl uygulamada var, üst menü çubuğu yalnızca test ortamında
- `test_a_check_that_never_ends_is_not_a_pass`: bitmeyen kontrol geçti sayılmaz, taban ölçümü olarak saklanmaz

## Elle denenenler

| Deneme | Sonuç | Durum |
|---|---|---|
| Menüyü gizle, sayfayı yenile | Menü kapalı geldi, düğmeyle geri açıldı. | Geçti |
| Klavye odağı | Gizleyince açma düğmesine, açınca gizleme düğmesine geçti. | Geçti |
| Telefon genişliği (375 px), menü gizliyken | Üstteki menü düğmesi eskisi gibi çalıştı, odak proje düğmesine geçti. | Geçti |
| Takılan gerçek bir React Native test takımı, korumalı alanda | Düzeltmeden önce süre dolana kadar kapanmadı. Düzeltmeden sonra 246 test 20 saniyede bitti. | Geçti |

## Takılmanın nedeni

Neden korumalı alan değildi, aynı testler dışarıda da takıldı. Testler sahte saat kullanırken React Native'in durum çubuğu bir `setImmediate` kaydı açıyor, sonraki test bu sahte kaydı gerçek `clearImmediate` ile siliyordu. Node'un sayacı bozuluyor ve jest'in beklediği `setImmediate` hiç çalışmıyordu. Düzeltme projenin testindedir: `jest.useFakeTimers({ doNotFake: ['setImmediate', 'clearImmediate'] })`. `--watchman=false` bu sorunu çözmez.

## Denenmeyenler ve sınırlar

- macOS'ta elle denenmedi.
- Panel takılmanın nedenini kendisi bulmaz, yalnızca açıkça söyler.

## Kendin kontrol et

1. Sol üstteki düğmeyle menüyü gizle, uygulamayı kapatıp aç.
