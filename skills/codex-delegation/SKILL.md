---
name: codex-delegation
description: >-
  Explicit-only Codex cross-review and delegation workflow via Codex Orbit.
  NEVER activate proactively or auto-delegate backend/coding/debugging tasks on your own.
  Activate ONLY when the user explicitly names Codex in their message (e.g., "让 Codex 审方案",
  "让 Codex 交叉审核", "调用 Codex 复核", "交给 Codex 写"). Defaults to read-only review
  and preserves session_id for long-term multi-turn follow-ups in Codex Orbit.
---

# Codex 显式交叉审核与委托工作流 (Explicit-Only Codex Orbit Workflow)

本 Skill 用于在**用户明确点名调用 Codex** 时，通过本地 OpenAI Codex CLI 与 **Codex Orbit** 侧边栏面板进行**方案审核、代码交叉审核**或有界委托。

> **硬性触发边界（Explicit-Only Gate）**
> 1. **严禁主动或自动委派**：日常所有开发、调试、测试、前端/后端改动均由 Antigravity 自己独立完成。**绝对禁止**以“这是后端任务/复杂任务”为由擅自调用 `delegate_cli.py` 或 `orbit_create_session` / `orbit_send_followup`。
> 2. **仅在用户显式声明时触发**：只有当用户在当前消息中明确要求调用 Codex（如“让 Codex 审一下方案”、“用 Codex 做交叉审核”、“让 Codex 接着复核”或明确指令派活给 Codex）时才允许启动。
> 3. **审核优先与会话留存**：用于“审核 Antigravity 方案”或“交叉审核”时，必须强制使用 `--mode read-only`，并在结束后向用户明确汇报留存的 `session_id`（同时在右侧 **Codex Orbit** 面板持久留存，用户亦可随时自己在面板新建或追问 Codex，无需经过 Antigravity）。

Always read [references/model_profile.md](references/model_profile.md) before drafting a delegation or review brief. **Never** run web searches for model benchmarks during routine calls; only refresh `references/model_profile.md` when the user explicitly tells you the target model has updated.

## 1. 触发模式、角色分工与 3-Mode 路由策略

1. **审核优先（Review-First）与用户显式指令优先**：
   - **方案审核（Plan / Design Review）**：用户要求 Codex 审核 Antigravity 提出的方案时，使用 `--mode read-only`。在简报中客观给出拟定方案、目标边界、关联文件路径与潜在风险假设，要求 Codex **独立核查源码后提出反对意见、遗漏边界与隐含前提**，禁止在 Prompt 中诱导 Codex 附和。
   - **交叉代码审核（Code Cross-Review）**：用户要求交叉审核代码/Diff 时，使用 `--mode read-only` 让 Codex 独立查错、查竞态/边界/回归风险。收到评审意见后，Antigravity 必须对比自身判断向用户汇总**共识与分歧**，由用户拍板。
   - **写代码/改错委托（仅当用户明确指定 Codex 动工）**：仅在用户明确要求让 Codex 修改代码时才可使用 `--mode workspace-write`（串行同目录）或 `--mode worktree`（并行隔离）。
