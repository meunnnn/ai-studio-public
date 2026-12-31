# Kod incelemesi: Aynı anda birden çok iş
> Tarih: 31 Aralık 2026 · Sürüm: 1.2.0 · Ortam: Windows 11, Python 3.14, Claude Code ve Codex CLI

**İncelenen:** `src/crew.py`, `src/config.py` (`set_parallel`), `src/jobs.py`  
**İnceleyenler:** kodu yazan Claude ve ondan bağımsız okuyan Codex. Codex yalnızca okudu, test çalıştırmadı. İlk incelemenin düzeltmelerini de ikinci kez okudu; o turda çıkan dört bulgunun düzeltmesi otomatik testlerle ve tarayıcıda denendi, yeniden Codex'e okutulmadı.

## Bulgular

Bu özelliğe özgü hata bulunmadı.

## Kalan riskler

- Git çalışma ağacı yerine ayrı kopyalar kullanılır. Git olmayan projelerde de çalışır ama daha çok yer kaplar.

## Karar

Yayına uygun.

Denemeler: [08-paralel-is-qa.md](08-paralel-is-qa.md)
