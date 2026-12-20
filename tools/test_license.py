# SPDX-License-Identifier: LicenseRef-MITNC-1.0
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest

from check_license import check

ROOT = Path(__file__).resolve().parents[1]


class TestLicense(unittest.TestCase):
    def test_real_and_damaged(self):
        check(ROOT)
        with TemporaryDirectory() as tmp:
            base = Path(tmp)
            for name in ("LICENSE","README.md","THIRD_PARTY_NOTICES.md","docs/LICENSE_MIGRATION.md"):
                (base/name).parent.mkdir(exist_ok=True)
                shutil.copyfile(ROOT/name,base/name)
            check(base)
            for name,wrong in (("LICENSE",b"MIT"),("README.md",b"MIT"),
                               ("docs/UNIFIED_ENGINE_POLICY.md",b"old"),
                               ("package.json",b'{"license":"MIT"}'),
                               ("pyproject.toml",b'[project]\nlicense="MIT"'),
                               ("Cargo.toml",b'[package]\nlicense="MIT"'),
                               ("THIRD_PARTY_NOTICES.md",b"")):
                with self.subTest(name=name):
                    p = base/name
                    old = p.read_bytes() if p.exists() else None
                    p.write_bytes(wrong)
                    with self.assertRaises(ValueError):
                        check(base)
                    if old is None:
                        p.unlink()
                    else:
                        p.write_bytes(old)
            check(base)

if __name__=="__main__":
    unittest.main()
