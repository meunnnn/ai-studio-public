"""AI Studio'yu başlatır. Program kodu src/, arayüz web/ klasöründedir. Seçenekler: python studio.py --help"""
import sys
from pathlib import Path

sys.path[0] = str(Path(__file__).resolve().parent / 'src')
sys.modules.pop('studio', None)
import studio

if __name__ == '__main__':
    raise SystemExit(studio.main())
