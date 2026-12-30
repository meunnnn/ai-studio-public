"""Public sürüm gizlilik, izin listesi (allowlist) ve SHA-256 manifest bütünlük testleri."""
import json, subprocess, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'src')]
import export_public


class PublicCleanTests(unittest.TestCase):
    def test_allowlist_and_zero_personal_leaks(self):
        issues = export_public.scan_directory(ROOT)
        self.assertEqual(issues, [], 'Gizlilik veya izin listesi ihlali bulundu:\n' + '\n'.join(issues))

    def test_manifest_matches_all_files(self):
        manifest_path = ROOT / export_public.MANIFEST
        self.assertTrue(manifest_path.is_file(), 'export_manifest.json eksik')
        data = json.loads(manifest_path.read_text('utf8'))
        expected_files = sorted(export_public.ALLOWLIST - {export_public.MANIFEST})
        self.assertEqual(sorted(data['files'].keys()), expected_files)
        import hashlib
        for rel, meta in data['files'].items():
            raw = (ROOT / rel).read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(), meta['sha256'], f'{rel} özeti manifest ile uyuşmuyor')

    def test_scanner_finds_planted_leaks_in_files_and_old_commits(self):
        """Tarayıcının boş yere 'temiz' demediğini kanıtlar: silinmiş dosyadaki sızıntı geçmişte yakalanmalı."""
        word = 'gizli' + 'kullanici'
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)

            def git(*args):
                subprocess.run(['git', '-C', tmp, '-c', 'user.name=Kisi', '-c', 'user.email=kisi' + '@ornek.com', *args],
                               check=True, capture_output=True, stdin=subprocess.DEVNULL)
            try:
                git('init', '-q')
            except FileNotFoundError:
                self.skipTest('git yok')
            (root / '.git/info').mkdir(exist_ok=True)
            (root / '.git/info/forbidden-words').write_text(word, 'utf8')
            (root / 'README.md').write_text('yol: C:' + r'\Users' + r'\birisi' + '\nad: X' + word.upper() + 'Y\n', 'utf8')
            git('add', '.')
            git('commit', '-qm', 'ilk')
            now = export_public.scan_directory(root)
            self.assertTrue(any('README.md:1' in i and 'yolu' in i for i in now), now)
            self.assertTrue(any('README.md:2' in i and 'sözcük' in i for i in now), now)
            self.assertFalse(any(word in i.lower() for i in now), 'Rapor sözcüğün kendisini yazmamalı')
            (root / 'README.md').write_text('temiz\n', 'utf8')
            git('add', '.')
            git('commit', '-qm', 'temizlendi')
            old = export_public.scan_history(root, export_public.forbidden_words(root))
            self.assertTrue(any(i.startswith('blob') and 'sözcük' in i for i in old), old)
            self.assertEqual(sum('kişisel kimlik' in i for i in old), 2)


if __name__ == '__main__':
    unittest.main()
