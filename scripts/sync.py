#!/usr/bin/env python3
"""Copy scripts/seo_fetch.py into every skill whose SKILL.md mentions it; --check only reports drift."""

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SOURCE = ROOT / "scripts" / "seo_fetch.py"


def main():
    check = "--check" in sys.argv
    canonical = SOURCE.read_bytes()
    drift = []
    for skill_md in sorted(ROOT.glob("skills/*/SKILL.md")):
        target = skill_md.parent / "scripts" / "seo_fetch.py"
        if "scripts/seo_fetch.py" not in skill_md.read_text():
            continue
        if target.exists() and target.read_bytes() == canonical:
            continue
        if check:
            drift.append(str(target.relative_to(ROOT)))
        else:
            target.parent.mkdir(exist_ok=True)
            target.write_bytes(canonical)
            print(f"synced {target.relative_to(ROOT)}")
    if drift:
        print("out of sync, run python3 scripts/sync.py:\n  " + "\n  ".join(drift))
        sys.exit(1)


if __name__ == "__main__":
    main()
