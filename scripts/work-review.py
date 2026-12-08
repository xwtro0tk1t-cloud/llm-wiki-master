"""Publish an evidence-indexed review to an existing local wiki."""
import argparse
from datetime import datetime
import hashlib
import html
import json
import os
import re
import runpy
import subprocess
import sys
from tempfile import NamedTemporaryFile
from pathlib import Path

ID = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9-]{0,95}")


def write(path, content, private=False):
    path.parent.mkdir(mode=0o700 if private else 0o755, parents=True, exist_ok=True)
    if path.exists() and path.read_text(encoding="utf-8") == content:
        return
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as handle:
        temporary = Path(handle.name)
        try:
            handle.write(content)
            handle.close()
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


def json_text(value):
    return json.dumps(value, ensure_ascii=False, indent=2) + "\n"


def parse_timestamp(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def replace_section(path, marker, body):
    old = path.read_text(encoding="utf-8") if path.exists() else ""
    start, end = f"<!-- {marker}:start -->", f"<!-- {marker}:end -->"
    section = f"{start}\n{body.rstrip()}\n{end}"
    if start in old:
        before, _, tail = old.partition(start)
        _, found, after = tail.partition(end)
        if not found:
            raise ValueError(f"Unclosed section in {path}")
        write(path, before + section + after)
    else:
        write(path, old.rstrip() + "\n\n" + section + "\n")


def evidence_index(review, raw, workspace):
    lines = ["# 证据索引", "", review["scope"], "", review["scope_note"], "",
             f"[本轮保全的会话摘录与定位](<{raw.as_uri()}>)", ""]
    for row in review["items"]:
        lines.extend([f'## {row["id"]} · {row["title"]}', ""])
        for source in row["sources"]:
            lines.extend([
                f'- {source["thread_title"]} · {source["observed_at"]}',
                f'  - 会话 `{source["thread_id"]}`',
                f'  - 回合 `{source["turn_id"]}`，消息 `{source["message_id"]}`',
                f'  - 摘录：{source["excerpt"]}',
            ])
        for name in row["files"]:
            path = (workspace / name).resolve()
            if workspace not in path.parents:
                raise ValueError(f"Evidence escapes the project root: {name}")
            if path.is_file():
                sha = hashlib.sha256(path.read_bytes()).hexdigest()
                lines.append(f"- [{path.name}](<{path.as_uri()}>) · SHA256 `{sha}`")
            else:
                lines.append(f"- 未找到原文件 · {name}")
        lines.append("")
    history = review.get("view") == "history"
    lines.extend(["## 会话读取覆盖", "",
                  "| 会话 | 本期独有回合 | 可见结论消息 | 来源与读取范围 |" if history
                  else "| 会话 | 本周回合 | 可见结论消息 |",
                  "| --- | ---: | ---: | --- |" if history else "| --- | ---: | ---: |"])
    for row in review["coverage"]:
        values = [row["title"].replace("|", " / "),
                  "定向回读" if row["turns"] is None else str(row["turns"]),
                  "定向回读" if row["final_answers"] is None else str(row["final_answers"])]
        if history:
            kind = row.get("note", "").replace("|", " / ")
            values.append(f'{kind} · `{row["id"]}`')
        lines.append("| " + " | ".join(values) + " |")
    return "\n".join(lines) + "\n"


def update_weekly_index(root, reviews):
    weekly = [value for value in reviews if re.fullmatch(r"\d{4}-W(?:0[1-9]|[1-4]\d|5[0-3])", value["period"])]
    if not weekly:
        return []
    index = root / "wiki" / "work-reviews" / "weekly-index.md"
    identifier = "周报归档"
    lines = [f"# {identifier}", "", "每期保留覆盖时间、工作汇总和证据；周中快照按其截止时间阅读。", ""]
    for entry in weekly:
        period = entry["period"]
        lines.append(f'- [{period} 周报]({period}.md) · {entry["scope"]} · [证据]({period}-evidence.md)')
    write(index, "\n".join(lines) + "\n")
    changed = [index]
    for page in (root / "wiki" / "index.md", root / "wiki" / "overview.md"):
        if page.is_file():
            replace_section(page, "WEEKLY-INDEX", "## 周报归档\n\n- [查看各期周报](work-reviews/weekly-index.md)")
            changed.append(page)
    return changed


def render_default(profile, view, path, reports):
    escape = html.escape
    title = escape(profile["title"])
    prefix = escape(view["scope"])
    panels = []
    for label in profile["audiences"]:
        details = "".join(
            f'<section><h3>{escape(row["title"])}</h3>'
            f'<p><strong>{escape(row["status"])}</strong> · {escape(row["summary"])}</p>'
            f'<p>{escape(row["next"])}</p></section>'
            for row in view["items"]
        )
        panels.append(f"<article><h2>{escape(label)}</h2>{details}</article>")
    period = view["period"]
    links = [
        (reports / f"{period}.md", "本期报告"),
        (reports / f"{period}-evidence.md", "证据索引"),
        (reports / "weekly-index.md", "周报归档"),
    ]
    navigation = " · ".join(
        f'<a href="{escape(Path(os.path.relpath(target, path.parent)).as_posix())}">{label}</a>'
        for target, label in links if target.is_file()
    )
    write(path, '<!doctype html><html lang="zh-CN"><meta charset="utf-8">'
          '<meta name="viewport" content="width=device-width, initial-scale=1">'
          f'<title>{title}</title><style>body{{font:16px system-ui;max-width:76rem;'
          'margin:2rem auto;padding:0 1rem;color:#172033;background:#f7f9fc}'
          'section{background:white;padding:.65rem 1rem;margin:1rem 0;border-radius:.6rem}'
          f"</style><main><h1>{title}</h1><p>{prefix}</p>"
          f"<nav>{navigation}</nav>{''.join(panels)}</main></html>")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("input", type=Path, help="Reviewed work records and evidence references")
    parser.add_argument("--build-dashboard", action="store_true",
                        help="Run the trusted builder in an existing dashboard profile")
    args = parser.parse_args()
    root = args.root.resolve()
    if not (root / ".wiki-schema.md").is_file():
        parser.error("initialize the wiki first")
    review = json.loads(args.input.read_text(encoding="utf-8"))
    profile = json.loads((root / "work-review-profile.json").read_text(encoding="utf-8"))
    if review["project"] != profile["project"]:
        parser.error("review is for a different project")
    period = review["period"]
    if not ID.fullmatch(period):
        parser.error("invalid period")
    observed = parse_timestamp(review["as_of"])
    if observed.tzinfo is None:
        parser.error("as_of must include a time zone")
    previous = root / "wiki" / "work-reviews" / f"{period}.json"
    if previous.is_file():
        old = json.loads(previous.read_text(encoding="utf-8"))
        if "as_of" in old and parse_timestamp(old["as_of"]) > observed:
            parser.error("a newer review already exists for this period")
    ids = [row["id"] for row in review["items"]]
    if len(ids) != len(set(ids)) or not all(map(ID.fullmatch, ids)):
        parser.error("invalid period or duplicate work item IDs")
    if not all(row["sources"] or row["files"] for row in review["items"]):
        parser.error("every work item needs a source")
    if profile["dashboard"]["mode"] not in ("existing", "default"):
        parser.error("unsupported dashboard mode")
    view = review.get("view", "current")
    dashboard = profile["dashboard"]
    if view not in ("current", "history"):
        parser.error("unsupported review view")
    if view == "history" and dashboard["mode"] == "existing" and not dashboard.get("history_input"):
        parser.error("configure dashboard.history_input for history reviews")
    project_root = (root / review["project_root"]).resolve()
    local_roots = [(root / path).resolve() for path in profile["sources"]["local_directories"]]
    if not any(project_root.is_relative_to(path) for path in local_roots):
        parser.error("project_root must be in a configured local directory")
    build_command = None
    if args.build_dashboard:
        if dashboard["mode"] != "existing":
            parser.error("default dashboards render automatically")
        build_command = dashboard.get("build_argv")
        if build_command is None and dashboard.get("builder"):
            build_command = [sys.executable, str((root / dashboard["builder"]).resolve())]
        if not isinstance(build_command, list) or not build_command or not all(
            isinstance(arg, str) and arg for arg in build_command
        ):
            parser.error("configure dashboard.builder or dashboard.build_argv")
        build_cwd = (root / dashboard.get("build_cwd", ".")).resolve()
        if not build_cwd.is_dir():
            parser.error("dashboard.build_cwd must be a directory")

    # Content-addressed source captures stay immutable across review versions.
    captured = json_text(review)
    digest = hashlib.sha256(captured.encode()).hexdigest()
    raw = root / "raw" / "work-review" / f"{period}-{digest[:16]}.json"
    reports = root / "wiki" / "work-reviews"
    evidence = reports / f"{period}-evidence.md"
    report = reports / f"{period}.md"
    evidence_text = evidence_index(review, raw, project_root)
    write(raw, captured, private=True)
    write(evidence, evidence_text)

    by_status = [f'## {row["title"]}\n\n**{row["status"]}**。{row["summary"]}'
                 f'\n\n下一步：{row["next"]}\n' for row in review["items"]]
    title = review.get("title", f"{period} 工作汇总")
    write(report, f'# {profile["project"]} · {title}\n\n{review["scope"]}\n\n'
          f'[来源与读取覆盖]({evidence.name})\n\n' + "\n".join(by_status))
    items = [{key: row[key] for key in ("id", "title", "status", "summary", "next")}
             for row in review["items"]]
    period_view = {"period": period, "scope": review["scope"], "as_of": review["as_of"], "items": items}
    if view == "history":
        period_view.update(view=view, title=title, report=report.as_uri(), evidence=evidence.as_uri())
    write(reports / f"{period}.json", json_text(period_view))

    reviews = [json.loads(path.read_text(encoding="utf-8")) for path in sorted(reports.glob("*.json"))]
    reviews.sort(key=lambda value: (parse_timestamp(value["as_of"]), value["period"]), reverse=True)
    latest = {}
    for value in reviews:
        for row in value["items"]:
            latest.setdefault(row["id"], (row, value["period"]))
    ledger = ["# 工作台账", ""]
    for row, observed in latest.values():
        ledger.extend([f'## {row["title"]} · {row["id"]}', "",
                       f'**{row["status"]}**。{row["summary"]}', "",
                       f'下一步：{row["next"]}。[本期记录]({observed}.md)', ""])
    write(reports / "work-items.md", "\n".join(ledger) + "\n")
    links = [f'- [{value.get("title", value["period"] + " 工作汇总")}](wiki/work-reviews/{value["period"]}.md)'
             for value in reviews]
    weekly_pages = update_weekly_index(root, reviews)
    weekly_link = "- [周报归档](wiki/work-reviews/weekly-index.md)\n" if weekly_pages else ""
    replace_section(root / "index.md", "WORK-REVIEWS",
                    "## 工作复盘\n\n- [工作台账](wiki/work-reviews/work-items.md)\n"
                    + weekly_link + "\n".join(links))
    replace_section(root / "log.md", f"WORK-REVIEW-{period}",
                    f"## {review['scope'].split(' 至 ')[-1]} work-review | {period}\n\n"
                    f"- {len(items)}项工作，来源快照 `{digest[:16]}`。")
    latest_view = next(value for value in reviews if value.get("view", "current") == view)
    if dashboard["mode"] == "existing":
        target = dashboard["history_input"] if view == "history" else dashboard["input"]
        write(root / target, json_text(latest_view))
    else:
        name = "history.html" if view == "history" else "index.html"
        render_default(profile, latest_view, root / "dashboard" / name, reports)
    if profile.get("desktop_navigation"):
        adapter = runpy.run_path(str(Path(__file__).with_name("desktop-links.py")))
        adapter["adapt"](root, [report, evidence, reports / "work-items.md", *weekly_pages])
    if build_command:
        subprocess.run(build_command, cwd=build_cwd, check=True, stdout=sys.stderr)
    print(json.dumps({"report": str(report), "evidence": str(evidence),
                      "work_items": len(items), "snapshot": raw.name}, ensure_ascii=False))


if __name__ == "__main__":
    main()
