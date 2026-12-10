<div align="center">
  <img src="./assets/logo.svg" alt="Codex Orbit logo" width="64" height="64" />
  <h1>Codex Orbit（个人定制版）</h1>
  <p>
    <strong>在用户显式触发时，让 Antigravity 以简体中文调用本地 Codex 做方案/代码交叉审核，并在侧边面板长期留存会话。</strong>
  </p>
  <p>
    <a href="#工作原理"><img src="https://img.shields.io/badge/Antigravity-2.0%20MCP%20App-2563eb?style=flat-square" height="20" alt="Antigravity 2.0 MCP App" /></a>
    <a href="#快速开始"><img src="https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-475569?style=flat-square" height="20" alt="Windows | macOS | Linux" /></a>
    <a href="#主要功能"><img src="https://img.shields.io/badge/Version-0.1.0-0ea5e9?style=flat-square" height="20" alt="Version 0.1.0" /></a>
    <a href="./LICENSE"><img src="https://img.shields.io/badge/License-MIT-16a34a?style=flat-square" height="20" alt="MIT License" /></a>
    <a href="https://github.com/dud30112/agy-codex-orbit/actions/workflows/ci.yml"><img src="https://github.com/dud30112/agy-codex-orbit/actions/workflows/ci.yml/badge.svg?branch=main" height="20" alt="CI" /></a>
  </p>
</div>

