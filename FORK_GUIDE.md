# 个人定制版使用与双机同步指南 (`dud30112/agy-codex-orbit`)

本仓库基于 [LIU423/agy-codex-orbit](https://github.com/LIU423/agy-codex-orbit) Fork 维护，保留 MIT 开源协议与全部面板功能，并针对**两台电脑同步使用**、**仅显式触发**及**交叉审核**做了以下定制：

## 与上游原版的定制差异

1. **严格仅显式触发（禁止自动派活）**
   - 修改了 `skills/codex-delegation/SKILL.md` 与 `skills/codex-delegation/references/model_profile.md`：移除“后端/测试任务自动派给 Codex”的分工规则，平时完全由 Antigravity 自己执行，仅在消息中显式点名要求 Codex 时才触发。
2. **默认只读审核 + 防锚定盲审 + 会话长期留存**
   - 将 Round 1 默认模板调整为 `--mode read-only` 方案审核 / 代码交叉审核模板，要求客观给出方案与上下文、不引导 Codex 附和，并在汇报中保留 `session_id` 供同会话续聊复核或直接在侧边栏面板追问。
3. **自动同步全局 `GEMINI.md` 规则**
   - 新增规则模板 [scripts/codex-orbit-explicit-rule.md](./scripts/codex-orbit-explicit-rule.md)。运行安装/更新脚本时会自动幂等地写入或更新 `~/.gemini/config/GEMINI.md` 中的受管标记块（`<!-- BEGIN CODEX_ORBIT_EXPLICIT_RULE -->`），保证两台电脑行为完全一致。如不需要同步全局规则，可传 `--no-sync-rules`。
4. **Windows 免策略一键安装与绝对路径修复**
   - 修改 `scripts/setup_plugin.py`：在生成 `mcp_config.json` 时将 `"command"` 写为本机安装后的绝对路径（消除 `agy plugin validate` 关于 `${PLUGIN_ROOT}` 不在 `command` 中展开的告警）。
   - 新增 `scripts/install.cmd`、`scripts/update.cmd`（自动探测本机 `python` / `py -3` / `uv python >= 3.11`，绕开 PowerShell 执行策略限制）及 `scripts/update.sh`。

---

## 一、在新电脑上首次安装

```powershell
# Windows（CMD / PowerShell 均可直接运行）
git clone https://github.com/dud30112/agy-codex-orbit.git
cd agy-codex-orbit
git remote add upstream https://github.com/LIU423/agy-codex-orbit.git
scripts\install.cmd
```

```bash
# macOS / Linux
git clone https://github.com/dud30112/agy-codex-orbit.git
cd agy-codex-orbit
git remote add upstream https://github.com/LIU423/agy-codex-orbit.git
./scripts/install.sh
```

> 安装完成后，在 Antigravity 中重载插件或重启一次即可在侧边栏看到 **Codex Orbit** 面板。

---

## 二、日常双机更新维护

当你在其中一台电脑修改了插件配置/规则并 `git push` 到 `origin/main` 后，在另一台电脑只需运行一条命令即可自动拉取、重装插件、同步 `GEMINI.md` 并执行 `--doctor` 自检：

```powershell
# Windows
cd d:\dud\antigravity\agy-codex-orbit   # 替换为你的克隆路径
scripts\update.cmd
```

```bash
# macOS / Linux
cd /path/to/agy-codex-orbit
./scripts/update.sh
```

---

## 三、同步原作者 (`LIU423/agy-codex-orbit`) 的后续更新

```bash
git fetch upstream
git merge upstream/main
# 若有冲突，重点保留本仓库的 skills/codex-delegation/*、scripts/setup_plugin.py 等定制
git push origin main
```

随后在两台电脑分别执行 `scripts\update.cmd`（或 `./scripts/update.sh`）即可。
