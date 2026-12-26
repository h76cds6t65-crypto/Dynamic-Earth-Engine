"""3D 的每一個類別裡，存東西的名字不能和方法同名。同名的時候，沒存東西的場景會把方法當成東西來用，整個場景就做不出來。"""
import re, unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1] / 'web' / 'body3d'


def classes(s):
    """(類別名, 內容)。只看縮排兩格的方法，和這包裡每一個檔的寫法一致。"""
    for m in re.finditer(r'^export class (\w+)[^{]*\{\n(.*?)^\}', s, re.M | re.S):
        yield m[1], m[2]


class ViewNames(unittest.TestCase):
    def test_no_property_hides_a_method(self):
        bad, seen = [], 0
        for p in sorted(HERE.glob('*.js')):
            for name, body in classes(p.read_text(encoding='utf-8')):
                fn = set(re.findall(r'^  (?:async |\*|static )?\*?(\w+)\([^\n]*\) \{', body, re.M)) - {'constructor', 'if', 'for', 'while', 'switch'}
                st = set(re.findall(r'this\.(\w+) = ', body))
                seen += len(fn)
                bad += [f'{p.name} {name}.{k}' for k in sorted(fn & st)]
        self.assertGreater(seen, 100)
        self.assertEqual(bad, [])


if __name__ == '__main__':
    unittest.main()