2. **Classify Task Tier & Check Active Routing Policy**:
   - Classify the requested Codex task as `--task-tier light | standard | complex` per [references/model_profile.md](references/model_profile.md).
   - **Fast single-step dispatch for `light` / `standard` tasks** (only AFTER explicit user trigger): Skip `--plan-route` and invoke `delegate_cli.py` directly with `--task-tier light | standard` (omitting hardcoded `--model` / `--reasoning-effort` unless the user explicitly requested overrides). `delegate_cli.py` reads the persisted settings (`silent_low_cost` | `ask` | `silent_best`) and 60s cached quota guardrail automatically.
   - **Pre-flight check for `complex` tasks**: Run `--plan-route --task-tier complex --mode <mode>` first (fast via 60s disk quota cache) so `ask` mode confirms before drafting a long brief; or pass `--confirm-if-needed` in a single step so `delegate_cli.py` exits cleanly with `{"status": "needs_confirmation", ...}` without starting Codex when confirmation is needed:
     - **Windows (PowerShell)**:
       ```powershell
       $rt = Get-Content "$env:LOCALAPPDATA\agy-codex-orbit\runtime.json" -Raw | ConvertFrom-Json
       & $rt.python_bin -u $rt.delegate_cli --plan-route --task-tier complex --mode read-only
       ```
     - **macOS / Linux (`sh` / `bash` / `zsh`)**:
       ```bash
       eval "$(python3 -c 'import json, os, shlex; d=json.load(open(os.path.expanduser("~/.agy-codex-orbit/runtime.json"))); print(f"PY={shlex.quote(d[\"python_bin\"])} CLI={shlex.quote(d[\"delegate_cli\"])}")')"
       "$PY" -u "$CLI" --plan-route --task-tier complex --mode read-only
       ```
   - Follow the returned policy strictly:
     - **`silent_low_cost`（节能模式 / Eco）**: Dispatch silently with the returned default `model` (default `gpt-6.2-sol`) and effort; never escalate.
     - **`ask`（均衡模式 / Balanced — 默认）**: If `requires_confirmation` is `false`, dispatch silently with the returned `model` & `reasoning_effort`. If `requires_confirmation` is `true` (`complex` tier), **DO NOT dispatch yet** — present the recommended escalation model vs. default model together with the returned **Codex 5h & 7d remaining quota + reset times** (and any `guardrail_note` warning if 5h quota is below threshold), and let the user decide.
     - **`silent_best`（极致模式 / Max）**: Dispatch silently with the returned `model` & `reasoning_effort` without asking. Note: if the low-quota guardrail triggers (`guardrail_triggered: true`, 5h remaining below threshold), `--plan-route` and automatic live dispatch safely downgrade `model` to the configured default model while preserving the target `reasoning_effort`.
3. **Switching Policies, Models & Running Diagnostics via Chat**:
   - When the user asks to change routing policy, models, or guardrail settings, persist them immediately so future turns and the **Codex Orbit** UI stay synchronized:
     - `--set-routing-mode silent_low_cost | ask | silent_best`
     - `--set-reasoning-effort auto | low | medium | high | xhigh | max | ultra`
     - `--set-default-model <slug>` / `--set-escalation-model <slug>` (empty string restores default)
     - `--set-quota-guardrail on | off` / `--set-quota-threshold <5..50>`
     - `--get-settings` / `--doctor` / `--prune-worktrees`

## 2. Workspace Sharing, Project Binding & `agy:` Naming

1. **Serial Same-Workspace Default**:
   - When only one executor edits files at a time (e.g., Codex implements backend → finishes → Gemini builds frontend on top), run directly in the **exact Antigravity workspace directory** with `--mode workspace-write`.
   - For read-only code review / audits, ALWAYS use `--mode read-only`.
   - ONLY use `--mode worktree` when Gemini and Codex will **edit code in parallel at the same time** (or when the user explicitly requests branch/worktree isolation).
2. **Codex Desktop Project & `agy:` Window Title**:
   - ALWAYS pass `--title "<concise task name>"`. `delegate_cli.py` automatically prefixes it as `agy: <concise task name>` via Codex's official `thread/name/set` RPC, and binds the session into the matching Codex Desktop project for that workspace (creating the project cleanly if missing, with backup & graceful degradation).
3. **Auto-Open Right Side Pane, Zero Polling & No Auto-Merge/Push**:
   - Launch `delegate_cli.py` via `run_command` with `WaitMsBeforeAsync: 1000` and `NotificationTimeoutSeconds: 600`.
   - **Pop open the right auxiliary pane automatically**: In the same turn as launching `delegate_cli.py` (or right after it backgrounds), invoke `call_mcp_tool` directly without spending a turn on `read_file` for `open_codex_orbit.json`:
     - Server: `agy-codex-orbit_codex_orbit`, Tool: `open_codex_orbit`
     - Round 1 Arguments (JSON object): `{"focus_running": true, "workspace_dir": "<CWD>"}`
     - Follow-up Arguments (JSON object): `{"session_id": "<SESSION_ID>", "focus_running": true}`
     Antigravity auto-opens or updates the right **Codex Orbit** side pane to display live progress at zero model tokens.
   - Immediately **stop calling tools and wait** for Antigravity's completion notification. NEVER poll logs or status in a loop.
   - Never auto-merge or push without explicit user approval.

