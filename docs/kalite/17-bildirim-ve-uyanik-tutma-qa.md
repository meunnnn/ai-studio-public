# QA: Bildirim ve uyanık tutma
> Tarih: 1 Ocak 2027 · Sürüm: 1.3.0 (hazırlanıyor) · Ortam: Windows 11, Python 3.14, Node 22

Panel önde değilken iş biterse, yarıda kalırsa veya kullanıcıyı beklemeye başlarsa masaüstü bildirimi çıkar. Ajanlar çalışırken bilgisayar kendiliğinden uyumaz. İkisi de Ayarlar sayfasından kapatılır.

## Otomatik testler

- `test_notifications_come_once_and_only_when_needed`: yineleme yok, panel öndeyken sessiz, kullanıcının durdurduğu iş ve ara adımlar haber edilmez, peş peşe gelenler birleşir, konuşma metni yazılmaz
- `test_computer_stays_awake_only_while_work_really_runs`: kota veya izin bekleyen iş uyanık tutmaz, iş bitince ve ayar kapanınca bırakılır
- `test_wake_helper_leaves_no_process_behind`: macOS ve Linux yardımcı süreci geride kalmaz (Windows'ta atlanır)

## Elle denenenler

| Deneme | Sonuç | Durum |
|---|---|---|
| Uyanık tutma isteği | Windows'un kendi kaydında çalışırken istek göründü, sonra kalktı. | Geçti |
| Windows bildirim simgesi | Eklendi, yenisi gelince eskisi kalktı, kapanışta silindi. | Geçti |
| Ayarları açıp kapatma | Ayarlarda doğru durum göründü. | Geçti |

## Denenmeyenler ve sınırlar

- Bildirimin ekrandaki görünüşü ve tıklayınca pencerenin öne gelmesi gözle görülmedi.
- Gerçek bir ajan işiyle baştan sona denenmedi.
- macOS ve Linux'ta çalıştırılmadı. Linux'ta notify-send ve systemd-inhibit kurulu olmalı.
- Ekranın kapanması, kilit ve elle uyutma bilerek engellenmez. Kota beklerken bilgisayar uyuyabilir.
- Modern Bekleme kullanan dizüstüler pildeyken isteği kısa sürede yok sayabilir.

## Kendin kontrol et

1. Ayarlar sayfasından Bildirimler'i kapatıp aç, deneme bildirimi çıkar.
2. Bir iş başlat, başka pencereye geç, iş bitince bildirimi bekle.
