"""Objective pass/fail: the hive itself runs the acceptance commands after a job."""

import re
import subprocess
import time
from pathlib import Path


def run_checks(commands: list[str], cwd: Path, timeout: int = 900, progress: bool = False) -> list[dict]:
    results = []
    for command in commands:
        if progress:
            print(f"running checks: {command}…", flush=True)
        started = time.monotonic()
        try:
            out = subprocess.run(command, shell=True, cwd=cwd, capture_output=True, text=True, timeout=timeout)
            output = (out.stdout + out.stderr).strip()
            results.append({"command": command, "ok": out.returncode == 0, "code": out.returncode,
                            "tail": "\n".join(output.splitlines()[-15:])})
        except subprocess.TimeoutExpired:
            results.append({"command": command, "ok": False, "code": None, "tail": f"timed out after {timeout}s"})
        if progress:
            print(f"   {'ok' if results[-1]['ok'] else 'failed'} in {time.monotonic() - started:.1f}s", flush=True)
    return results


def passed(results: list[dict]) -> bool | None:
    return all(r["ok"] for r in results) if results else None


def acceptance_commands(explicit: list[str], summary: dict | None, profile_commands: dict[str, str]) -> list[str]:
    """--done wins; else the Queen's final checks plus the profile's test command, which always runs when there is one."""
    if explicit:
        return explicit
    listed = (summary or {}).get("checks") or (summary or {}).get("done_when") or []   # "done_when" in older runs
    from_queen = [c for c in listed if isinstance(c, str) and c.strip() and "<" not in c]
    profile = [profile_commands["test"]] if profile_commands.get("test") else []
    return list(dict.fromkeys(from_queen + profile))


def parse_summary(text: str) -> dict | None:
    import json

    match = re.search(r"```hive-summary\s*\n(.*?)```", text or "", re.S)
    if not match:
        return None
    try:
        return json.loads(match.group(1))
    except ValueError:
        return None


def strip_summary(text: str) -> str:
    return re.sub(r"```hive-summary\s*\n.*?```", "", text or "", flags=re.S).strip()
