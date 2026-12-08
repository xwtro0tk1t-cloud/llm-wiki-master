#!/usr/bin/env python3
"""Adapt generated Markdown links to the LLM Wiki desktop preview."""
import argparse
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

LINK = re.compile(r"(?<!!)\[([^\]\n]+)\]\((<[^>\n]+>|[^)\n]+)\)")
CODE = re.compile(r"(```[\s\S]*?```|~~~[\s\S]*?~~~|`[^`\n]+`)")


def source_alias(root, target):
    if target.is_relative_to(root):
        return target.relative_to(root).as_posix()
    key = hashlib.sha256(str(target).encode()).hexdigest()[:16]
    alias = root / "raw" / "original-links" / key / target.name
    alias.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
    if alias.is_symlink():
        if alias.resolve() != target:
            raise ValueError(f"Source alias points at a different file: {alias}")
    elif alias.exists():
        raise ValueError(f"Source alias is already occupied: {alias}")
    else:
        alias.symlink_to(target)
    return alias.relative_to(root).as_posix()


def adapt_page(page, root, allowed):
    text = page.read_text(encoding="utf-8")
    header, body = "", text
    if text.startswith("---\n"):
        header, sep, rest = text[4:].partition("\n---\n")
        if not sep:
            return False
        body = rest
    existing_source_field = re.search(r"^sources:\s*(.+)$", header, re.M)
    sources = []
    if existing_source_field:
        try:
            sources = json.loads(existing_source_field[1])
        except ValueError:
            return False
        if not isinstance(sources, list) or not all(isinstance(s, str) for s in sources):
            return False
    elif re.search(r"^sources:", header, re.M):
        return False
    prior_sources = set(sources)
    wiki = root / "wiki"

    def replace(match):
        label, href = match.groups()
        parsed = urlsplit(href.strip("<>"))
        if parsed.scheme not in ("", "file") or parsed.netloc or not parsed.path:
            return match[0]
        path = Path(unquote(parsed.path))
        if not path.is_absolute():
            path = page.parent / path
        target = path.resolve()
        if target == root / "index.md" and (wiki / "index.md").exists():
            target = wiki / "index.md"
        if not target.is_file():
            return match[0]
        if target.is_relative_to(wiki) and target.suffix == ".md" and not parsed.fragment:
            return f"[[{target.relative_to(wiki).as_posix()}|{label}]]"
        if (parsed.scheme != "file" and not target.is_relative_to(root / "raw")) or parsed.fragment:
            return match[0]
        if not any(target.is_relative_to(parent) for parent in allowed):
            return match[0]
        alias = source_alias(root, target)
        if alias not in sources:
            sources.append(alias)
        return label

    parts = CODE.split(body)
    body = "".join(part if i % 2 else LINK.sub(replace, part) for i, part in enumerate(parts))
    if set(sources) != prior_sources:
        field = "sources: " + json.dumps(sources, ensure_ascii=False)
        if existing_source_field:
            header = header[:existing_source_field.start()] + field + header[existing_source_field.end():]
        else:
            header = "\n".join(part for part in (header, field) if part)
        note = "> 本页原件可从顶部 Sources（来源）打开。"
        if note not in body:
            body = f"\n{note}\n\n" + body.lstrip("\n")
    result = f"---\n{header}\n---\n{body}" if header else body
    if result == text:
        return False
    temporary = page.with_name(f".{page.name}.desktop-tmp")
    temporary.write_text(result, encoding="utf-8")
    temporary.chmod(page.stat().st_mode & 0o777)
    temporary.replace(page)
    return True


def adapt(root, pages=None):
    root = root.resolve()
    if not (root / "schema.md").is_file() or not (root / "wiki").is_dir():
        raise ValueError("An existing LLM Wiki desktop project is required")
    profile = json.loads((root / "work-review-profile.json").read_text(encoding="utf-8"))
    allowed = [root, *((root / path).resolve() for path in profile["sources"]["local_directories"])]
    wiki = root / "wiki"
    selected = sorted(wiki.rglob("*.md")) if pages is None else pages
    return sum(adapt_page(p, root, allowed) for p in selected if p.resolve().is_relative_to(wiki))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    print(json.dumps({"updated_pages": adapt(args.root)}))
