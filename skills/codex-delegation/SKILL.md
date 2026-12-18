---
name: codex-delegation
description: >-
  仅限用户显式触发的 Codex Orbit 交叉审核与委托工作流。平时严禁主动调用或自动委派前后端/调试任务；
  仅在用户明确点名 Codex（如“让 Codex 审方案”、“让 Codex 交叉审核”、“用 Codex 复核”、“交给 Codex 写”）时激活。
  向 Codex 发送的所有简报、追问与标题必须使用简体中文，默认只读审核并长期保留 session_id 以便在 Codex Orbit 面板续聊。
---

# Codex 显式交叉审核与委托工作流 (Explicit-Only Codex Orbit Workflow)

本 Skill 用于在**用户明确点名调用 Codex** 时，通过本地 OpenAI Codex CLI 与 **Codex Orbit** 侧边栏面板进行**方案审核、代码交叉审核**或有界委托。

> **硬性触发与语言边界（Explicit-Only & Chinese-Only Gate）**
> 1. **严禁主动或自动委派**：日常所有开发、调试、测试、前端/后端改动均由 Antigravity 自己独立完成。**绝对禁止**以“这是后端任务/复杂任务”为由擅自调用 `delegate_cli.py` 或 `orbit_create_session` / `orbit_send_followup`。
> 2. **仅在用户显式声明时触发**：只有当用户在当前消息中明确要求调用 Codex（如“让 Codex 审一下方案”、“用 Codex 做交叉审核”、“让 Codex 接着复核”或明确指令派活给 Codex）时才允许启动。
> 3. **全程必须使用简体中文发送消息（严禁使用英文）**：Antigravity 发送给 Codex 的所有首轮简报、多轮追问（Follow-up）、上下文描述及 `--title` 会话标题，**必须全部使用简体中文编写，禁止使用英文**（代码标识符、文件路径、命令行参数、原始报错片段以及待核查的原文引述/测试输入/协议字面量除外）；同时在简报末尾明确要求 Codex **全程使用简体中文输出回复与评审结论**。
> 4. **审核优先与会话留存**：用于“审核 Antigravity 方案”或“交叉审核”时，必须强制使用 `--mode read-only`，并在结束后向用户明确汇报留存的 `session_id`（同时在右侧 **Codex Orbit** 面板持久留存，用户亦可随时自己在面板新建或追问 Codex，无需经过 Antigravity）。

在起草简报前，务必先阅读 [references/model_profile.md](references/model_profile.md)。常规调用期间**严禁**执行联网搜索刷新模型基准；仅当用户明确告知目标模型已更新时才刷新该画像文档。

## 1. 触发模式、角色分工与 3-Mode 路由策略

1. **审核优先（Review-First）与用户显式指令优先**：
   - **方案审核（Plan / Design Review）**：用户要求 Codex 审核 Antigravity 提出的方案时，使用 `--mode read-only`。在中文简报中客观给出拟定方案、目标边界、关联文件路径与潜在风险假设，要求 Codex **独立核查源码后提出反对意见、遗漏边界与隐含前提**，禁止在 Prompt 中诱导 Codex 附和。
   - **交叉代码审核（Code Cross-Review）**：用户要求交叉审核代码/Diff 时，使用 `--mode read-only` 让 Codex 独立查错、查竞态/边界/回归风险。收到评审意见后，Antigravity 必须对比自身判断向用户汇总**共识与分歧**，由用户拍板。
   - **写代码/改错委托（仅当用户明确指定 Codex 动工）**：仅在用户明确要求让 Codex 修改代码时才可使用 `--mode workspace-write`（串行同目录）或 `--mode worktree`（并行隔离）。