## 3. Dispatching Round 1 (5-Part Brief — 默认只读审核模板)

Pass the brief via stdin (PowerShell single-quoted here-string) so multiline Unicode prompts never break Windows quoting:

```powershell
$rt = Get-Content "$env:LOCALAPPDATA\agy-codex-orbit\runtime.json" -Raw | ConvertFrom-Json
$prompt = @'
Goal: Independently review the proposed plan / current implementation in read-only mode.

Context & Contracts:
- Proposed plan / summary or target diff: ...
- Relevant files: ...
- Explicit constraints and assumptions to verify: ...

Boundaries (Do Not Touch):
- Strictly read-only review; do not modify any files.
- Challenge unstated assumptions, edge cases, race conditions, and over-engineering objectively.

Evidence:
- <error logs, failing tests, or current schema>

Definition of Done & Review Criteria:
- Cite exact file paths, line ranges, and symbol names observed in the workspace.
- Group findings by severity (Critical / Major / Minor) and list disagreements or alternative approaches.
'@

$prompt | & $rt.python_bin -u $rt.delegate_cli `
  --cwd "<ANTIGRAVITY_WORKSPACE>" `
  --mode read-only `
  --task-tier standard `
  --title "<简洁审核名>" `
  --source-model "Gemini"
```

- **显式修改代码时**：仅当用户明确要求让 Codex 写代码或修改文件时，才将 `--mode read-only` 改为 `--mode workspace-write`（或 `--mode worktree`）。
- Explicit `--model <slug>` and `--reasoning-effort <level>` overrides remain supported whenever the user specifies them (or after `ask` mode confirms escalation).
- For read-only review: change `--mode workspace-write` to `--mode read-only` (e.g. `--task-tier standard` or explicit `--reasoning-effort medium` / `high`).
- For live external web research (e.g., company/market/documentation research in non-Git or Git workspaces such as `Career`):
  - Pass `--web-search` (enables Codex's native live `web_search` tool via `codex --search`).
  - When Gemini needs to read and interpret a detailed report (>1,800 chars) for the user, use `--mode workspace-write` and instruct Codex to write the full cited Markdown report to a workspace path (e.g., `research/<topic>.md`). Non-Git workspaces work automatically (`--skip-git-repo-check`). Once Codex finishes, read that Markdown file directly in Antigravity and synthesize/explain it against the user's local context.
  - When the user prefers zero local files written, use `--mode read-only --web-search`; the user can inspect the full Markdown in **Codex Orbit** and send/attach excerpts back to chat.
- For multi-part independent backend work, add: `Use subagents as needed to divide and move independent parts forward in parallel.`

## 4. Multi-Turn Follow-Up (`第 N 轮派单`)

Reuse `session_id` returned in Round 1's compact JSON summary (additive delta instructions only):

```powershell
$rt = Get-Content "$env:LOCALAPPDATA\agy-codex-orbit\runtime.json" -Raw | ConvertFrom-Json
$followup = @'
Follow-up:
- Address edge case: ...
- Re-run pytest and report results.
'@

$followup | & $rt.python_bin -u $rt.delegate_cli `
  --session-id "<SESSION_ID_FROM_ROUND_1>" `
  --model gpt-6.2-sol `
  --reasoning-effort high `
  --source-model "Gemini"
```

## 5. Handling the Result

- Consume ONLY the compact JSON summary returned by `delegate_cli.py` (`status`, `session_id`, `title`, `model`, `reasoning_effort`, `changed_files`, `duration_ms`, `codex_project`, `final_summary`, `error`). Never dump raw command stdout into the conversation.
- **汇报留存与交叉结论**：向用户汇报时，明确附上留存的 `session_id`（提示用户亦可直接在右侧 **Codex Orbit** 面板继续追问该会话），并清晰对比 **Antigravity 与 Codex 的共识、分歧与风险项**，由用户拍板后再决定修改或复用 `--session-id` 进行二轮复核。
