# QA: Ajan yetkisi ve komut çalıştırma
> Tarih: 31 Aralık 2026 · Sürüm: 1.2.0 · Ortam: Windows 11, Python 3.14, Claude Code ve Codex CLI

Her proje için "yalnızca oku", "düzenle" veya "komut da çalıştır" seçilir. Komutlar korumalı alanda çalışır.

## Otomatik testler

- `test_commands_only_where_the_user_allowed_them`: yetki düzeyleri, araç anahtarı, güvenlik duvarı kapalıyken ret
- `test_sandboxed_commands_cannot_use_the_panel`: kısıtlı kimlik, başka kullanıcı, sahibi bulunamayan bağlantı

## Elle denenenler

| Deneme | Sonuç | Durum |
|---|---|---|
| Claude ve Codex'e testleri çalıştırıp iki hatayı düzelttirme | İkisi de testleri çalıştırdı, düzeltti, yeniden çalıştırdı. Toplam 38,6 saniye. | Geçti |
| Korumalı alandan internete çıkma | `EACCES` ve `ENETUNREACH` ile kesildi. | Geçti |
| Korumalı alandan panele bağlanma, düzeltmeden önce | Panel yanıt verdi. Açık bulundu. | Kaldı |
| Aynı deneme, düzeltmeden sonra | Okuma ve yazma istekleri 403 aldı. | Geçti |
| Panele Chrome, Edge ve uygulama içi tarayıcıyla girme | Üçünde de normal açıldı. | Geçti |

## Denenmeyenler ve sınırlar

- macOS ve Linux'ta korumalı alanın yerel adresi kapattığı varsayılır, bu makinede denenemedi.

## Kendin kontrol et

1. Proje menüsünden Ajan yetkisi'ni aç, düzeyi değiştir.
2. Windows Güvenlik Duvarı kapalıyken komut izninin verilmediğini gör.
