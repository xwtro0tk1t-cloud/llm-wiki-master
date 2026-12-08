#!/usr/bin/env python3
"""Archive reviewed, project-bound artifacts and scoped decisions."""
import argparse
import hashlib
import json
import os
import re
import subprocess
import tempfile
from datetime import datetime
from pathlib import Path

ID = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9-]{0,79}")
DOCUMENTS = {".md", ".txt", ".pdf", ".docx", ".pptx", ".xlsx", ".html", ".csv"}
SENSITIVE = re.compile(r"(?:^\.|credential|password|secret|private|原始取证|敏感文件返回|密钥清单|简历)", re.I)


def inside(path, roots):
    return any(path.is_relative_to(root) for root in roots)


def save(path, raw):
    path.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
    if path.is_file() and path.read_bytes() == raw:
        return
    fd, name = tempfile.mkstemp(prefix=".capture-", dir=path.parent)
    tmp = Path(name)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(raw)
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def text(path, value):
    save(path, value.encode("utf-8"))


def json_text(value):
    return json.dumps(value, ensure_ascii=False, indent=2) + "\n"


def section(path, marker, content):
    original = path.read_text(encoding="utf-8") if path.exists() else ""
    start, end = f"<!-- {marker}:start -->", f"<!-- {marker}:end -->"
    block = f"{start}\n{content.rstrip()}\n{end}"
    if start in original:
        head, _, tail = original.partition(start)
        _, found, rest = tail.partition(end)
        if not found:
            raise ValueError(f"Unclosed section in {path}")
        result = head + block + rest
    else:
        result = original.rstrip() + "\n\n" + block + "\n"
    text(path, result)


def git(root, *args):
    return subprocess.run(
        ["git", "-C", str(root), *args], text=True, capture_output=True,
        check=True, timeout=10,
    ).stdout.strip()


def bind_worktrees(declared, bases):
    bindings = {}
    for name in declared:
        tree = Path(name).resolve(strict=True)
        actual, common = git(tree, "rev-parse", "--path-format=absolute",
                             "--show-toplevel", "--git-common-dir").splitlines()
        if Path(actual).resolve() != tree or not inside(Path(common).resolve(), bases):
            raise ValueError(f"Worktree is outside the bound project repositories: {tree}")
        bindings[tree] = {"root": str(tree), "git_common_dir": common,
                          "head": git(tree, "rev-parse", "HEAD")}
    return bindings


def verify_source(source, bound):
    identity = tuple(source.get(k) for k in ("source", "project_id", "host_id"))
    if identity not in bound or not all(source.get(k) for k in ("thread", "turn", "message")):
        raise ValueError("Evidence is missing a project binding or thread/turn/message")
    if datetime.fromisoformat(source["observed_at"].replace("Z", "+00:00")).tzinfo is None:
        raise ValueError("Evidence timestamp must include a timezone")


def locate(row, bases, bindings):
    claimed = Path(row["path"])
    if not claimed.is_absolute() or claimed.suffix.lower() not in DOCUMENTS:
        return None, {}, "未纳入：文件类型或路径"
    resolved = claimed.resolve()
    roots = sorted(bindings, key=lambda p: len(p.parts), reverse=True)
    tree = next((r for r in roots if claimed.is_relative_to(r)), None)
    if tree and not resolved.is_relative_to(tree):
        return None, {}, "未纳入：文件链接超出工作树"
    if tree is None and not inside(resolved, bases):
        return None, {}, "待补：未绑定的工作树或交付目录"
    relative = claimed.relative_to(tree) if tree else claimed
    if SENSITIVE.search(relative.name) or any(
        len(part) > 0 and part.lower() in {".git", "raw", "state", "logs", ".private", "private"}
        for part in relative.parts[:-1]
    ):
        return None, {}, "未纳入：受限材料路径"
    origin = bindings[tree] if tree else {}
    if not resolved.is_file():
        return None, origin, "待补：原件路径当前不可读"
    return resolved, origin, "已定位"


def artifact(root, row, bases, bindings, objects_by_hash):
    record = {key: value for key, value in row.items()
              if key not in {"status", "worktree", "sha256", "snapshot"}}
    target, worktree, status = locate(row, bases, bindings)
    record.update(status=status, worktree=worktree)
    if target is not None and row.get("hold_reason"):
        record["status"] = "保留索引：" + row["hold_reason"]
        return record
    if not (row.get("reviewed") or row.get("archive_verified")):
        return record
    if not row.get("summary") or not row.get("locator") or not row.get("title"):
        raise ValueError("A reviewed original needs a title, summary, and locator")
    prior_sha = row.get("sha256") if row.get("status") == "已保全" else None
    expected = row.get("expected_sha256") or prior_sha
    pinned = objects_by_hash.get(expected)
    available = target is not None or status == "待补：原件路径当前不可读"
    if pinned is not None and available:
        hasher = hashlib.sha256()
        with pinned.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                hasher.update(chunk)
        if hasher.hexdigest() != expected:
            raise ValueError(f"Archived original failed its SHA-256 check: {pinned}")
        record.update(status="已保全", sha256=expected, snapshot=pinned.relative_to(root).as_posix())
        return record
    if target is None:
        return record
    objects = root / "raw" / "work-capture" / "objects"
    objects.mkdir(parents=True, mode=0o700, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix=".object-", dir=objects)
    tmp = Path(name)
    hasher = hashlib.sha256()
    try:
        with os.fdopen(fd, "wb") as dest_stream, target.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                hasher.update(chunk)
                dest_stream.write(chunk)
        digest = hasher.hexdigest()
        if expected is not None and expected != digest:
            record["status"] = "待复核：筛选后的原件内容已变化"
            return record
        dest = objects_by_hash.get(digest)
        if dest is None:
            dest = objects / f"{digest}{target.suffix.lower()}"
            tmp.replace(dest)
            objects_by_hash[digest] = dest
    finally:
        tmp.unlink(missing_ok=True)
    record.update(status="已保全", sha256=digest, snapshot=dest.relative_to(root).as_posix())
    return record


