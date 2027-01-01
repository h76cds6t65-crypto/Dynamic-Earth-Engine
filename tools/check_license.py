# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Offline release check for the project root, never for vendored materials."""
import hashlib
import json
from pathlib import Path
import sys

PIN = "456243ea8165e06e29e410651f94ebc67f39d3a7daefaaa6b21becd4493fc603"
IDENTIFIER = "LicenseRef-MITNC-1.1"
UPSTREAM = "8dea197056e82416279401cd7223d6ff8ad0f198"
LEGACY = "LICENSES/LicenseRef-MITNC-1.0.txt"
LEGACY_PIN = "10b5cba066053746469394d0ccc3bf7497334dd1963dde1a70d914773062fb08"
# The original Sea manifest authenticates the entire file, including comments.
RECOVERY = {
    "restore_amr.py": "04b7e68d3cd7f65497b69af89015695e5968b4d8885d13ccf064941a3f852d19",
    "restore_front.py": "adfe6704c2fc589f6157524a096e9c10f85244f48c49701b7e160e721e86f691",
    "restore_sea.py": "cfc3cca57bc985149b9eca764a3cee7fdf237f4eab148b5a099b66ad8aacf632",
}


def check(root):
    def need(ok, name):
        if not ok:
            raise ValueError(name)
    def file(name):
        p = root/name
        need(p.is_file() and not p.is_symlink(), name)
        return p

    need(hashlib.sha256(file("LICENSE").read_bytes()).hexdigest() == PIN, "LICENSE drift")
    need(hashlib.sha256(file(LEGACY).read_bytes()).hexdigest() == LEGACY_PIN, "legacy license")
    text = file("README.md").read_text(encoding="utf-8")
    for phrase in ("SPDX-License-Identifier: " + IDENTIFIER, "(LICENSE)", "MITNC--1.1-",
                   "MIT + No Capture License", "Rights-Reserved: TDM reserved",
                   "THIRD_PARTY_NOTICES.md", "docs/LICENSE_MIGRATION.md"):
        need(phrase in text, "README lacks " + phrase)
    need("MITNC--1.0" not in text and "NO CLAUDE" not in text.upper(), "stale README")
    need("license-mit-" not in text.lower(), "MIT badge drift")
    need(UPSTREAM in file("THIRD_PARTY_NOTICES.md").read_text(encoding="utf-8"), "notices")
    note = file("docs/LICENSE_MIGRATION.md").read_text(encoding="utf-8")
    need(all(s in note for s in (PIN, IDENTIFIER, UPSTREAM, LEGACY, LEGACY_PIN)),
         "migration record drift")
    policy = root/"docs/UNIFIED_ENGINE_POLICY.md"
    if policy.exists():
        body = file("docs/UNIFIED_ENGINE_POLICY.md").read_text(encoding="utf-8")
        need(IDENTIFIER in body and "2(d)" in body, "restored policy drift")
    if (root/"LATEST.json").exists():
        meta = json.loads(file("LATEST.json").read_bytes())["license"]
        need((meta["id"], meta["sha256"], meta["upstream"], meta["file"]) ==
             (IDENTIFIER, PIN, UPSTREAM, "LICENSE"), "handoff drift")
    amr = root/"integration/i73/amr"
    if amr.exists():
        for name, digest in RECOVERY.items():
            data = file("integration/i73/amr/" + name).read_bytes()
            need(hashlib.sha256(data).hexdigest() == digest, "recovery drift " + name)
    # Check explicit project headers only. Leave upstream notices and data alone.
    for folder in ("tools", "integration/i73", "games/shanhe-v1"):
        for src in (root/folder).rglob("*"):
            if src.suffix not in (".py", ".cjs") or src.is_symlink() or not src.is_file():
                continue
            if src.parent == amr and src.name in RECOVERY:
                continue
            with src.open("rb") as stream:
                line, rights = stream.readline().strip(), stream.readline().strip()
            prefix = b"// " if src.suffix == ".cjs" else b"# "
            if line.startswith(prefix + b"SPDX-License-Identifier: LicenseRef-MITNC"):
                need(line == prefix + b"SPDX-License-Identifier: " + IDENTIFIER.encode()
                     and rights.startswith(prefix + b"Rights-Reserved: TDM reserved"),
                     "source header " + str(src))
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