2. **判定任务复杂度并遵循当前路由策略**：
   - 依据 [references/model_profile.md](references/model_profile.md) 将本次任务划为 `--task-tier light | standard | complex`。
   - **`light` / `standard` 任务快速单步派单**（仅在用户显式触发后）：跳过 `--plan-route`，直接调用 `delegate_cli.py` 并传入 `--task-tier light | standard`（除非用户主动指定，否则不要硬编码 `--model` / `--reasoning-effort`）。`delegate_cli.py` 会自动读取持久化配置（`silent_low_cost` | `ask` | `silent_best`）与 60 秒缓存配额护栏。
   - **`complex` 任务预检（Pre-flight）**：先执行 `--plan-route --task-tier complex --mode <mode>`（走 60 秒本地配额缓存），确保在 `ask` 模式下先向用户确认再起草长简报；或在单步命令中传入 `--confirm-if-needed`，如需确认则直接输出 `{"status": "needs_confirmation", ...}` 并安全退出：
     - **Windows (PowerShell)**：
       ```powershell
       [Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
       $rt = Get-Content "$env:LOCALAPPDATA\agy-codex-orbit\runtime.json" -Raw -Encoding UTF8 | ConvertFrom-Json
       & $rt.python_bin -X utf8 -u $rt.delegate_cli --plan-route --task-tier complex --mode read-only
       ```
     - **macOS / Linux (`sh` / `bash` / `zsh`)**：
       ```bash
       eval "$(python3 -c 'import json, os, shlex; d=json.load(open(os.path.expanduser("~/.agy-codex-orbit/runtime.json"), encoding="utf-8")); print("PY=" + shlex.quote(d["python_bin"]) + " CLI=" + shlex.quote(d["delegate_cli"]))')"
       "$PY" -u "$CLI" --plan-route --task-tier complex --mode read-only
       ```
   - 严格执行返回的策略结果：
     - **`silent_low_cost`（节能模式 / Eco）**：静默使用返回的默认 `model`（默认 `gpt-6.2-sol`）与推理强度；绝不升级模型。
     - **`ask`（均衡模式 / Balanced — 默认）**：若 `requires_confirmation` 为 `false`，静默按返回的 `model` 与 `reasoning_effort` 派单；若为 `true`（`complex` 任务），**先不要启动 Codex**，向用户用简体中文展示建议升级模型与默认模型对比，以及返回的 **Codex 5h / 7d 剩余配额与重置时间**（如有 `guardrail_note` 低配额提醒一并附上），由用户拍板。
     - **`silent_best`（极致模式 / Max）**：静默使用返回的 `model` 与 `reasoning_effort` 派单。若触发低配额护栏（`guardrail_triggered: true`，5h 剩余低于阈值），`--plan-route` 与自动派单会自动将 `model` 降级为默认模型同时保留目标 `reasoning_effort`。

3. **通过对话切换策略、模型与运行诊断**：
   - 当用户要求修改路由策略、默认/升级模型或配额护栏时，立即通过 CLI 参数持久化配置，使后续对话与 **Codex Orbit** 面板保持同步：
     - `--set-routing-mode silent_low_cost | ask | silent_best`
     - `--set-reasoning-effort auto | low | medium | high | xhigh | max | ultra | persistent`（亦自动兼容 `models_cache.json` 中的新档位）
     - `--set-default-model <slug|inherit>` / `--set-escalation-model <slug|inherit>`（传空字符串恢复默认值，传 `inherit` 直接继承 `~/.codex/config.toml`）
     - `--set-quota-guardrail on | off` / `--set-quota-threshold <5..50>`
     - `--set-desktop-sqlite-sync on | off`（默认 `off` 仅走官方 RPC；需要强制写入 Codex Desktop 本地 SQLite 时开启）
     - `--get-settings` / `--doctor` / `--prune-worktrees`

## 2. 工作区共享、项目绑定与 `agy:` 中文标题规范

1. **默认串行共享工作区 / 审核只读隔离**：
   - 方案审核与交叉代码审核：一律强制使用 `--mode read-only`。
   - 明确要求 Codex 串行修改代码（如 Codex 改完后端再由 Antigravity 接手前端）时，在当前 Antigravity 工作区目录执行并传入 `--mode workspace-write`。
   - 仅当 Antigravity 与 Codex 需要**同时并行改代码**（或用户明确要求分支/worktree 隔离）时，使用 `--mode worktree`。
2. **Codex Desktop 项目绑定与 `agy:` 中文标题**：
   - 每次首轮调用使用能概括对象与目标的简体中文短标题，建议 8 至 20 字。传入 `--title "<简洁中文任务名>"`（不要用英文标题）。`delegate_cli.py` 会通过 Codex 官方 `thread/name/set` RPC 自动添加 `agy: ` 前缀并在启用桌面端同步时绑定对应工作区的 Codex Desktop 项目。续聊时省略 `--title`，除非用户明确要求改名。保持已有侧边栏分组。
3. **自动弹出右侧面板、零轮询等待与禁止擅自合并/推送**：
   - 通过 `run_command` 启动 `delegate_cli.py`，设置 `WaitMsBeforeAsync: 1000` 与 `NotificationTimeoutSeconds: 600`。
   - **自动打开右侧 Codex Orbit 面板**：在启动 `delegate_cli.py` 的同一轮（或刚转入后台后），直接调用 `call_mcp_tool`（无需额外读取 `open_codex_orbit.json`）：
     - Server: `agy-codex-orbit_codex_orbit`，Tool: `open_codex_orbit`
     - 首轮参数（JSON 对象）：`{"focus_running": true, "workspace_dir": "<CWD>"}`
     - 多轮追问参数（JSON 对象）：`{"session_id": "<SESSION_ID>", "focus_running": true}`
   - 随后立即**停止调用工具并等待**系统完成通知，严禁循环轮询日志或状态。
   - 未经用户明确许可，严禁自动 `git merge` 或 `git push`。