> **个人 Fork 定制说明**：本仓库维护于 [`dud30112/agy-codex-orbit`](https://github.com/dud30112/agy-codex-orbit)，核心定制为：**仅用户显式触发调用 Codex**、**Antigravity 与 Codex 全程简体中文通信**、**默认 `--mode read-only` 交叉审核并长期留存 `session_id`**，并支持两台电脑一键安装与同步更新（详见 [FORK_GUIDE.md](./FORK_GUIDE.md)）。

**Codex Orbit** 是 Google Antigravity 2.0 的 MCP App 插件。它让你可以在需要时显式调用本地 **OpenAI Codex CLI** 进行方案评审、代码交叉审查或有界委托，同时在 Antigravity 侧边面板实时查看进度、查询 5h/7d 额度，并随时直接向 Codex 追问。

![Codex Orbit 演示](./assets/screenshots/codex-orbit-demo.gif)

---

## 快速开始

### 前置条件
- **Google Antigravity 2.0**
- Git
- 本机已安装并登录 **Codex CLI**（`codex`）
- **Python 3.11+** *（无需安装 Node.js）*

### 用 Antigravity 自动安装

把下面这段提示词粘贴到 Antigravity 对话中：

```text
请按 https://github.com/dud30112/agy-codex-orbit 的快速开始步骤，在这台电脑上安装并检查 Codex Orbit。请直接执行，只有需要我操作时再告诉我。
```

### 手动安装

**Windows（CMD / PowerShell）：**
```powershell
git clone https://github.com/dud30112/agy-codex-orbit.git
cd agy-codex-orbit
.\scripts\install.cmd
```
> 若默认 `python` 不在 `PATH` 中，安装脚本会自动探测 `py -3` 与 `uv` 管理的 Python 3.11+；也可手动指定路径：
> - **CMD**：`set "PYTHON_BIN=C:\Path\To\python.exe" && scripts\install.cmd`
> - **PowerShell**：`$env:PYTHON_BIN = "C:\Path\To\python.exe"; .\scripts\install.cmd`

**macOS / Linux：**
```bash
git clone https://github.com/dud30112/agy-codex-orbit.git
cd agy-codex-orbit
./scripts/install.sh
```
> 如需指定 Python 路径，执行 `PYTHON_BIN=/path/to/python3 ./scripts/install.sh`。

安装脚本会自动完成：
1. 将插件复制到 `~/.gemini/config/plugins/agy-codex-orbit/` 并创建独立 `.venv`；
2. 生成 `mcp_config.json` 并运行 `--doctor` 环境自检；
3. 自动将**显式触发 + 简体中文发送 + 默认只读审核**规则受管块同步到全局 `~/.gemini/config/GEMINI.md`。

多机同步更新直接运行 `.\scripts\update.cmd`（Windows）或 `./scripts/update.sh`（macOS / Linux），详见 [FORK_GUIDE.md](./FORK_GUIDE.md)。

<details>
<summary>手动运行环境自检（<code>--doctor</code>）</summary>

在面板中：点击顶栏 **⚙** → **运行自检**。

在终端中：
```powershell
# Windows
& "$HOME/.gemini/config/plugins/agy-codex-orbit/.venv/Scripts/python.exe" -X utf8 -u "$HOME/.gemini/config/plugins/agy-codex-orbit/server/delegate_cli.py" --doctor
```
```bash
# macOS / Linux
~/.gemini/config/plugins/agy-codex-orbit/.venv/bin/python -u ~/.gemini/config/plugins/agy-codex-orbit/server/delegate_cli.py --doctor
```
</details>

---

## 工作原理

仅当你明确点名调用 Codex 时，Antigravity 才会通过本地 `codex exec` / `codex exec resume` 发起任务，并在回合结束后收回一段精简 JSON 摘要。实时日志、额度查询和手动追问都在 **Codex Orbit** 面板内完成，不消耗 Antigravity 模型上下文。

```mermaid
flowchart TB
  G["Gemini (Antigravity)"]
  C["本地 Codex CLI"]
  S["本地日志与额度"]
  P["Codex Orbit 面板"]

  G -->|"简体中文五段式简报"| C
  C -->|"精简 JSON 摘要"| G
  C -->|"写入会话日志"| S
  S -->|"面板读取日志与额度"| P
  P -->|"用户随时直接追问"| C
  P -.->|"按需回传摘要"| G
```

### Antigravity 与 Codex 之间会传什么？

Antigravity 会使用**简体中文**编写五段式任务简报：**目标**、**上下文与契约**、**边界（禁止改动）**、**证据**和**完成标准与输出要求**，不会把整段聊天历史倾倒过去。运行结束后返回精简 JSON 结果，并保留 `session_id`，后续可在同一会话中做多轮复核，或直接在右侧 **Codex Orbit** 面板继续与 Codex 对话。

---

## 主要功能

### 实时面板与 52 周统计
- **侧栏查看与直接追问**：支持左侧栏与右侧辅助栏，运行中的任务自动聚焦；底部固定提供 Codex 直接追问输入框，你无需经过 Antigravity 也能随时单独和 Codex 对话。
- **用量与热力图**：合并展示 Antigravity 委派任务与本地直接运行的 Codex 会话，提供 52 周热力图、模型分布、连续活跃天数和高频改动文件统计。
- **会话阅读**：支持折叠 Prompt 与思考摘要、渲染 Markdown、默认折叠命令输出，改动文件点击即可在 Antigravity 中打开。

<p align="center">
  <img src="./assets/screenshots/sidepane-followup.png" width="380" alt="Codex Orbit 侧边栏与底部直接追问输入框" />
</p>

### 按剩余额度路由模型
随附的 `codex-delegation` Skill 负责模型路由与审核约束，可在顶栏或对话中随时切换模式。**默认模型**（`gpt-6.2-sol`）与**升级模型**（`gpt-6.2-astra`）均可在 **⚙ 设置** 中从 `~/.codex/models_cache.json` 自由选择。

| 任务难度 | 节能 (`silent_low_cost`) | 均衡 (`ask`，默认) | 极致 (`silent_best`) |
| :--- | :--- | :--- | :--- |
| **轻量** | 默认模型 (`low`/`medium`) | 默认模型 (`medium`) | 默认模型 (`medium`) |
| **常规** | 默认模型 (`medium`) | 默认模型 (`medium` 审查 / `high` 编码) | 升级模型 (`high`) * |
| **复杂** | 默认模型 (`high`) | **展示实时 5h/7d 额度并请用户确认** | 升级模型 (`xhigh`) * |

*\* **低额度自动降级**（默认 5h 剩余 `< 15%` 触发，可在 `5%–50%` 调节）：`极致` 模式自动回落至默认模型并保留目标推理强度；`均衡` 模式在升级确认时给出低配额提醒。*

### 工作区模式、联网搜索与进程控制
- **只读审查（`read-only`，审核场景默认）**：独立核查方案或未提交改动，绝不修改任何文件；对已有 `worktree` 会话只读复核时也会自动沿用原 worktree 目录。
- **同目录协作（`workspace-write`，仅显式要求写代码时使用）**：在当前工作区直接修改文件，适合串行交接。
- **Git worktree（`worktree`）**：在 `${PLUGIN_DATA}/worktrees` 为并行任务创建隔离目录，支持多轮复用与 `--prune-worktrees` 一键清理。
- **联网搜索（`--web-search`）**：调用 Codex 原生 `--search` 能力进行实时外部技术调研。
- **停止与摘要回传**：可从面板一键终止运行中的进程树，或将摘要回传给 Antigravity。

---

## 对话示例（仅显式点名时触发）

- **方案审核**：*「让 Codex 以只读模式审核一下你刚才提出的方案，看看有哪些遗漏假设或边界风险。」*
- **代码交叉审核**：*「调用 Codex 交叉审核当前未提交改动，重点排查竞态和异常处理。」*
- **复用会话二轮复核**：*「让 Codex 在刚才的会话里用中文复核一下这些修复。」*
- **显式委托写代码**：*「把 `/api/webhooks` 的验签逻辑和 pytest 单测交给 Codex 写，写完后你再接前端。」*

---

## 配置

设置保存在 `${PLUGIN_DATA}/settings.json`，可在 **⚙ 设置** 或通过 `delegate_cli.py` 修改：

| CLI 参数 | 默认值 | 说明 |
| :--- | :--- | :--- |
| `--set-routing-mode` | `ask` | `silent_low_cost`（节能）、`ask`（均衡）、`silent_best`（极致） |
| `--set-default-model` | `gpt-6.2-sol` | 默认模型（传 `""` 恢复默认） |
| `--set-escalation-model` | `gpt-6.2-astra` | 复杂/极致模式升级模型（传 `""` 恢复默认） |
| `--set-quota-guardrail` | `on` | `on` / `off`，开关 5h 低额度降级 |
| `--set-quota-threshold` | `15` | 5h 剩余额度触发阈值百分比（`5`–`50`） |
| `--get-settings` / `--doctor` / `--prune-worktrees` | — | 查看设置、运行环境自检、清理空闲 worktree |

### 环境变量
- `CODEX_ORBIT_CODEX_BIN`：`codex` 不在 `PATH` 中时显式指定路径。
- `CODEX_HOME`：覆盖 Codex 配置目录（默认 `~/.codex`）。
- `CODEX_ORBIT_DATA_DIR`：覆盖插件数据目录。

---

## 常见问题

- **`codex_cli` 检查失败**：确认本机已安装并登录 Codex CLI（`codex`），或设置 `CODEX_ORBIT_CODEX_BIN`。
- **额度显示来自本地缓存**：实时额度优先通过 `codex app-server` 获取；离线或未登录时会自动读取本地会话日志中的最近一次 `rate_limits`。
- **本地开发与测试**：详见 [docs/DEVELOPMENT.md](./docs/DEVELOPMENT.md) 与 [FORK_GUIDE.md](./FORK_GUIDE.md)。

## 开源协议

[MIT](./LICENSE)