def esc(value):
    return str(value).replace("|", "／").replace("\n", " ")


def reference(src):
    return (f'{src.get("thread_title", src["thread"])} · {src["observed_at"]}\n'
            f'- 会话 `{src["thread"]}` · 回合 `{src["turn"]}` · 消息 `{src["message"]}`')


def artifact_page(row):
    key = hashlib.sha256(f'{row["path"]}:{row["sha256"]}'.encode()).hexdigest()[:16]
    return f"work-artifact-{key}.md"


def render(root, spec, records, evidence, desktop):
    batch = spec["batch"]
    work = root / "wiki" / "work-reviews"
    docs = work / f"artifacts-{batch}.md"
    decisions = work / f"decisions-{batch}.md"
    digest_page = work / f"highlights-{batch}.md"
    archived = [row for row in records if "snapshot" in row]
    archive_by_path = {row["path"]: row for row in archived}
    pages = []
    for row in archived:
        page = root / "wiki" / "sources" / artifact_page(row)
        label = Path(row["path"]).name.replace("|", "／").replace("]", "）")
        refs = json.dumps([f'[[{row["snapshot"]}|{label}]]'], ensure_ascii=False)
        branch = row["worktree"]
        body = [f"---\ntype: source\nsources: {refs}\n---", "", f'# {row["title"]}', "",
                row["summary"], "",
                "- 处理状态：" + ("已消化选定正文" if row.get("reviewed") else "原件与范围已核，正文待消化"),
                f'- 原文定位：{row["locator"]}',
                f'- 原路径：`{row["path"]}`', f'- SHA-256：`{row["sha256"]}`',
                f'- 会话来源：{reference(row["source"])}']
        if branch:
            body.append(f'- 工作树：`{branch["root"]}` · 读取时 HEAD `{branch["head"]}`；文件版本以 SHA-256 为准。')
        for item in row.get("work_refs", []):
            body.append(f'- 关联工作：[{esc(item["title"])}](../work-reviews/work-items.md) · `{item["id"]}`')
        related_decisions = [d["title"] for d in spec["directives"] if row["path"] in d.get("artifacts", [])]
        if related_decisions:
            body.append(f'- [关联指示与决策](../work-reviews/{decisions.name}) · '
                        + "、".join(related_decisions))
        original = ("- 从页面顶部 Sources 打开已固化原件。" if desktop
                    else f'- [打开已固化原件](<{(root / row["snapshot"]).as_uri()}>)')
        body += ["", original, f'- [会话文档与交付清单](../work-reviews/{docs.name})']
        text(page, "\n".join(body) + "\n")
        pages.append(page)
    manifest_ref = evidence.relative_to(root).as_posix()
    lines = ["---", f'sources: ["{manifest_ref}"]', "---", "",
             f'# {spec["project"]} · 会话文档与交付清单', "", spec["scope"], "",
             f"登记 {len(records)} 个引用；其中 {len(archived)} 个原件已固化。顶部 Sources 可查看完整目录和会话定位。", "",
             "## 已固化原件", ""]
    lines += [f'- [{esc(row["title"])}](../sources/{page.name}) · {row["source"].get("thread_title","")}'
              for row, page in zip(archived, pages)]
    lines += ["", "## 待补或待审阅", "",
              "| 原件名称 | 状态 | 会话 |", "| --- | --- | --- |"]
    lines += [f'| {esc(Path(row["path"]).name)} | {esc(row["status"])} | {esc(row["source"].get("thread_title",""))} |'
              for row in records if "snapshot" not in row]
    lines += ["", f'[重点文档要点与工作关联]({digest_page.name}) · [用户指示与决策]({decisions.name})']
    text(docs, "\n".join(lines) + "\n")
    lines = [f'# {spec["project"]} · 用户指示与决策', "", spec["scope"], "",
             "这些条目记录当时的任务、验收或决定。当前任务权限应由当前用户指令确认。", ""]
    for row in spec["directives"]:
        lines += [f'## {row["title"]}', "", f'- 类型与状态：{row["kind"]} · {row["status"]}',
                  f'- 适用范围：{row["scope"]}', f'- 内容：{row["detail"]}',
                  f'- 会话证据：{reference(row["source"])}', ""]
        for name in row.get("artifacts", []):
            if name in archive_by_path:
                original = archive_by_path[name]
                lines.append(f'- [{original["title"]}](../sources/{artifact_page(original)})')
        lines.append("")
    lines.append(f'[会话文档与交付清单]({docs.name})')
    text(decisions, "\n".join(lines) + "\n")
    lines = [f'# {spec["project"]} · 重点文档要点与工作关联', "", spec["scope"], "",
             f'按已核正文和工作 ID 关联；历史报道和专项验证的范围见各原件。 [全部归档]({docs.name})',
             ""]
    for item, page in zip(archived, pages):
        if not item.get("reviewed"):
            continue
        lines += [f'## {item["title"]}', "", item["summary"], "",
                  f'- [原件与证据](../sources/{page.name}) · {item["locator"]}']
        if item.get("work_refs"):
            links = "、".join(f'{esc(r["title"])}（{r["id"]}）' for r in item["work_refs"])
            lines.append(f'- [关联工作](work-items.md) · {links}')
        linked = [d["title"] for d in spec["directives"] if item["path"] in d.get("artifacts", [])]
        if linked:
            lines.append(f'- [关联用户指示与决策]({decisions.name}) · ' + "、".join(linked))
        lines.append("")
    text(digest_page, "\n".join(lines))
    link_docs = f"[会话文档与交付清单](wiki/work-reviews/{docs.name})"
    link_decisions = f"[用户指示与决策](wiki/work-reviews/{decisions.name})"
    link_highlights = f"[重点文档要点与工作关联](wiki/work-reviews/{digest_page.name})"
    section(root / "index.md", f"WORK-CAPTURE-{batch}",
            f"## 会话与工作树归档 · {batch}\n\n- {link_docs}\n- {link_decisions}\n- {link_highlights}")
    section(root / "log.md", f"WORK-CAPTURE-{batch}",
            f'## {batch} 工作归档\n\n- 固化 {len(archived)} 个原件与 {len(spec["directives"])} 条指示或决策。{link_docs}。')
    wiki_index = root / "wiki" / "index.md"
    for entry in (wiki_index, root / "wiki" / "overview.md"):
        if not entry.is_file():
            continue
        section(entry, f"WORK-CAPTURE-{batch}",
                f"## 会话与工作树归档\n\n- [会话文档与交付清单](work-reviews/{docs.name})\n"
                f"- [用户指示与决策](work-reviews/{decisions.name})\n"
                f"- [重点文档要点与工作关联](work-reviews/{digest_page.name})")
        pages.append(entry)
    return [docs, decisions, digest_page, *pages]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("input", type=Path)
    args = p.parse_args()
    root = args.root.resolve()
    spec = json.loads(args.input.read_text(encoding="utf-8"))
    profile = json.loads((root / "work-review-profile.json").read_text(encoding="utf-8"))
    if not ID.fullmatch(spec["batch"]) or spec["project"] != profile["project"]:
        p.error("Invalid batch or project")
    allowed = [(root / path).resolve() for path in profile["sources"]["local_directories"]]
    bindings = bind_worktrees(spec.get("worktrees", []), allowed)
    scopes = {tuple(s.get(k) for k in ("source", "project_id", "host_id"))
              for s in profile["sources"]["projects"]}
    paths = [row["path"] for row in spec["artifacts"]]
    if len(paths) != len(set(paths)):
        p.error("Duplicate artifact paths")
    for row in spec["artifacts"] + spec["directives"]:
        verify_source(row["source"], scopes)
    for row in spec["directives"]:
        if row["kind"] in ("用户指示", "用户决策") and row["source"].get("role") != "user":
            p.error("A user instruction or decision must cite a user message")
    existing_objects = root / "raw" / "work-capture" / "objects"
    objects_by_hash = {}
    for obj in sorted(existing_objects.iterdir()) if existing_objects.is_dir() else []:
        if obj.is_file() and re.fullmatch(r"[0-9a-f]{64}", obj.stem):
            objects_by_hash.setdefault(obj.stem, obj)
    records = [artifact(root, row, allowed, bindings, objects_by_hash) for row in spec["artifacts"]]
    payload = json_text({**spec, "artifacts": records})
    digest = hashlib.sha256(payload.encode()).hexdigest()
    evidence = root / "raw" / "work-capture" / "runs" / f'{spec["batch"]}-{digest[:16]}.json'
    text(evidence, payload)
    desktop = bool(profile.get("desktop_navigation"))
    pages = render(root, spec, records, evidence, desktop)
    if desktop:
        import runpy
        adapter = runpy.run_path(str(Path(__file__).with_name("desktop-links.py")))
        adapter["adapt"](root, pages)
    result = {status: sum(row["status"] == status for row in records)
              for status in sorted({row["status"] for row in records})}
    print(json.dumps({"artifacts": result, "directives": len(spec["directives"]),
                      "documents": [str(p) for p in pages[:3]], "manifest": str(evidence)},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
