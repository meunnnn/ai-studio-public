# QA: İnternette arama ve sayfa okuma
> Tarih: 31 Aralık 2026 · Sürüm: 1.2.0 · Ortam: Windows 11, Python 3.14, Claude Code ve Codex CLI

Mesajda bağlantı veya araştırma isteği varsa ajanlar arama yapıp sayfa okuyabilir. Mesaj kutusundaki "İnternet açık" etiketinden kapatılır.

## Otomatik testler

- `test_web_access_only_when_allowed`: izin yokken arama araçları kapalı, izin varken yalnızca o işte açık

## Elle denenenler

| Deneme | Sonuç | Durum |
|---|---|---|
| Claude ve Codex'e herkese açık bir projenin sürüm sayfasını inceletme | Yaklaşık 3 dakikada kaynak bağlantılı rapor geldi. Beş madde gerçek sürüm notlarıyla karşılaştırıldı, hepsi doğruydu. | Geçti |

## Denenmeyenler ve sınırlar

- Gemini ile denenmedi, kotası doluydu.

## Kendin kontrol et

1. Mesaja bir bağlantı yaz, "İnternet açık" etiketinin çıktığını gör.
2. Etiketi kapatıp gönder, ajanın sayfayı açmadığını gör.
