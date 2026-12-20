# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Offline release check for the project root, never for vendored materials."""
import hashlib
import json
from pathlib import Path
import sys

PIN = "10b5cba066053746469394d0ccc3bf7497334dd1963dde1a70d914773062fb08"
IDENTIFIER = "LicenseRef-MITNC-1.0"


def check(root):
    def need(ok, name):
        if not ok:
            raise ValueError(name)
    def file(name):
        p = root/name
        need(p.is_file() and not p.is_symlink(), name)
        return p

    need(hashlib.sha256(file("LICENSE").read_bytes()).hexdigest() == PIN, "LICENSE drift")
    text = file("README.md").read_text(encoding="utf-8")
    for phrase in ("SPDX-License-Identifier: " + IDENTIFIER, "(LICENSE)",
                   "THIRD_PARTY_NOTICES.md", "docs/LICENSE_MIGRATION.md"):
        need(phrase in text, "README lacks " + phrase)
    need("license-mit-" not in text.lower(), "MIT badge drift")
    need(file("THIRD_PARTY_NOTICES.md").stat().st_size > 0, "empty notices")
    note = file("docs/LICENSE_MIGRATION.md").read_text(encoding="utf-8")
    need(PIN in note and IDENTIFIER in note, "migration record drift")
    policy = root/"docs/UNIFIED_ENGINE_POLICY.md"
    if policy.exists():
        need(IDENTIFIER in policy.read_text(encoding="utf-8"), "restored policy drift")
    if (root/"package.json").exists():
        package = json.loads(file("package.json").read_bytes())
        need(package.get("license") == "SEE LICENSE IN LICENSE", "npm license")
    if (root/"Cargo.toml").exists() or (root/"pyproject.toml").exists():
        import tomllib
        if (root/"Cargo.toml").exists():
            pkg = tomllib.loads(file("Cargo.toml").read_text(encoding="utf-8")).get("package")
            if pkg is not None:
                need("license" not in pkg and pkg.get("license-file") == "LICENSE", "Cargo license")
        if (root/"pyproject.toml").exists():
            pkg = tomllib.loads(file("pyproject.toml").read_text(encoding="utf-8")).get("project")
            if pkg is not None:
                need(pkg.get("license") == IDENTIFIER and "LICENSE" in pkg.get("license-files", []),
                     "Python project license")


if __name__ == "__main__":
    check(Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[1])
    print("PASS root license, declarations and notices. Review third-party rights separately.")
