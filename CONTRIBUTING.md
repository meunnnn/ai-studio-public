# Katkı Rehberi

1. **Harici paket yok.** Sunucu yalnızca Python 3.11+ standart kütüphanesini, arayüz saf HTML/CSS/JS kullanır. Tek istisna masaüstü paketidir: `requirements-app.txt` yalnızca onu derlerken gerekir.
2. **Windows ve macOS birlikte.** Süreç, yol ve izin işleri için `platform_runtime.py` katmanını kullan.
3. **Testler ve manifest.** Göndermeden önce çalıştır:

   ```bash
   python export_public.py --manifest
   python test_public_clean.py -v
   python test_runtime_and_providers.py -v
   ```

   Yeni bir dosya eklersen adını `export_public.py` içindeki `ALLOWLIST` listesine yaz.
4. **Kişisel bilgi yok.** Tarayıcı bütün dosyalarla birlikte Git geçmişini de denetler. Commit'lerde GitHub'ın `noreply` e-postasını kullan. Ayrıca aranmasını istediğin sözcükleri `.git/info/forbidden-words` dosyasına yaz; bu dosya hiçbir zaman gönderilmez.

## Katkının lisansı

Proje çift lisanslıdır (`LICENSE`). Katkı göndererek şunları kabul edersin:

- Katkı sana aittir veya onu bu koşullarla gönderme hakkın vardır.
- Katkın PolyForm Noncommercial 1.0.0 ile dağıtılır.
- AI Studio telif sahibine, katkını ticari lisanslar dahil başka koşullarla da kullanması, değiştirmesi ve alt lisanslaması için dünya çapında, süresiz, geri alınamaz ve ücretsiz bir hak verirsin. Katkının telifi sende kalır.
