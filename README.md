# AI Studio (Yerel Çok-Ajanlı Çalışma Paneli)

**Claude**, **Codex (GPT)** ve **Gemini** modellerini kendi bilgisayarında, aynı proje ve ortak ekip hafızası üzerinde birlikte çalıştıran yerel panel.

- **Üyelik yok, sunucu yok:** Panel yalnızca kendi bilgisayarında (`127.0.0.1`) çalışır; telefondan erişimi sen açarsan ev ağından da ulaşılır. İnternete üç durumda çıkılır: senin bağladığın yapay zekâ sağlayıcısına istek gönderirken, yeni sürüm var mı diye GitHub'a bakarken ve sen istersen ek paket indirirken. Sürüm denetiminde sana ait hiçbir bilgi gönderilmez; **Ayarlar** sayfasından kapatabilirsin.
- **Kendi LLM'ini bağla:** Var olan CLI aboneliğini (`claude`, `codex`, `agy`) veya kendi API anahtarını kullan. Tek modelle de üç modelle de çalışır.
- **Onaysız dosya değişmez:** Ajanlar kod klasörünün kopyasında çalışır. Farkı görüp onaylamadan gerçek dosyaların değişmez. İstersen paketin yalnızca bazı dosyalarını onaylarsın.
- **Kontrollü değişiklik:** JavaScript ve TypeScript projelerinde tür denetimi, kod kuralları ve testler kendiliğinden çalışır; yalnızca değişikliğin getirdiği yeni hatalar gösterilir ve ajana bir kez düzelttirilir. Kod kuralları ve testler Codex CLI'nin korumalı alanında açılır, bu yüzden Codex kurulu değilse yalnızca tür denetimi yapılır.
- **Kod değişince iş boşa gitmez:** Bekleyen bir değişiklik, başka bir değişiklik onaylanınca güncel koda uyarlanır. Panel dışında yaptığın değişiklikler de deftere yazılır.
- **Önce ve sonra ekranı:** React Native projesinde Android emülatörü ve Codex CLI kuruluysa değişikliğin ekrandaki hali onay sayfasında yan yana görünür.
- **Öneriler:** İşler sayfasındaki **Öneriler** sekmesinde **Şimdi araştır** dersen bağlı ajanlardan biri kodunu okuyup geliştirme önerir; kodda kanıtı bulunmayan öneri gösterilmez. Kendiliğinden günlük araştırma kapalı gelir, çünkü senin kotanı kullanır.
- **Anlamına göre arama:** Ajanlar ekip hafızasında ararken aynı kelimeler geçmeyen ilgili kayıtları da bulur. İsteğe bağlıdır: Ayarlar sayfasından yaklaşık 370 MB'lık model bir kez indirilir ve yalnızca bilgisayarında çalışır. Windows ve Apple işlemcili Mac'lerde kullanılabilir.
- **Günlük yedek:** Konuşmalar ve kararlar her gün veri klasöründeki `yedek` klasörüne kaydedilir, son 7 gün saklanır. Geri dönmek için uygulamayı kapatıp zip içindeki dosyaları veri klasörüne koy. API anahtarları yedeğe girmez.
- **Sesle yazma:** Mikrofon düğmesi sesini bu bilgisayarda yazıya çevirir. İlk kullanımda sorar ve yaklaşık 600 MB'lık modeli bir kez indirir. Mac'te önce Terminal'de `brew install whisper-cpp` gerekir.
- **Konuşma sürer:** Ajan aynı konuşmada önceki mesajları hatırlar. Çalışırken araya girebilir veya mesajını iş bitince gitmek üzere sıraya koyabilirsin. Okuduğu dosyalar, çalıştırdığı komutlar ve harcadığı token görünür.
- **Çalıştır, önizle, terminal:** Projenin sunucusunu ve uygulamasını tek düğmeyle aç, web uygulamasını panelin içinde önizle, projenin klasöründe komut çalıştır.
- **Kararın izi:** Bir karardan itirazına, uygulandığı değişikliğe ve test sonucuna git. Bağ ancak değişikliği yapan ajan bildirdiyse ve dosya gerçekten değiştiyse kurulur.
- **Kaldığın yer:** Döndüğünde seni bekleyen, süren ve sen yokken biten işler tek kartta durur. Panel önde değilken masaüstü bildirimi gelir, iş sürerken bilgisayar uyumaz.
- **Proje kartı:** Projeyi editöründe aç, sık kullandığın komutları tek tıkla çalıştır.
- **Ajan yetkisi:** Her proje için yalnızca okuma, düzenleme veya komut çalıştırma izni ver. Komutlar Codex'in korumalı alanında çalışır.
- **Telefondan erişim:** Aynı ev ağındaki telefonundan konuşmaları izle ve mesaj yaz. Baştan kapalıdır, ayrıntısı [güvenlik sayfasında](docs/SECURITY.md).
- **Ortak ekip defteri:** Bir modelin aldığı karar (`KARAR:`), bulduğu hata (`BULGU:`) veya itirazı (`İTİRAZ:`) diğer modellerin sonraki istemlerine eklenir.

