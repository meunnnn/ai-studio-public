# Kod incelemesi: Ajan yetkisi ve komut çalıştırma
> Tarih: 31 Aralık 2026 · Sürüm: 1.2.0 · Ortam: Windows 11, Python 3.14, Claude Code ve Codex CLI

**İncelenen:** `src/terminal.py`, `src/platform_runtime.py` (`trusted_client`), `src/studio.py` (`known`), `src/config.py`  
**İnceleyenler:** kodu yazan Claude ve ondan bağımsız okuyan Codex. Codex yalnızca okudu, test çalıştırmadı. İlk incelemenin düzeltmelerini de ikinci kez okudu; o turda çıkan dört bulgunun düzeltmesi otomatik testlerle ve tarayıcıda denendi, yeniden Codex'e okutulmadı.

## Bulgular

| Önem | Sorun | Sonuç |
|---|---|---|
| Yüksek | Windows'ta korumalı alan 127.0.0.1 bağlantısını kesmiyor. Ajanın komutu veya yazdığı test panele bağlanıp kendi değişikliğini onaylayabilirdi | Panel bağlanan sürecin sahibine bakar, başka veya kısıtlı kimliği reddeder. |
| Yüksek | Güvenlik duvarı kapalıyken komutlar internete çıkabiliyordu | Duvarın üç profili de açık değilse komut izni verilmez. |

## Kalan riskler

- Korumalı alan diskin geri kalanının okunmasını engellemez.
- Komutlar panel dışındaki yerel sunuculara ulaşabilir.

## Karar

Yayına uygun.

Denemeler: [03-ajan-yetkisi-qa.md](03-ajan-yetkisi-qa.md)
