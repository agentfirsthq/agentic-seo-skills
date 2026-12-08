#!/usr/bin/env python3
"""Validate every skill: frontmatter, required sections, links, and that the README and marketplace list each skill."""

import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
NAME = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
REQUIRED_SECTIONS = ["## Steps", "## Output"]


def frontmatter(text):
    match = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not match:
        return None, text
    fields, current = {}, None
    for line in match.group(1).splitlines():
        if re.match(r"^\S[^:]*:", line):
            key, _, value = line.partition(":")
            current = key.strip()
            fields[current] = value.strip().strip('"')
        elif current == "metadata" and ":" in line:
            key, _, value = line.strip().partition(":")
            fields[f"metadata.{key.strip()}"] = value.strip().strip('"')
    return fields, text[match.end():]


def main():
    errors = []
    readme = (ROOT / "README.md").read_text()
    market = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text())
    listed = {p: {pathlib.Path(s).name for s in plugin.get("skills", [])}
              for plugin in market["plugins"] for p in [plugin["name"]]}
    all_listed = set().union(*listed.values())
    skills = sorted(ROOT.glob("skills/*/SKILL.md"))
    for path in skills:
        folder = path.parent.name
        where = f"skills/{folder}/SKILL.md"
        text = path.read_text()
        fields, body = frontmatter(text)
        if fields is None:
            errors.append(f"{where}: no frontmatter")
            continue
        name, desc = fields.get("name", ""), fields.get("description", "")
        if name != folder:
            errors.append(f"{where}: name '{name}' differs from folder")
        if not NAME.match(name) or len(name) > 64:
            errors.append(f"{where}: bad name '{name}'")
        if not desc or len(desc) > 1024:
            errors.append(f"{where}: description empty or over 1024 chars ({len(desc)})")
        if "<" in desc or ">" in desc:
            errors.append(f"{where}: description contains angle brackets")
        if "Use when" not in desc:
            errors.append(f"{where}: description lacks 'Use when'")
        if fields.get("license") != "MIT":
            errors.append(f"{where}: license must be MIT")
        for section in REQUIRED_SECTIONS:
            if not re.search(rf"^{re.escape(section)}\s*$", body, re.M):
                errors.append(f"{where}: missing section '{section}'")
        if len(text.splitlines()) > 500:
            errors.append(f"{where}: over 500 lines")
        for link in re.findall(r"\]\((?!https?://|#)([^)#\s]+)", body):
            if not (path.parent / link).exists():
                errors.append(f"{where}: broken link {link}")
        for script in set(re.findall(r"scripts/[\w.-]+\.py", body)):
            if not (path.parent / script).exists():
                errors.append(f"{where}: references missing {script}")
        if f"skills/{folder})" not in readme and f"skills/{folder}/" not in readme:
            errors.append(f"README.md: skill {folder} not listed")
        if folder not in all_listed:
            errors.append(f".claude-plugin/marketplace.json: skill {folder} not in any plugin")
    for name in all_listed - {p.parent.name for p in skills}:
        errors.append(f".claude-plugin/marketplace.json: lists missing skill {name}")
    for doc in ROOT.glob("*.md"):
        for link in re.findall(r"\]\((?!https?://|#)([^)#\s]+)", doc.read_text()):
            if not (ROOT / link).exists():
                errors.append(f"{doc.name}: broken link {link}")
    for doc in (ROOT / "docs").glob("*.md"):
        for link in re.findall(r"\]\((?!https?://|#)([^)#\s]+)", doc.read_text()):
            if not (doc.parent / link).exists():
                errors.append(f"docs/{doc.name}: broken link {link}")
    if errors:
        print("\n".join(errors))
        sys.exit(1)
    print(f"ok: {len(skills)} skills")


if __name__ == "__main__":
    main()
