# QA: Gerçek iş denemesi
> Tarih: 1 Ocak 2027 · Sürüm: 1.3.0 · Ortam: Windows 11, Python 3.14, Node 22

Gerçek bir React Native uygulamasının kopyasında, gerçek Claude ve Codex ile iki iş baştan sona yapıldı. Asıl proje klasörüne dokunulmadı.

| İş | Sonuç | Durum |
|---|---|---|
| Claude, Görev: bir kararı uygula | Dört dosya değişti, UYGULANDI satırını ajan kendisi yazdı, bağ doğru kuruldu. | Geçti |
| Aynı konuşmada ikinci mesaj | Öneri yenilendi, bağ yeni sürüme taşındı, testler geçti. | Geçti |
| Onay | Dosyalar kopyada değişti, karar "Uygulandı" oldu. | Geçti |
| Claude ve Codex, Autopilot | Plan, geliştirme, kod inceleme ve QA yaklaşık 4,5 dakikada bitti. Bağı Codex'in bildirimi kurdu. | Geçti |
| Uyanık tutma | Ajan çalışırken etkindi. | Geçti |

## Otomatik testler

- `test_answer_without_edits_keeps_what_the_change_says`

## Denenmeyenler ve sınırlar

- Değişen uygulama telefonda veya emülatörde açılmadı, yalnızca testleri çalıştı.
- Gemini ile, macOS'ta ve Linux'ta gerçek iş yapılmadı.
- Masaüstü bildirimi ekranda gözle görülmedi.
