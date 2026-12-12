"""Install the packaged plugin or link the MCP runtime to a development checkout."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path


_RULE_BEGIN = "<!-- BEGIN CODEX_ORBIT_EXPLICIT_RULE -->"
_RULE_END = "<!-- END CODEX_ORBIT_EXPLICIT_RULE -->"
_LEGACY_HEADING_RE = re.compile(
    r"^ {0,3}## (?:\d+\.\s*)?Codex Orbit 显式触发与交叉审核规范\s*$"
)
_ATX_SECTION_BOUNDARY_RE = re.compile(r"^ {0,3}#{1,2}(?:\s|$)")
_SETEXT_UNDERLINE_RE = re.compile(r"^ {0,3}(?:=+|-+)\s*$")


def _unlink_managed_link(path: Path) -> None:
    try:
        entry = path.lstat()
    except FileNotFoundError:
        return
    if stat.S_ISLNK(entry.st_mode):
        path.unlink()
    elif os.name == "nt" and entry.st_reparse_tag == stat.IO_REPARSE_TAG_MOUNT_POINT:
        path.rmdir()


def _write_mcp_config(
    plugin_root: Path,
    runtime_root: str,
    python_relative: str,
    *,
    command_path: str | None = None,
) -> None:
    config = {
        "mcpServers": {
            "codex_orbit": {
                "command": command_path or f"{runtime_root}/{python_relative}",
                "args": ["-u", f"{runtime_root}/server/main.py", "--data-dir=${PLUGIN_DATA}"],
                "env": {
                    "PYTHONUTF8": "1",
                    "PYTHONIOENCODING": "utf-8",
                    "CODEX_ORBIT_APP_HTML": f"{runtime_root}/dist/index.html",
                },
            },
        },
    }
    stream = tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=plugin_root, delete=False)
    temp_path = Path(stream.name)
    try:
        with stream:
            json.dump(config, stream, indent=2)
            stream.write("\n")
        temp_path.replace(plugin_root / "mcp_config.json")
    finally:
        temp_path.unlink(missing_ok=True)


def _atomic_write_text(target: Path, content: str) -> None:
    tmp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            dir=target.parent,
            prefix=f".{target.name}.",
            suffix=".tmp",
            delete=False,
        ) as handle:
            tmp_path = Path(handle.name)
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_path, target)
    except Exception:
        if tmp_path is not None:
            tmp_path.unlink(missing_ok=True)
        raise


def _is_indented_code(line: str) -> bool:
    col = 0
    for ch in line:
        if ch == " ":
            col += 1
        elif ch == "\t":
            col += 4 - (col % 4)
        else:
            break
        if col >= 4:
            return True
    return False


def _update_fence_state(line: str, active_fence: tuple[str, int] | None) -> tuple[str, int] | None:
    if _is_indented_code(line):
        return active_fence
    stripped = line.lstrip(" ")
    for char in ("`", "~"):
        if stripped.startswith(char * 3):
            length = len(stripped) - len(stripped.lstrip(char))
            rest = stripped[length:].strip()
            if active_fence is None:
                if char == "`" and "`" in rest:
                    return None
                return (char, length)
            if active_fence[0] == char and length >= active_fence[1] and not rest:
                return None
    return active_fence


def sync_global_rules(repo_root: Path, gemini_md_path: Path | None = None) -> bool:
    """Idempotently sync the explicit-only Codex Orbit rule block into global GEMINI.md."""
    template_path = repo_root / "scripts" / "codex-orbit-explicit-rule.md"
    if not template_path.is_file():
        return False

    rule_body = template_path.read_text(encoding="utf-8").strip()
    managed_block = f"{_RULE_BEGIN}\n{rule_body}\n{_RULE_END}"

    target = gemini_md_path or (Path.home() / ".gemini" / "config" / "GEMINI.md")
    target.parent.mkdir(parents=True, exist_ok=True)
    existing = target.read_text(encoding="utf-8") if target.is_file() else ""

    lines = existing.splitlines(keepends=True)
    active_fence: tuple[str, int] | None = None
    begin_lines: list[int] = []
    end_lines: list[int] = []
    prose_mask: list[bool] = []
    inline_marker_found = False

    for idx, line in enumerate(lines):
        next_fence = _update_fence_state(line, active_fence)
        is_prose = active_fence is None and next_fence is None and not _is_indented_code(line)
        prose_mask.append(is_prose)
        if is_prose:
            stripped = line.strip()
            if stripped == _RULE_BEGIN:
                begin_lines.append(idx)
            elif stripped == _RULE_END:
                end_lines.append(idx)
            elif _RULE_BEGIN in line or _RULE_END in line:
                inline_marker_found = True
        active_fence = next_fence

    if active_fence is not None:
        raise ValueError(f"Unclosed fenced code block in {target}; refusing to sync Codex Orbit rule.")

    if begin_lines or end_lines:
        if inline_marker_found or len(begin_lines) != 1 or len(end_lines) != 1 or begin_lines[0] >= end_lines[0]:
            raise ValueError(f"Malformed or duplicate Codex Orbit rule markers in {target}")
        prefix = "".join(lines[: begin_lines[0]])
        suffix = "".join(lines[end_lines[0] + 1 :])
        updated = prefix + managed_block + "\n" + suffix
    elif inline_marker_found:
        raise ValueError(f"Malformed inline Codex Orbit rule markers in {target}")
    else:
        legacy_start = next(
            (
                idx
                for idx, line in enumerate(lines)
                if prose_mask[idx] and _LEGACY_HEADING_RE.match(line.rstrip("\r\n"))
            ),
            None,
        )
        if legacy_start is not None:
            legacy_end = len(lines)
            for idx in range(legacy_start + 1, len(lines)):
                if not prose_mask[idx]:
                    continue
                current = lines[idx].rstrip("\r\n")
                if _ATX_SECTION_BOUNDARY_RE.match(current):
                    legacy_end = idx
                    break
                if (
                    current.strip()
                    and idx + 1 < len(lines)
                    and prose_mask[idx + 1]
                    and _SETEXT_UNDERLINE_RE.match(lines[idx + 1].rstrip("\r\n"))
                ):
                    heading_start = idx
                    while heading_start > legacy_start + 1:
                        prev = lines[heading_start - 1].rstrip("\r\n")
                        if (
                            not prose_mask[heading_start - 1]
                            or not prev.strip()
                            or _ATX_SECTION_BOUNDARY_RE.match(prev)
                            or _SETEXT_UNDERLINE_RE.match(prev)
                        ):
                            break
                        heading_start -= 1
                    legacy_end = heading_start
                    break
            prefix = "".join(lines[:legacy_start]).rstrip()
            suffix = "".join(lines[legacy_end:]).lstrip("\r\n")
            parts = [part for part in (prefix, managed_block, suffix.rstrip("\r\n")) if part]
            updated = "\n\n".join(parts) + "\n"
        elif existing.strip():
            updated = existing.rstrip() + f"\n\n{managed_block}\n"
        else:
            updated = managed_block + "\n"

    if not updated.endswith("\n"):
        updated += "\n"

    if updated != existing:
        _atomic_write_text(target, updated)
        print(f"Synced explicit-only rule to {target}.", flush=True)
    return True


def _is_usable_venv(installed_python: Path) -> bool:
    if not installed_python.is_file():
        return False
    if not (installed_python.parent.parent / "pyvenv.cfg").is_file():
        return False
    probe = (
        f"import sys, pip; "
        f"assert sys.prefix != sys.base_prefix; "
        f"assert sys.version_info[:2] == ({sys.version_info[0]}, {sys.version_info[1]})"
    )
    try:
        proc = subprocess.run(
            [str(installed_python), "-c", probe],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        return proc.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def _cleanup_plugin_build_artifacts(plugin_root: Path) -> None:
    for artifact in (plugin_root / "build", *plugin_root.glob("*.egg-info")):
        if artifact.is_symlink():
            continue
        if os.name == "nt":
            try:
                if artifact.lstat().st_reparse_tag == stat.IO_REPARSE_TAG_MOUNT_POINT:
                    continue
            except (OSError, AttributeError):
                pass
        if artifact.is_dir():
            shutil.rmtree(artifact, ignore_errors=True)


def setup_plugin(
    repo_root: Path,
    plugin_root: Path,
    *,
    dev_link: bool = False,
    portable_command: bool = False,
) -> int:
    if plugin_root == repo_root:
        raise ValueError("Run the installer from a checkout separate from the installed plugin.")
    python_relative = ".venv/Scripts/python.exe" if os.name == "nt" else ".venv/bin/python"
    files = ["plugin.json"]
    directories = ["assets", "skills"]
    if not dev_link:
        files.append("pyproject.toml")
        directories.extend(("server", "dist"))
    for path in [*files, *directories, "server/main.py", "dist/index.html"]:
        if not (repo_root / path).exists():
            raise FileNotFoundError(f"Missing plugin artifact: {repo_root / path}")
    if dev_link and not (repo_root / python_relative).is_file():
        raise FileNotFoundError(f"Create the development virtual environment at {repo_root / '.venv'} first.")

    _unlink_managed_link(plugin_root)
    plugin_root.mkdir(parents=True, exist_ok=True)
    for name in files:
        destination = plugin_root / name
        _unlink_managed_link(destination)
        shutil.copy2(repo_root / name, destination)
    ignore = shutil.ignore_patterns("__pycache__", "*.pyc")
    for name in directories:
        destination = plugin_root / name
        _unlink_managed_link(destination)
        shutil.copytree(repo_root / name, destination, dirs_exist_ok=True, ignore=ignore)

    if dev_link:
        _write_mcp_config(plugin_root, repo_root.as_posix(), python_relative)
        print(f"Linked {plugin_root} to {repo_root}.")
        return 0

    venv = plugin_root / ".venv"
    _unlink_managed_link(venv)
    installed_python = plugin_root / python_relative
    if not _is_usable_venv(installed_python):
        venv_cmd = [sys.executable, "-m", "venv"]
        if venv.exists():
            venv_cmd.append("--clear")
        venv_cmd.append(str(venv))
        try:
            subprocess.run(venv_cmd, check=True)
        except subprocess.CalledProcessError as exc:
            raise RuntimeError(
                f"Failed to prepare virtual environment at {venv}. "
                "If Antigravity is currently running the Codex Orbit MCP server, close it and retry."
            ) from exc
    try:
        subprocess.run([str(installed_python), "-m", "pip", "install", "--upgrade", "."], cwd=plugin_root, check=True)
    finally:
        _cleanup_plugin_build_artifacts(plugin_root)
    # By default keep an absolute Python command path so `agy plugin validate` passes on Windows
    # (where `${PLUGIN_ROOT}` is expanded in args/env but may warn in `command`); `--portable-command`
    # opts into `${PLUGIN_ROOT}/.venv/...` for relocatable manifests.
    _write_mcp_config(
        plugin_root,
        "${PLUGIN_ROOT}",
        python_relative,
        command_path=None if portable_command else (plugin_root / python_relative).as_posix(),
    )
    print(f"Installed Codex Orbit at {plugin_root}.", flush=True)
    environment = {
        **os.environ,
        "CODEX_ORBIT_PLUGIN_DIR": str(plugin_root),
        "PYTHONUTF8": "1",
        "PYTHONIOENCODING": "utf-8",
    }
    doctor = subprocess.run(
        [str(installed_python), "-u", str(plugin_root / "server" / "delegate_cli.py"), "--doctor"],
        env=environment,
        cwd=plugin_root,
        check=False,
    )
    return doctor.returncode


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plugin-name", default="agy-codex-orbit")
    parser.add_argument("--dev-link", action="store_true")
    parser.add_argument("--portable-command", action="store_true")
    parser.add_argument("--no-sync-rules", action="store_true")
    args = parser.parse_args()
    if sys.version_info < (3, 11):
        parser.exit(1, "Python 3.11 or newer is required.\n")
    if not re.fullmatch(r"[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)*", args.plugin_name):
        parser.error("--plugin-name must be a single directory name containing letters, digits, dots, underscores, or hyphens")

    repo_root = Path(__file__).resolve().parents[1]
    plugins_dir = (Path.home() / ".gemini" / "config" / "plugins").resolve()
    try:
        exit_code = setup_plugin(
            repo_root,
            plugins_dir / args.plugin_name,
            dev_link=args.dev_link,
            portable_command=args.portable_command,
        )
        if not args.dev_link and not args.no_sync_rules:
            sync_global_rules(repo_root)
        return exit_code
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Codex Orbit installation failed: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
