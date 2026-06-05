"""Tmux Integration — interactive terminals, REPLs, debuggers, TUIs, all live."""
import asyncio
import subprocess
import time
import shlex
from typing import Optional, List


def _run_sync(cmd: str) -> tuple:
    """Run a shell command synchronously. Returns (returncode, stdout, stderr)."""
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=10)
    return result.returncode, result.stdout.strip(), result.stderr.strip()


async def _run_async(cmd: str) -> tuple:
    """Run a shell command asynchronously."""
    proc = await asyncio.create_subprocess_shell(
        cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=15)
    return proc.returncode, stdout.decode(errors="replace").strip(), stderr.decode(errors="replace").strip()


# ── REPL presets ─────────────────────────────────────────────────────────────
REPL_COMMANDS = {
    "python":   "python3 -q",
    "python3":  "python3 -q",
    "node":     "node --interactive",
    "ruby":     "irb",
    "ipython":  "ipython --no-banner",
    "julia":    "julia",
    "lua":      "lua",
    "r":        "R --no-save --quiet",
    "scala":    "scala",
    "clojure":  "clj",
    "ghci":     "ghci",
}


class TmuxSession:
    """
    Manage a named tmux session. All methods return dicts with at minimum:
    {"success": bool, "session": str, ...}
    """

    def __init__(self, name: str):
        # Sanitize session name: tmux disallows dots and colons
        self.name = name.replace(".", "_").replace(":", "_").replace(" ", "_")

    # ── Static helpers ────────────────────────────────────────────────────────

    @staticmethod
    def is_available() -> bool:
        return _run_sync("which tmux")[0] == 0

    @staticmethod
    def list_sessions() -> List[dict]:
        rc, out, _ = _run_sync("tmux list-sessions -F '#{session_name}|#{session_windows}|#{session_created_string}' 2>/dev/null")
        if rc != 0 or not out:
            return []
        sessions = []
        for line in out.splitlines():
            parts = line.strip("'").split("|")
            sessions.append({
                "name": parts[0] if len(parts) > 0 else line,
                "windows": int(parts[1]) if len(parts) > 1 else 1,
                "created": parts[2] if len(parts) > 2 else "",
            })
        return sessions

    @staticmethod
    def list_session_names() -> List[str]:
        rc, out, _ = _run_sync("tmux list-sessions -F '#{session_name}' 2>/dev/null")
        if rc != 0 or not out:
            return []
        return [s.strip("'") for s in out.splitlines() if s]

    # ── Session lifecycle ────────────────────────────────────────────────────

    def exists(self) -> bool:
        rc, _, _ = _run_sync(f"tmux has-session -t {shlex.quote(self.name)} 2>/dev/null")
        return rc == 0

    def create(self, working_dir: Optional[str] = None, width: int = 220, height: int = 50) -> dict:
        if self.exists():
            return {"success": True, "session": self.name, "created": False,
                    "message": "Session already exists"}
        cmd = f"tmux new-session -d -s {shlex.quote(self.name)}"
        if working_dir:
            cmd += f" -c {shlex.quote(working_dir)}"
        cmd += f" -x {width} -y {height}"
        rc, _, err = _run_sync(cmd)
        return {
            "success": rc == 0,
            "session": self.name,
            "created": rc == 0,
            "error": err if rc != 0 else None,
        }

    def kill(self) -> dict:
        rc, _, err = _run_sync(f"tmux kill-session -t {shlex.quote(self.name)} 2>/dev/null")
        return {"success": rc == 0, "session": self.name, "error": err if rc != 0 else None}

    def ensure(self, working_dir: Optional[str] = None) -> dict:
        """Create the session if it doesn't exist, otherwise return existing."""
        if not self.exists():
            return self.create(working_dir)
        return {"success": True, "session": self.name, "created": False, "message": "Reusing existing session"}

    # ── I/O ───────────────────────────────────────────────────────────────────

    def send(self, command: str, enter: bool = True, pane: str = "") -> dict:
        """Send keys to the session. Safely escapes single quotes."""
        escaped = command.replace("'", "'\\''")
        target = f"{shlex.quote(self.name)}{(':' + pane) if pane else ''}"
        cmd = f"tmux send-keys -t {target} '{escaped}'"
        if enter:
            cmd += " Enter"
        rc, _, err = _run_sync(cmd)
        return {
            "success": rc == 0,
            "session": self.name,
            "command": command,
            "error": err if rc != 0 else None,
        }

    def capture(self, lines: int = 80, start_line: int = 0) -> str:
        """Capture visible pane content."""
        start = f"-S -{lines}" if not start_line else f"-S {start_line}"
        rc, out, err = _run_sync(f"tmux capture-pane -p -t {shlex.quote(self.name)} {start} 2>/dev/null")
        if rc != 0:
            return f"[capture error: {err}]"
        return out

    def run_and_capture(self, command: str, wait_seconds: float = 2.0, capture_lines: int = 80) -> dict:
        """Send a command and capture output after waiting."""
        if not self.exists():
            self.create()
        send_result = self.send(command)
        if not send_result["success"]:
            return {**send_result, "output": ""}
        time.sleep(wait_seconds)
        output = self.capture(capture_lines)
        return {
            "success": True,
            "session": self.name,
            "command": command,
            "output": output,
        }

    async def run_and_capture_async(self, command: str, wait_seconds: float = 2.0) -> dict:
        """Async version of run_and_capture."""
        if not self.exists():
            self.create()
        send_result = self.send(command)
        await asyncio.sleep(wait_seconds)
        output = self.capture()
        return {
            "success": send_result["success"],
            "session": self.name,
            "command": command,
            "output": output,
        }

    # ── REPLs & tools ────────────────────────────────────────────────────────

    def launch_repl(self, repl: str = "python3", working_dir: Optional[str] = None) -> dict:
        """Start a REPL in this session."""
        self.ensure(working_dir)
        cmd = REPL_COMMANDS.get(repl.lower(), repl)
        return self.send(cmd)

    def run_repl_code(self, repl: str, code: str, wait_seconds: float = 1.5) -> dict:
        """Send code to a REPL and capture output."""
        self.ensure()
        # Start REPL if not running
        repl_cmd = REPL_COMMANDS.get(repl.lower(), repl)
        self.send(repl_cmd, wait_seconds=0.5)
        time.sleep(0.5)
        # Send each line
        for line in code.strip().split("\n"):
            self.send(line)
            time.sleep(0.1)
        time.sleep(wait_seconds)
        output = self.capture()
        return {"success": True, "session": self.name, "repl": repl, "output": output}

    # ── Pane management ───────────────────────────────────────────────────────

    def split(self, vertical: bool = False, working_dir: Optional[str] = None) -> dict:
        """Split the current pane horizontally (default) or vertically."""
        flag = "-v" if vertical else "-h"
        cmd = f"tmux split-window {flag} -t {shlex.quote(self.name)}"
        if working_dir:
            cmd += f" -c {shlex.quote(working_dir)}"
        rc, _, err = _run_sync(cmd)
        return {"success": rc == 0, "session": self.name, "error": err if rc != 0 else None}

    def resize(self, width: int = 220, height: int = 50) -> dict:
        rc, _, err = _run_sync(
            f"tmux resize-window -t {shlex.quote(self.name)} -x {width} -y {height}"
        )
        return {"success": rc == 0, "error": err if rc != 0 else None}

    def new_window(self, name: str = "", working_dir: Optional[str] = None) -> dict:
        """Open a new window in this session."""
        cmd = f"tmux new-window -t {shlex.quote(self.name)}"
        if name:
            cmd += f" -n {shlex.quote(name)}"
        if working_dir:
            cmd += f" -c {shlex.quote(working_dir)}"
        rc, _, err = _run_sync(cmd)
        return {"success": rc == 0, "error": err if rc != 0 else None}

    def __repr__(self) -> str:
        exists = self.exists()
        return f"TmuxSession(name={self.name!r}, exists={exists})"
