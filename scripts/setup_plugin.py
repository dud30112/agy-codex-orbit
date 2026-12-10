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
_LEGACY_RULE_RE = re.compile(
    r"\n*## (?:\d+\.\s*)?Codex Orbit 显式触发与交叉审核规范[\s\S]*?(?=\n## |\Z)"
)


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

    begin_idx = existing.find(_RULE_BEGIN)
    end_idx = existing.find(_RULE_END, begin_idx) if begin_idx != -1 else -1
    if begin_idx != -1 and end_idx != -1:
        end_idx += len(_RULE_END)
        updated = existing[:begin_idx] + managed_block + existing[end_idx:]
    elif _LEGACY_RULE_RE.search(existing):
        updated = _LEGACY_RULE_RE.sub(f"\n\n{managed_block}", existing, count=1)
    elif existing.strip():
        updated = existing.rstrip() + f"\n\n{managed_block}\n"
    else:
        updated = managed_block + "\n"

    if not updated.endswith("\n"):
        updated += "\n"

    if updated != existing:
        target.write_text(updated, encoding="utf-8")
        print(f"Synced explicit-only rule to {target}.", flush=True)
    return True


def setup_plugin(repo_root: Path, plugin_root: Path, *, dev_link: bool = False) -> int:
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
    subprocess.run([sys.executable, "-m", "venv", str(venv)], check=True)
    installed_python = plugin_root / python_relative
    subprocess.run([str(installed_python), "-m", "pip", "install", "--upgrade", "."], cwd=plugin_root, check=True)
    _write_mcp_config(
        plugin_root,
        "${PLUGIN_ROOT}",
        python_relative,
        command_path=(plugin_root / python_relative).as_posix(),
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
    parser.add_argument("--no-sync-rules", action="store_true")
    args = parser.parse_args()
    if sys.version_info < (3, 11):
        parser.exit(1, "Python 3.11 or newer is required.\n")
    if not re.fullmatch(r"[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)*", args.plugin_name):
        parser.error("--plugin-name must be a single directory name containing letters, digits, dots, underscores, or hyphens")

    repo_root = Path(__file__).resolve().parents[1]
    plugins_dir = (Path.home() / ".gemini" / "config" / "plugins").resolve()
    try:
        exit_code = setup_plugin(repo_root, plugins_dir / args.plugin_name, dev_link=args.dev_link)
        if not args.dev_link and not args.no_sync_rules:
            sync_global_rules(repo_root)
        return exit_code
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Codex Orbit installation failed: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
