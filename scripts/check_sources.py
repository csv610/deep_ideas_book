#!/usr/bin/env python3
"""Dependency-free source checks for the book.

This deliberately checks TeX sources only; it does not build or inspect a PDF.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MAIN = ROOT / "deep_think.tex"
CHAPTER_DIR = ROOT / "chapters"


def source_without_comments(text: str) -> str:
    lines: list[str] = []
    for line in text.splitlines(True):
        out: list[str] = []
        i = 0
        while i < len(line):
            if line[i] == "\\" and i + 1 < len(line):
                out.extend(line[i : i + 2])
                i += 2
                continue
            if line[i] == "%":
                break
            out.append(line[i])
            i += 1
        lines.append("".join(out))
    return "".join(lines)


def fail(errors: list[str]) -> None:
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        raise SystemExit(1)


def main() -> None:
    errors: list[str] = []
    if not MAIN.exists():
        errors.append("deep_think.tex is missing")
        fail(errors)

    chapter_files = sorted(
        p for p in CHAPTER_DIR.glob("*.tex") if p.name != "chapter_template.tex"
    )
    sources = [MAIN, *chapter_files]
    text = "\n".join(p.read_text(encoding="utf-8") for p in sources)

    # Check all source inclusions and the expected sixteen main chapters.
    includes = re.findall(r"\\include\{([^}]+)\}", MAIN.read_text(encoding="utf-8"))
    included_paths = {ROOT / f"{name}.tex" for name in includes}
    for path in sorted(included_paths):
        if not path.exists():
            errors.append(f"missing included source: {path.relative_to(ROOT)}")
    main_chapters = [
        p
        for p in chapter_files
        if not p.name.startswith("appendix_") and "chapter_template" not in p.name
    ]
    if len(main_chapters) != 16:
        errors.append(f"expected 16 main chapter files, found {len(main_chapters)}")
    if not (ROOT / "frontpage.png").exists():
        errors.append("frontpage.png is missing")

    labels = re.findall(r"\\label\{([^}]+)\}", text)
    duplicates = sorted({label for label in labels if labels.count(label) > 1})
    if duplicates:
        errors.append("duplicate labels: " + ", ".join(duplicates))
    label_set = set(labels)

    for path in sources:
        raw = path.read_text(encoding="utf-8")
        if raw.count("{") != raw.count("}"):
            errors.append(f"unbalanced braces: {path.relative_to(ROOT)}")

        stack: list[str] = []
        for match in re.finditer(r"\\(begin|end)\{([^}]+)\}", raw):
            kind, environment = match.groups()
            line = raw.count("\n", 0, match.start()) + 1
            if kind == "begin":
                stack.append(environment)
            elif not stack or stack.pop() != environment:
                errors.append(
                    f"environment mismatch: {path.relative_to(ROOT)}:{line} ({environment})"
                )
                break
        if stack:
            errors.append(
                f"unclosed environment: {path.relative_to(ROOT)} ({stack[-1]})"
            )

        clean = source_without_comments(raw)
        dollar_count = 0
        i = 0
        while i < len(clean):
            if clean[i] == "\\":
                i += 2
                continue
            if clean[i] == "$":
                dollar_count += 1
            i += 1
        if dollar_count % 2:
            errors.append(f"unbalanced inline math delimiters: {path.relative_to(ROOT)}")

        for match in re.finditer(r"\\(?:ref|pageref|autoref)\{([^}]+)\}", raw):
            if match.group(1) not in label_set:
                line = raw.count("\n", 0, match.start()) + 1
                errors.append(
                    f"unresolved reference: {path.relative_to(ROOT)}:{line} ({match.group(1)})"
                )

    bibliography = ROOT / "references.bib"
    bib_entries = re.findall(
        r"^@(\w+)\{([^,]+),", bibliography.read_text(encoding="utf-8"), re.M
    )
    all_bib_keys = [key.strip() for _, key in bib_entries]
    duplicate_bib_keys = sorted(
        {key for key in all_bib_keys if all_bib_keys.count(key) > 1}
    )
    if duplicate_bib_keys:
        errors.append("duplicate bibliography keys: " + ", ".join(duplicate_bib_keys))
    bib_keys = set(all_bib_keys)
    citation_keys = {
        key.strip()
        for group in re.findall(r"\\cite\{([^}]+)\}", text)
        for key in group.split(",")
    }
    for key in sorted(citation_keys - bib_keys):
        errors.append(f"missing bibliography key: {key}")

    for placeholder in ("Book Author", "Author Name", "Fifteen chapters"):
        if placeholder in text or placeholder in (ROOT / "README.md").read_text(
            encoding="utf-8"
        ):
            errors.append(f"placeholder text remains: {placeholder}")

    fail(errors)
    print(
        f"PASS: {len(chapter_files)} chapter sources; {len(label_set)} labels; "
        f"{len(bib_keys)} bibliography keys; {len(citation_keys)} cited keys"
    )


if __name__ == "__main__":
    main()
