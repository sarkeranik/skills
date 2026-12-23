#!/usr/bin/env python3
"""Checks this repository's own rules. The skill format itself is checked by skills-ref."""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
readme = (ROOT / "README.md").read_text(encoding="utf-8")
errors = []

skills = sorted(p.parent for p in (ROOT / "skills").glob("*/SKILL.md"))
prompts = sorted(p for p in (ROOT / "prompts").glob("*.md") if p.name != "README.md")
if not skills:
    errors.append("no skills found")

for skill in skills:
    result = subprocess.run([sys.executable, "-m", "skills_ref.cli", "validate", str(skill)], capture_output=True, text=True)
    if result.returncode:
        errors.append(f"{skill.name}: {(result.stdout + result.stderr).strip()}")
    text = (skill / "SKILL.md").read_text(encoding="utf-8")
    if len(text.splitlines()) >= 500:
        errors.append(f"{skill.name}: SKILL.md has 500 lines or more")
    if f"skills/{skill.name}/SKILL.md" not in readme:
        errors.append(f"{skill.name}: missing from the README table")
    if not list((ROOT / "tests" / skill.name).glob("test_*.py")):
        errors.append(f"{skill.name}: no tests")

for prompt in prompts:
    if f"prompts/{prompt.name}" not in readme:
        errors.append(f"{prompt.name}: missing from the README table")

for page in ROOT.rglob("*.md"):
    if ".git" in page.parts or "templates" in page.parts:
        continue
    for target in re.findall(r"\]\(([^)#]+)(?:#[^)]*)?\)", page.read_text(encoding="utf-8")):
        if not target.startswith(("http://", "https://")) and not (page.parent / target).exists():
            errors.append(f"{page.relative_to(ROOT)}: broken link {target}")

print("\n".join(errors) if errors else f"OK: {len(skills)} skills, {len(prompts)} prompts")
sys.exit(bool(errors))
