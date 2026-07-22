---
type: traceability
status: active
created: {{DATE}}
updated: {{DATE}}
sources: []
---

# {{TOPIC}} Traceability

Use this page to keep durable claims tied to raw evidence.

## Claim Map

| Claim | Confidence | Sources | Refresh Impact |
|---|---|---|---|
| TODO | EXTRACTED / INFERRED / AMBIGUOUS / UNVERIFIED | `local:*`, `web:*`, `pdf:*`, `video:*`, `lark:*`, `graphify:*` | Which pages must change if this source changes |

## Source Families

| Family | State File | Index Page | Notes |
|---|---|---|---|
| local | TODO | TODO | Code/docs/reports |
| web | TODO | TODO | URL snapshots |
| pdf | TODO | TODO | Page anchors |
| video | TODO | TODO | Transcript/timecode anchors |
| lark | TODO | TODO | Space/node snapshots |
| graphify | TODO | TODO | Code/document graph extraction runs |

## Contradictions

| Topic | Older Claim | Newer Claim | Resolution |
|---|---|---|---|
| TODO | TODO | TODO | TODO |

## Refresh Rules

- If a raw source hash/edit time changes, re-open the source before updating claims.
- Do not treat derived query pages as stronger evidence than raw sources.
- Mark replaced claims as `SUPERSEDED` and conflicting claims as `CONTRADICTION`.
- Update index, graph/export view, and log after meaningful changes.
