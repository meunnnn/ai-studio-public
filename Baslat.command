#!/bin/bash
# Finder'dan açılınca PATH eksik gelir; bilinen Python yerleri de denenir.
cd "$(dirname "$0")" || exit 1
export PATH="$PATH:/opt/homebrew/bin:/usr/local/bin:$HOME/.local/bin"
for version in 3.14 3.13 3.12 3.11; do
  PATH="$PATH:/Library/Frameworks/Python.framework/Versions/$version/bin"
done

for py in python3 python3.14 python3.13 python3.12 python3.11 python; do
  # macOS'un /usr/bin/python3 dosyası geliştirici araçları yoksa kurulum penceresi açar
  if [ "$(command -v "$py")" = "/usr/bin/python3" ] && [ "$(uname)" = "Darwin" ] && ! xcode-select -p >/dev/null 2>&1; then
    continue
  fi
  if "$py" -c 'import sys; sys.exit(sys.version_info < (3, 11))' >/dev/null 2>&1; then
    if "$py" studio.py --open "$@"; then exit 0; fi
    read -r -p "Kapatmak icin Enter tusuna bas..." _
    exit 1
  fi
done

echo "Python 3.11 veya uzeri bulunamadi."
echo "https://www.python.org/downloads/ adresinden kur (veya: brew install python) ve bu dosyayi yeniden ac."
read -r -p "Kapatmak icin Enter tusuna bas..." _
exit 1
