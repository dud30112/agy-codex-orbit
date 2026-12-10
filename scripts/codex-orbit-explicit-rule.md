## Codex Orbit 显式触发与交叉审核规范
- **严禁主动调用**：平时禁止主动调用 `agy-codex-orbit`、`codex-delegation`、`orbit_create_session`、`orbit_send_followup` 或 `delegate_cli.py`。仅当用户在当前消息中明确要求使用 Codex（如“让 Codex 审方案”、“让 Codex 交叉审核”、“用 Codex 复核”）时才允许调用。
- **中文发送与沟通规范**：Antigravity 向 Codex 发送的所有简报、追问、上下文说明及任务标题（`--title`）**必须全部使用简体中文编写，严禁使用英文发送消息**（代码标识符、文件路径、命令行参数、报错原文以及待核查的原文引述/测试输入/协议字面量除外）；并在简报中明确要求 Codex **全程使用简体中文回复**。
- **只读审方案与交叉审查**：审核 Antigravity 拟定的方案或代码改动时，必须以 `--mode read-only` 调用 Codex；简报中客观提供方案/上下文/文件路径/边界，要求 Codex 独立核查源码并提出反对意见、遗漏假设与风险清单，不得引导附和。
- **会话长期留存与复核**：每次调用后保留并在回复中告知 `session_id`，使其长期留存于 **Codex Orbit** 侧边栏供用户随时直接追问或由 Antigravity 通过 `--session-id` 复核闭环。