## Uygulama olarak indir (Python gerekmez)

Bilgisayarına uygun dosyaya tıkla, indirme hemen başlar. AI Studio kendi penceresinde açılır.

| Bilgisayar | İndir |
|---|---|
| Windows 10/11 | [AI-Studio-Windows.exe](../../releases/latest/download/AI-Studio-Windows.exe) |
| Mac, M serisi işlemci | [AI-Studio-Mac-Apple-Silicon.dmg](../../releases/latest/download/AI-Studio-Mac-Apple-Silicon.dmg) |
| Mac, Intel işlemci | [AI-Studio-Mac-Intel.dmg](../../releases/latest/download/AI-Studio-Mac-Intel.dmg) |

Sürüm sayfasındaki "Source code" dosyaları uygulama değil, kaynak koddur. Mac'inin işlemcisi **Apple menüsü > Bu Mac Hakkında** ekranında yazar.

Uygulama henüz imzalı olmadığı için ilk açılışta uyarı çıkar. Yalnızca bu sayfadan indirdiğin dosyaya izin ver:

- **Windows:** "Windows bilgisayarınızı korudu" ekranında **Ek bilgi → Yine de çalıştır**.
- **Mac:** `.dmg` dosyasını aç, **AI Studio**'yu **Applications** klasörüne sürükle ve bir kez açmayı dene. Uyarıyı kapat, **Sistem Ayarları → Gizlilik ve Güvenlik** ekranının altındaki **Yine de Aç** düğmesine bas ([Apple'ın anlatımı](https://support.apple.com/en-us/102445)).

Claude, Codex veya Gemini bağlantısı uygulamanın içinde gelmez; aşağıdaki [LLM bağlama](#llm-bağlama) bölümündeki gibi kendi CLI'ni veya API anahtarını bağlarsın. Uygulama açıkken panel tarayıcıdan da kullanılabilir. Pencereyi kapatınca sunucu da kapanır; süren iş varsa önce sorar.

### Güncelleme ve önceki sürüme dönme

Yeni sürüm çıkınca sol altta, Ayarlar'ın yanında küçük bir simge belirir. Üstüne gelince yenilikleri görürsün; indirip indirmemek sana kalır. Yalnızca "zorunlu" işaretli sürümler devam etmeden önce güncelleme ister.

Bir sürüm sorun çıkarırsa **Ayarlar → Sürüm seç** ekranından öncekine dön. Uygulama paketi indirir, SHA-256 özetini doğrular, bir kez dener ve ancak çalışırsa eskisinin yerine koyar. Uygulama hiç açılmıyorsa eski paketi [sürümler sayfasından](../../releases) elle indir. Projelerin ve konuşmaların uygulamadan ayrı durduğu için silinmez.

Kaynaktan çalışan panel aynı bildirimi gösterir ama kendini değiştirmez; yeni kodu indirme sayfasından veya `git pull` ile alırsın.

## Kaynaktan, tarayıcıda çalıştır (Windows ve macOS)

Tek gereksinim **Python 3.11 veya üzeri** ([python.org](https://www.python.org/downloads/)). `pip` paketi gerekmez.

1. Bu sayfada **Code → Download ZIP** ile indir ve zip'i kalıcı bir klasöre çıkar.
2. Başlat:
   - **Windows:** `Baslat.cmd` dosyasına çift tıkla.
   - **macOS:** `Baslat.command` dosyasına çift tıkla. macOS indirilen dosyayı engellerse Terminal'de o klasöre geçip bir kez şunu çalıştır:
     ```bash
     chmod +x Baslat.command && xattr -d com.apple.quarantine Baslat.command
     ```
3. Tarayıcıda **LLM Bağla** ekranı açılır. En az bir modeli bağla, ilk projeni oluştur ve başla.

Panel `http://127.0.0.1:8765/` adresini kullanır. Bu port doluysa sıradaki boş portu seçer ve doğru adresi kendisi açar.

Sunucu arka planda çalışır. Kapatmak için sol alttaki **Ayarlar** sayfasındaki **Kapat** düğmesini kullan.

### Terminalden

macOS'ta `python` yerine `python3` yaz.

| Komut | Ne yapar |
|---|---|
| `python studio.py` | Sunucuyu bu pencerede başlatır |
| `python studio.py --open` | Gerekirse arka planda başlatır, paneli tarayıcıda açar |
| `python studio.py --stop` | Arka plandaki sunucuyu kapatır |
| `python studio.py --doctor` | Ücretsiz, salt-okunur ortam ve oturum teşhisi (`--json` eklenebilir) |
| `--port 8790` | Yukarıdakilerle birlikte başka port seçer |

## LLM bağlama

| Sağlayıcı | CLI ile (abonelik) | CLI oturumu | API anahtarı ile |
|---|---|---|---|
| Claude | [Claude Code](https://code.claude.com/docs) `claude` | `claude auth login` | Anthropic API |
| Codex / GPT | [Codex CLI](https://developers.openai.com/codex) `codex` | `codex login` | OpenAI API |
| Gemini | [Antigravity CLI](https://antigravity.google/docs) `agy` | `agy login` | Gemini API |

- **Test Et** düğmesi jeton harcamadan bağlantıyı dener ve hiçbir şeyi kaydetmez.
- API kullanımı sağlayıcı tarafından ayrıca ücretlendirilir. CLI modunda ortamda unutulmuş API anahtarları alt süreçlere geçirilmez, böylece abonelik yerine yanlışlıkla ücretli API kullanılmaz.
- API ile bağlı model sohbete, tartışmaya ve dosya önerisine katılır; bağlı kod klasörünü okuyup değiştiren işler için CLI bağlantısı gerekir.
- Google, Gemini CLI'yi kişisel hesaplarda [Haziran 2026'da Antigravity CLI ile değiştirdi](https://developers.googleblog.com/en/an-important-update-transitioning-gemini-cli-to-antigravity-cli/). Eski `gemini` komutu kurumsal hesaplar için desteklenmeye devam eder.

**Yakında:** Grok (xAI), Kimi (Moonshot AI), Ollama (yerel modeller), Perplexity ve Meta Llama.

### Hazır kurulum promptları

Kurulumu kullandığın yapay zekâ aracına yaptırmak istersen promptu ona yapıştır. **LLM Bağla** ekranındaki kopyala düğmesi klasör yolunu kendisi doldurur; buradan kopyalarsan `<KLASÖR_YOLU>` yerine indirdiğin klasörü yaz.

<details>
<summary>Claude için prompt</summary>

```text
Bilgisayarımdaki yerel AI Studio paneline ("<KLASÖR_YOLU>") seni (Claude) bağlamak istiyorum.
Güvenlik kuralları: Sohbette benden API anahtarı veya parola isteme, uzaktan betik indirme ve onayım olmadan dosya değiştirme.
Lütfen sırayla şunları yap:
1. "<KLASÖR_YOLU>" klasöründe `python3 studio.py --doctor --json` komutunu (Windows'ta `python3` yerine `python`) çalıştırıp Python, işletim sistemi ve CLI durumunu oku.
2. `claude` CLI kurulu ve oturumum açıksa bana bildir. Oturum kapalıysa `claude auth login` adımını kendim tamamlamam için yol göster. API anahtarı kullanacaksam onu sohbete değil yalnızca http://127.0.0.1:8765/#kurulum ekranına girmemi söyle.
3. Teşhiste sunucu kapalı görünüyorsa aynı klasörde `python3 studio.py --open` ile paneli başlat.
4. http://127.0.0.1:8765/#kurulum ekranında Claude kartında "Test Et" ve "Bağla ve Etkinleştir" düğmelerine basmam için bana yol göster, sonra durumu kısaca özetle.
```

</details>

<details>
<summary>Codex için prompt</summary>

```text
Bilgisayarımdaki yerel AI Studio paneline ("<KLASÖR_YOLU>") seni (Codex / GPT) bağlamak istiyorum.
Güvenlik kuralları: Sohbette benden API anahtarı veya parola isteme, uzaktan betik indirme ve onayım olmadan dosya değiştirme.
Lütfen sırayla şunları yap:
1. "<KLASÖR_YOLU>" klasöründe `python3 studio.py --doctor --json` komutunu (Windows'ta `python3` yerine `python`) çalıştırıp Python, işletim sistemi ve CLI durumunu oku.
2. `codex login status` ile CLI oturumumu kontrol et. Giriş yapılmamışsa `codex login` adımını kendim tamamlamam için yol göster. API anahtarı kullanacaksam onu sohbete değil yalnızca http://127.0.0.1:8765/#kurulum ekranına girmemi söyle.
3. Teşhiste sunucu kapalı görünüyorsa aynı klasörde `python3 studio.py --open` ile paneli başlat.
4. http://127.0.0.1:8765/#kurulum ekranında Codex kartında "Test Et" ve "Bağla ve Etkinleştir" düğmelerine basmam için bana yol göster, sonra durumu kısaca özetle.
```

</details>

<details>
<summary>Gemini için prompt</summary>

```text
Bilgisayarımdaki yerel AI Studio paneline ("<KLASÖR_YOLU>") seni (Gemini) bağlamak istiyorum.
Güvenlik kuralları: Sohbette benden API anahtarı veya parola isteme, uzaktan betik indirme ve onayım olmadan dosya değiştirme.
Lütfen sırayla şunları yap:
1. "<KLASÖR_YOLU>" klasöründe `python3 studio.py --doctor --json` komutunu (Windows'ta `python3` yerine `python`) çalıştırıp Python, işletim sistemi ve CLI durumunu oku.
2. `agy` (Antigravity CLI) kuruluysa `agy models` ile oturumumu kontrol et. Oturum kapalıysa `agy login` adımını kendim tamamlamam için yol göster. API anahtarı kullanacaksam onu sohbete değil yalnızca http://127.0.0.1:8765/#kurulum ekranına girmemi söyle.
3. Teşhiste sunucu kapalı görünüyorsa aynı klasörde `python3 studio.py --open` ile paneli başlat.
4. http://127.0.0.1:8765/#kurulum ekranında Gemini kartında "Test Et" ve "Bağla ve Etkinleştir" düğmelerine basmam için bana yol göster, sonra durumu kısaca özetle.
```

</details>

## Ekip ve roller

Sol alttaki **Ekip ve roller** ekranında her proje için hangi LLM'in hangi alanda **Ana**, **Destek**, **Yedek** veya **Kapalı** olduğunu kaydırıcılarla seçersin. Kaydettikten sonra "Role göre" seçili işler o alanın anasına gider, kotası bitince yedek devralır. Bir işte ajanı kendin seçersen o iş için senin seçimin geçerli olur.

## Klasörler

| Klasör | İçinde ne var? |
|---|---|
| [`src/`](src) | Programın kodu |
| [`web/`](web) | Ekran: sayfa, görünüm ve düğmeler |
| [`docs/`](docs) | Sürüm notları, güvenlik, katkı kuralları ve [kalite kayıtları](docs/kalite) |
| [`tests/`](tests) | Testler |
| [`tools/`](tools) | Uygulama paketleme ve gizlilik taraması |

Ana klasörde yalnızca başlatıcılar durur: `Baslat.cmd` (Windows), `Baslat.command` (Mac) ve `studio.py`.

## Verilerin nerede?

Ayarlar, konuşmalar ve anahtarlar kod klasörüne girmez; ev klasöründeki `.ai-studio-public` içinde durur. Başka bir yer seçmek için `AI_STUDIO_HOME` ortam değişkenini ayarla. Yalnızca konuşma kayıtlarını ve proje klasörlerini ayırmak için `AI_STUDIO_RECORDS` kullanılır. Ayrıntılar: [SECURITY.md](docs/SECURITY.md).

## Testler

```bash
python tests/test_public_clean.py -v
python tests/test_runtime_and_providers.py -v
```

Aynı testler GitHub Actions üzerinde Windows, macOS ve Ubuntu'da çalışır.

Masaüstü paketini kendin derlemek için: `pip install -r tools/requirements-app.txt` ve `python tools/build_app.py`. Paket `dist` klasörüne yazılır.

## Lisans

Ticari olmayan kullanım [PolyForm Noncommercial 1.0.0](LICENSE) ile ücretsizdir. Satış, SaaS veya başka ticari kullanım için telif sahibinden ayrı bir ticari lisans gerekir. PolyForm Noncommercial, OSI tanımıyla "açık kaynak" değil, kaynağı görülebilir bir lisanstır.
