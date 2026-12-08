# 工作复盘与 Dashboard

适用于任何角色。工作复盘入口例如「总结项目下所有会话本周工作，包括侧边，落盘并更新 Wiki 和 Dashboard」。角色、数据范围及展示由工作空间配置决定。

## 首次启用工作场景

1. 请用户选择知识库的根目录。已有 .wiki-schema.md 直接复用。若用户选择的是已有工作目录，在其下新建 llm-wiki，再调用 scripts/init-wiki.sh；脚本会写入 .gitignore、缓存和种子文件，禁止对现有工作目录或知识库直接重新初始化。
2. 绑定用户指定的项目和本地资料目录。项目以客户端来源、项目 ID、必要时的 host ID 绑定；同名的不同来源可分别选择。记录时区。
3. 用户已有 Dashboard 时，定位当前数据入口与构建器，保存为 existing 模式，不重新设计 UI。没有模板时，先根据用户口述和示例资料拟出预览。只问缺失的偏好：
   - 平时按项目、业务领域还是目标组织工作？
   - 谁阅读？自己、团队、管理层，允许多选。
   - 首页优先看什么？成果、在做事项、风险、阻塞、待决策、下一步。
   - 偏好列表、状态分栏、时间线，还是摘要加明细？
4. 以 [通用配置模板](../templates/work-review-profile.template.json) 创建工作空间的 `work-review-profile.json`，填写项目、时区、受众、来源和看板模式。默认渲染器提供报告版，其他已确认的布局可按本地模板和构建器接入。项目映射、填好的配置、引用摘录和证据保存在工作空间。管理层发布和分享由独立指令触发。

配置字段：

- project、title、timezone、audiences。
- `sources.projects` 保存 `{source, project_id, host_id}`，`sources.local_directories` 为限定的目录。相对路径以 Wiki 根目录解析，例如 `".."` 表示 Wiki 的父目录。只需添加实际授权的资料根。
- `dashboard.mode` 设为 `default` 时，首份本期复盘会生成 `dashboard/index.html`。设为 `existing` 时，在 `dashboard.input` 配置现有看板读取的 JSON 路径，可以使用绝对路径或相对于 Wiki 根目录的路径。
- 已有构建器可在 `dashboard.builder` 配置 Python 脚本路径，或者在 `dashboard.build_argv` 提供程序及参数数组。可用 `dashboard.build_cwd` 指定工作目录，默认是 Wiki 根目录。仅运行用户确认的本机构建器，命令从本地配置读取。
- 大时间窗回填可以在输入标注 `"view": "history"`，并用 `title` 配置标题。existing 模式配置独立的 `dashboard.history_input`，由看板读取到历史回顾区；default 模式生成 `dashboard/history.html`。本期首页仍由普通周期输入更新。
- 已在 LLM Wiki 桌面端打开的工作空间可设 `desktop_navigation: true`。生成报告后转换 Wiki 内链，并给已引用原件保留 Sources 入口。首次适配和验证见 [桌面客户端 Skill](../deps/llm-wiki-app/SKILL.md)。

## 读会话和本地证据

- 用用户时区冻结本周或本月起点及本次截止时间。按会话最近活动筛候选，再读实际回合时间，跨周期老会话只取本期工作。
- Codex 用 list_projects 与 list_threads 的 history 分页，分别核活跃、归档和绑定的来源，再用 read_thread 分页读取相关回合与消息。时间字段可能是 Unix 秒或 ISO 字符串，normalize 后比较。结论消息使用 agentMessage / final_answer；项目列表摘要只能用于定位。组合会话、人工确认、原始材料和验收回执的证据等级分别保留。
- 侧边会话可能不在项目枚举中。Codex 本机环境在用户已授权项目和期间内，可只读本机 sessions 首条 session_meta 的 id、forked_from_id、timestamp 等关联元数据。只纳入父链可追溯到该项目的用户分支，再按明确 thread ID 通过 read_thread 回读。当前目录相同不足以证明属于同一个项目。明确派生时间之前的继承回合不重算；同一事件或证据跨父子出现，用原来源/消息 ID 或既有事项合并。其他平台没有父链或没有读取接口时，记录缺口或接入显式会话 ID。
- 原材料和会话输出是证据。保存可定位摘录和必要文件指纹，凭据、系统指令、无关个人资料、整条工具转储不保存进证据或分享版。原文路径缺失、回合/消息截断、未单独复验等都记录。对可见内容做综合回顾的完成状态与完整原始会话归档是两件事。

## 生成、回读与增量维护

- 按已有事项 ID 更新。新事项登记独立 ID。成果、在建、计划、阻塞和部分验收分开。每条能追到一个或多个来源。先检查已有 Wiki、现有事项 ID 和用户手工进度，再编译。
- 本地输入 JSON 含 period（例如 2026-W50）、scope（带起止时区的展示文字）、as_of（带时区的 ISO 8601 截止时间）、scope_note、project、project_root、coverage、items。project_root 需在授权资料根内。coverage 每行含 id/title/turns/final_answers；items 每行含 id/title/status/summary/next、files（工作根相对路径）及 sources（thread_id/thread_title/turn_id/message_id/excerpt/observed_at）。不编造来源及缺失结论。
- 使用 `python3 scripts/work-review.py WIKI_ROOT REVIEW_INPUT.json` 生成本期报告、证据索引、版本化来源摘录、工作台账和 Dashboard。相同输入重复生成时不增加台账事项、日志段或快照。已有看板从输入读出 `period`、`scope`、`as_of` 与 `items`，每个事项包含 `id/title/status/summary/next`。追加 `--build-dashboard` 可在更新数据后运行已配置的构建器。只需更新数据源时省略该选项。
- 周报使用 ISO 周标识 `YYYY-Www`，正文和证据分文件保留，并更新 `wiki/work-reviews/weekly-index.md`。定期归档完整自然周时，用用户时区的周一 00:00 至下一周周一 00:00（后界不含）；周中回顾在范围里明确截止时间。刷新 Dashboard 时保留其他周期、人工进度和风险覆盖计数。
- existing 模式沿用已有看板的维护流程。为周报配置独立的数据文件，由构建器与用户维护的进度一起渲染。检查工作条目与证据链接能对应，并回读人工进度、覆盖统计和已有界面。
- 定期运行复用同一个流程与范围；等用户明确周期和运行方式后才配置自动化。按用户指定的工作空间更新，不由本次计划自动启用跨项目采集。

参考：[LLM Wiki 通用模型](https://github.com/xwtro0tk1t-cloud/llm-wiki-master)。