## 3. 首轮派单（5 段式中文简报模板 — 默认只读审核）

在 Windows PowerShell 5.1 中，**务必同时设置 `$OutputEncoding` 与 `[Console]::OutputEncoding` 为无 BOM UTF-8、使用 `-Encoding UTF8` 读取 `runtime.json` 并给 Python 传入 `-X utf8`**，确保中文简报发送与 JSON 回传均按 UTF-8 无损编解码：

```powershell
$OutputEncoding = [Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$rt = Get-Content "$env:LOCALAPPDATA\agy-codex-orbit\runtime.json" -Raw -Encoding UTF8 | ConvertFrom-Json
$prompt = @'
目标：在只读模式下独立审核当前方案 / 代码实现，排查缺陷、隐含假设与回归风险。

上下文与契约：
- 拟定方案 / 改动摘要或目标提交：...
- 涉及文件：...
- 需重点核查的约束与接口契约：...

边界（禁止改动）：
- 严格只读审查，不得修改工作区内的任何文件。
- 必须客观独立核查源码，禁止附和既定结论，主动质疑边界条件、并发竞态与过度设计。

证据：
- <报错日志、失败测试输出或相关实现片段>

完成标准与输出要求：
- 全程使用简体中文撰写审查结论与回复。
- 引用在工作区实际读取到的准确文件路径、行号范围与符号名。
- 按严重程度（Critical / Major / Minor）分组列出问题，并给出明确分歧点或替代方案。
'@

$prompt | & $rt.python_bin -X utf8 -u $rt.delegate_cli `
  --cwd "<ANTIGRAVITY_WORKSPACE>" `
  --mode read-only `
  --task-tier standard `
  --title "<简洁中文审核标题>" `
  --source-model "Gemini"
```

- **仅当用户明确要求让 Codex 编写或修改代码时**：将 `--mode read-only` 改为 `--mode workspace-write`（或 `--mode worktree`），并保持全部中文简报模板。
- 当用户主动指定模型/推理强度（或在 `ask` 模式确认升级）时，显式追加 `--model <slug>` 与 `--reasoning-effort <level>`。
- 若需联网实时检索资料（如外部文档、技术调研），传入 `--web-search`（启用 Codex 原生 `web_search`）：
  - 默认保持 `--mode read-only --web-search` 不落盘本地文件。
  - 仅在用户明确允许写入本地报告文件时，才使用 `--mode workspace-write --web-search`，指示 Codex 将带引用的简体中文 Markdown 报告写入指定工作区路径（如 `research/<topic>.md`）；非 Git 目录亦自动兼容。
- 当明确委托给 Codex 的多模块后端任务适合拆分并行时，在中文简报中追加一句：`如有需要，请启用子代理并行推进互相独立的审查或实现模块。`

## 4. 多轮追问（第 N 轮派单 — 默认保持只读）

复用首轮 JSON 摘要返回的 `session_id`，使用**简体中文**补充增量指令（默认审阅复核务必显式携带 `--mode read-only`；仅当用户明确要求 Codex 改代码时才改为 `--mode workspace-write` 或 `--mode worktree`）：

```powershell
$OutputEncoding = [Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$rt = Get-Content "$env:LOCALAPPDATA\agy-codex-orbit\runtime.json" -Raw -Encoding UTF8 | ConvertFrom-Json
$followup = @'
补充复核指令（请使用简体中文回复）：
- 请重点核查以下修复与边界问题：...
- 若涉及代码/测试验证，请给出实际核查依据与剩余风险清单。
'@

$followup | & $rt.python_bin -X utf8 -u $rt.delegate_cli `
  --session-id "<SESSION_ID_FROM_ROUND_1>" `
  --mode read-only `
  --task-tier standard `
  --source-model "Gemini"
```

## 5. 结果处理与向用户汇报

- 仅读取 `delegate_cli.py` 返回的精简 JSON 摘要（`status`、`session_id`、`title`、`model`、`reasoning_effort`、`changed_files`、`duration_ms`、`codex_project`、`final_summary`、`summary_truncated`、`full_output_path`、`error`），禁止把原始命令控制台流直接倾倒到对话中；当 `summary_truncated` 为 `true` 时，可按需直接读取 `full_output_path` 获取完整中文评审报告。
- **汇报留存与交叉结论**：向用户汇报时必须全程使用简体中文，明确附上留存的 `session_id`（提示用户亦可直接在右侧 **Codex Orbit** 面板继续追问该会话），并清晰对比 **Antigravity 与 Codex 的共识、分歧与风险项**，由用户拍板后再决定是否修改或复用 `--session-id` 进行二轮复核。
