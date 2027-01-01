# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest

from check_license import LEGACY, RECOVERY, check

ROOT = Path(__file__).resolve().parents[1]


class TestLicense(unittest.TestCase):
    def test_real_and_damaged(self):
        check(ROOT)
        with TemporaryDirectory() as tmp:
            base = Path(tmp)
            for name in ("LICENSE",LEGACY,"README.md","THIRD_PARTY_NOTICES.md","docs/LICENSE_MIGRATION.md"):
                (base/name).parent.mkdir(exist_ok=True)
                shutil.copyfile(ROOT/name,base/name)
            check(base)
            for name,wrong in (("LICENSE",b"MIT"),("README.md",b"MIT"),
                               ("LICENSE",(ROOT/LEGACY).read_bytes()),
                               (LEGACY,b"changed"),
                               ("README.md",(ROOT/"README.md").read_bytes().replace(b"MITNC--1.1",b"MITNC--1.0")),
                               ("docs/LICENSE_MIGRATION.md",b"old"),
                               ("LATEST.json", (ROOT/"LATEST.json").read_bytes().replace(
                                   b"LicenseRef-MITNC-1.1", b"LicenseRef-MITNC-1.0")),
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

    def test_frozen_tools_and_stale_headers(self):
        with TemporaryDirectory() as tmp:
            base = Path(tmp)
            for name in ("LICENSE", LEGACY, "README.md", "THIRD_PARTY_NOTICES.md",
                         "docs/LICENSE_MIGRATION.md", "integration/i73/amr/sea_energy.py",
                         *("integration/i73/amr/" + k for k in RECOVERY)):
                (base/name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT/name, base/name)
            check(base)
            amr = base/"integration/i73/amr"
            for name in RECOVERY:
                original = (amr/name).read_bytes()
                (amr/name).write_bytes(original + b"\n")
                with self.assertRaisesRegex(ValueError, "recovery drift"):
                    check(base)
                (amr/name).write_bytes(original)
            source = amr/"sea_energy.py"
            original = source.read_bytes()
            for bad in (original.replace(b"MITNC-1.1", b"MITNC-1.0"),
                        original.replace(b"Rights-Reserved", b"other")):
                source.write_bytes(bad)
                with self.assertRaisesRegex(ValueError, "source header"):
                    check(base)

if __name__=="__main__":
    unittest.main()
