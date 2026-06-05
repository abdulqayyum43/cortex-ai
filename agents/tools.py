"""Tool execution engine — file ops, terminal, git, hash-anchored edits, AST-grep, LSP."""
import os
import hashlib
import subprocess
import asyncio
from pathlib import Path
from typing import Optional
from config import settings


def _line_hash(content: str) -> str:
    """8-char content hash for a single line."""
    return hashlib.sha256(content.encode()).hexdigest()[:8]


def _has_rg() -> bool:
    """Check if ripgrep is available."""
    return subprocess.run("which rg", shell=True, capture_output=True).returncode == 0


TOOL_DEFINITIONS = [
    {
        "name": "read_file",
        "description": "Read the full contents of a file with line numbers.",
        "input_schema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Absolute or relative file path"}
            },
            "required": ["path"]
        }
    },
    {
        "name": "write_file",
        "description": "Write (create or overwrite) content to a file.",
        "input_schema": {
            "type": "object",
            "properties": {
                "path": {"type": "string"},
                "content": {"type": "string"}
            },
            "required": ["path", "content"]
        }
    },
    {
        "name": "edit_file",
        "description": "Replace a specific string in a file with new content.",
        "input_schema": {
            "type": "object",
            "properties": {
                "path": {"type": "string"},
                "old_string": {"type": "string"},
                "new_string": {"type": "string"}
            },
            "required": ["path", "old_string", "new_string"]
        }
    },
    {
        "name": "list_files",
        "description": "List files in a directory.",
        "input_schema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Directory path"},
                "pattern": {"type": "string", "description": "Glob pattern e.g. '**/*.py'"}
            },
            "required": ["path"]
        }
    },
    {
        "name": "run_command",
        "description": "Execute a shell command and return stdout/stderr.",
        "input_schema": {
            "type": "object",
            "properties": {
                "command": {"type": "string"},
                "working_dir": {"type": "string", "description": "Working directory for the command"}
            },
            "required": ["command"]
        }
    },
    {
        "name": "run_tests",
        "description": "Run the test suite and return results.",
        "input_schema": {
            "type": "object",
            "properties": {
                "test_path": {"type": "string", "description": "Path to tests"},
                "framework": {"type": "string", "description": "pytest, jest, cargo test, etc."},
                "working_dir": {"type": "string"}
            },
            "required": []
        }
    },
    {
        "name": "git_status",
        "description": "Get git status of the repository.",
        "input_schema": {
            "type": "object",
            "properties": {
                "repo_path": {"type": "string"}
            },
            "required": []
        }
    },
    {
        "name": "git_diff",
        "description": "Get git diff to see changes.",
        "input_schema": {
            "type": "object",
            "properties": {
                "repo_path": {"type": "string"},
                "staged": {"type": "boolean"}
            },
            "required": []
        }
    },
    {
        "name": "git_commit",
        "description": "Stage all changes and create a git commit.",
        "input_schema": {
            "type": "object",
            "properties": {
                "message": {"type": "string"},
                "repo_path": {"type": "string"}
            },
            "required": ["message"]
        }
    },
    {
        "name": "search_code",
        "description": "Search for a pattern in code files using ripgrep or grep.",
        "input_schema": {
            "type": "object",
            "properties": {
                "pattern": {"type": "string"},
                "path": {"type": "string"},
                "file_type": {"type": "string", "description": "e.g. 'py', 'js', 'ts'"}
            },
            "required": ["pattern"]
        }
    },
    {
        "name": "create_directory",
        "description": "Create a directory (and parents) if it doesn't exist.",
        "input_schema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Directory path to create"}
            },
            "required": ["path"]
        }
    },
    {
        "name": "delete_file",
        "description": "Delete a file. Use with caution.",
        "input_schema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "File path to delete"}
            },
            "required": ["path"]
        }
    },
    {
        "name": "read_file_with_hashes",
        "description": "Read a file with per-line content hashes for anchored editing.",
        "input_schema": {
            "type": "object",
            "properties": {
                "path": {"type": "string"}
            },
            "required": ["path"]
        }
    },
    {
        "name": "edit_file_anchored",
        "description": "Edit a file using hash-anchored validation. Zero stale-line errors.",
        "input_schema": {
            "type": "object",
            "properties": {
                "path": {"type": "string"},
                "line_number": {"type": "integer"},
                "expected_hash": {"type": "string"},
                "old_string": {"type": "string"},
                "new_string": {"type": "string"}
            },
            "required": ["path", "line_number", "expected_hash", "old_string", "new_string"]
        }
    },
    {
        "name": "ast_grep_search",
        "description": "AST-aware code search. Falls back to ripgrep for structural patterns.",
        "input_schema": {
            "type": "object",
            "properties": {
                "pattern": {"type": "string"},
                "path": {"type": "string"},
                "language": {"type": "string"},
                "mode": {"type": "string", "enum": ["ast", "regex"]}
            },
            "required": ["pattern"]
        }
    },
    {
        "name": "lsp_diagnostics",
        "description": "Run LSP-based diagnostics (pyright, ruff, tsc, eslint).",
        "input_schema": {
            "type": "object",
            "properties": {
                "path": {"type": "string"},
                "tool": {"type": "string", "enum": ["pyright", "tsc", "eslint", "ruff"]}
            },
            "required": ["path"]
        }
    },
    {
        "name": "workspace_rename",
        "description": "Rename a symbol across the entire workspace.",
        "input_schema": {
            "type": "object",
            "properties": {
                "old_name": {"type": "string"},
                "new_name": {"type": "string"},
                "path": {"type": "string"},
                "file_type": {"type": "string"}
            },
            "required": ["old_name", "new_name"]
        }
    }
]


class ToolExecutor:
    def __init__(self, base_path: Optional[str] = None):
        self.base_path = base_path or os.getcwd()
        self.modified_files: list = []
        self.created_files: list = []
        self.deleted_files: list = []

    def _resolve(self, path: str) -> str:
        if os.path.isabs(path):
            return path
        return os.path.join(self.base_path, path)

    async def execute(self, tool_name: str, tool_input: dict) -> str:
        try:
            method = getattr(self, f"_tool_{tool_name}", None)
            if not method:
                return f"Unknown tool: {tool_name}"
            return await asyncio.wait_for(method(**tool_input), timeout=settings.tool_timeout)
        except asyncio.TimeoutError:
            return f"Tool {tool_name} timed out after {settings.tool_timeout}s"
        except Exception as e:
            return f"Tool error [{tool_name}]: {str(e)}"

    async def _tool_read_file(self, path: str) -> str:
        resolved = self._resolve(path)
        try:
            with open(resolved, "r", encoding="utf-8", errors="replace") as f:
                content = f.read()
            lines = content.split("\n")
            numbered = "\n".join(f"{i+1:4}: {line}" for i, line in enumerate(lines))
            return f"File: {path} ({len(lines)} lines)\n```\n{numbered}\n```"
        except FileNotFoundError:
            return f"File not found: {path}"

    async def _tool_write_file(self, path: str, content: str) -> str:
        resolved = self._resolve(path)
        Path(resolved).parent.mkdir(parents=True, exist_ok=True)
        existed = os.path.exists(resolved)
        with open(resolved, "w", encoding="utf-8") as f:
            f.write(content)
        if path not in self.modified_files:
            self.modified_files.append(path)
        if not existed and path not in self.created_files:
            self.created_files.append(path)
        return f"{'Overwritten' if existed else 'Created'}: {path} ({len(content)} chars, {len(content.splitlines())} lines)"

    async def _tool_edit_file(self, path: str, old_string: str, new_string: str) -> str:
        resolved = self._resolve(path)
        try:
            with open(resolved, "r", encoding="utf-8") as f:
                content = f.read()
            if old_string not in content:
                # Provide helpful context
                lines = content.splitlines()
                preview = "\n".join(f"{i+1}: {l}" for i, l in enumerate(lines[:20]))
                return f"String not found in {path}.\nFirst 20 lines:\n{preview}"
            new_content = content.replace(old_string, new_string, 1)
            with open(resolved, "w", encoding="utf-8") as f:
                f.write(new_content)
            if path not in self.modified_files:
                self.modified_files.append(path)
            return f"Edited: {path} — replaced {len(old_string)} chars with {len(new_string)} chars"
        except FileNotFoundError:
            return f"File not found: {path}"

    async def _tool_list_files(self, path: str, pattern: str = "**/*") -> str:
        resolved = self._resolve(path)
        p = Path(resolved)
        if not p.exists():
            return f"Directory not found: {path}"
        files = [str(f.relative_to(resolved)) for f in p.glob(pattern) if f.is_file()]
        files = sorted(files)[:150]
        return f"Files in {path} ({len(files)}):\n" + "\n".join(files)

    async def _tool_run_command(self, command: str, working_dir: Optional[str] = None) -> str:
        cwd = self._resolve(working_dir) if working_dir else self.base_path
        proc = await asyncio.create_subprocess_shell(
            command,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            cwd=cwd
        )
        try:
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=60)
        except asyncio.TimeoutError:
            proc.kill()
            return f"$ {command}\nKilled: timed out after 60s"
        out = stdout.decode(errors="replace").strip()
        err = stderr.decode(errors="replace").strip()
        result = f"$ {command}\nExit: {proc.returncode}"
        if out:
            result += f"\nSTDOUT:\n{out[:3000]}"
        if err:
            result += f"\nSTDERR:\n{err[:1000]}"
        return result

    async def _tool_run_tests(self, test_path: str = ".", framework: str = "pytest", working_dir: Optional[str] = None) -> str:
        commands = {
            "pytest": f"python -m pytest {test_path} -v --tb=short",
            "jest": f"npx jest {test_path} --verbose",
            "cargo": "cargo test",
            "go": "go test ./...",
            "mocha": f"npx mocha {test_path}",
        }
        cmd = commands.get(framework, f"{framework} {test_path}")
        return await self._tool_run_command(cmd, working_dir)

    async def _tool_git_status(self, repo_path: Optional[str] = None) -> str:
        return await self._tool_run_command("git status", repo_path)

    async def _tool_git_diff(self, repo_path: Optional[str] = None, staged: bool = False) -> str:
        flag = "--staged" if staged else ""
        return await self._tool_run_command(f"git diff {flag}", repo_path)

    async def _tool_git_commit(self, message: str, repo_path: Optional[str] = None) -> str:
        # Sanitize message to prevent shell injection
        safe_message = message.replace('"', '\\"').replace('`', '')
        cmd = f'git add -A && git commit -m "{safe_message}"'
        return await self._tool_run_command(cmd, repo_path)

    async def _tool_search_code(self, pattern: str, path: Optional[str] = None, file_type: Optional[str] = None) -> str:
        search_path = self._resolve(path) if path else self.base_path
        if _has_rg():
            type_flag = f"--type {file_type}" if file_type else ""
            cmd = f'rg -n --no-heading "{pattern}" {type_flag} {search_path} 2>/dev/null | head -60'
        else:
            include = f'--include="*.{file_type}"' if file_type else ""
            cmd = f'grep -rn "{pattern}" {search_path} {include} 2>/dev/null | head -60'
        proc = await asyncio.create_subprocess_shell(
            cmd, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
        )
        stdout, _ = await proc.communicate()
        result = stdout.decode(errors="replace").strip()
        return result if result else f"No matches for '{pattern}' in {search_path}"

    async def _tool_create_directory(self, path: str) -> str:
        resolved = self._resolve(path)
        Path(resolved).mkdir(parents=True, exist_ok=True)
        return f"Directory created: {path}"

    async def _tool_delete_file(self, path: str) -> str:
        resolved = self._resolve(path)
        try:
            os.remove(resolved)
            if path not in self.deleted_files:
                self.deleted_files.append(path)
            return f"Deleted: {path}"
        except FileNotFoundError:
            return f"File not found: {path}"
        except PermissionError:
            return f"Permission denied: {path}"

    async def _tool_read_file_with_hashes(self, path: str) -> str:
        resolved = self._resolve(path)
        try:
            with open(resolved, "r", encoding="utf-8", errors="replace") as f:
                lines = f.readlines()
            numbered = []
            for i, line in enumerate(lines, start=1):
                h = _line_hash(line.rstrip("\n"))
                numbered.append(f"LINE#{i}:{h} {line.rstrip()}")
            return f"File: {path} ({len(lines)} lines)\n" + "\n".join(numbered)
        except FileNotFoundError:
            return f"File not found: {path}"

    async def _tool_edit_file_anchored(
        self, path: str, line_number: int, expected_hash: str, old_string: str, new_string: str
    ) -> str:
        resolved = self._resolve(path)
        try:
            with open(resolved, "r", encoding="utf-8") as f:
                lines = f.readlines()
            if line_number < 1 or line_number > len(lines):
                return f"Line {line_number} out of range (file has {len(lines)} lines)"
            actual_line = lines[line_number - 1].rstrip("\n")
            actual_hash = _line_hash(actual_line)
            if actual_hash != expected_hash:
                return (
                    f"Hash mismatch at line {line_number}: expected {expected_hash}, got {actual_hash}. "
                    f"File changed since last read. Re-read with read_file_with_hashes."
                )
            if old_string not in actual_line:
                return f"old_string not found in line {line_number}: {actual_line!r}"
            lines[line_number - 1] = lines[line_number - 1].replace(old_string, new_string, 1)
            with open(resolved, "w", encoding="utf-8") as f:
                f.writelines(lines)
            if path not in self.modified_files:
                self.modified_files.append(path)
            return f"Anchored edit applied at line {line_number} in {path}"
        except FileNotFoundError:
            return f"File not found: {path}"

    async def _tool_ast_grep_search(
        self, pattern: str, path: Optional[str] = None,
        language: Optional[str] = None, mode: str = "ast"
    ) -> str:
        search_path = self._resolve(path) if path else self.base_path
        if mode == "ast":
            lang_flag = f"--lang {language}" if language else ""
            cmd = f'ast-grep --pattern "{pattern}" {lang_flag} {search_path} 2>/dev/null | head -80'
            proc = await asyncio.create_subprocess_shell(
                cmd, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
            )
            stdout, stderr = await proc.communicate()
            result = stdout.decode(errors="replace").strip()
            err = stderr.decode(errors="replace").strip()
            if result:
                return result
            if "not found" in err.lower() or "command not found" in err.lower():
                mode = "regex"

        # regex fallback
        search_path_str = str(search_path)
        if _has_rg():
            type_flag = f"--type {language}" if language else ""
            cmd = f'rg -n --no-heading "{pattern}" {type_flag} {search_path_str} 2>/dev/null | head -60'
        else:
            cmd = f'grep -rn "{pattern}" {search_path_str} 2>/dev/null | head -60'
        proc = await asyncio.create_subprocess_shell(
            cmd, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
        )
        stdout, _ = await proc.communicate()
        result = stdout.decode(errors="replace").strip()
        return result if result else f"No matches for '{pattern}'"

    async def _tool_lsp_diagnostics(self, path: str, tool: str = "ruff") -> str:
        resolved = self._resolve(path)
        commands = {
            "pyright": f"pyright {resolved} 2>/dev/null",
            "ruff": f"ruff check {resolved} 2>/dev/null",
            "tsc": f"tsc --noEmit --strict {resolved} 2>/dev/null",
            "eslint": f"eslint {resolved} 2>/dev/null",
        }
        cmd = commands.get(tool, f"{tool} {resolved} 2>/dev/null")
        result = await self._tool_run_command(cmd)
        return result if result.strip() and "Exit: 0" not in result else f"No issues found by {tool} in {path}"

    async def _tool_workspace_rename(
        self, old_name: str, new_name: str,
        path: Optional[str] = None, file_type: Optional[str] = None
    ) -> str:
        search_path = self._resolve(path) if path else self.base_path
        include = f'--include="*.{file_type}"' if file_type else '--include="*"'
        count_cmd = f'grep -rn "\\b{old_name}\\b" {search_path} {include} 2>/dev/null | wc -l'
        proc = await asyncio.create_subprocess_shell(
            count_cmd, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
        )
        stdout, _ = await proc.communicate()
        match_count = stdout.decode().strip()
        sed_cmd = (
            f"grep -rl '\\b{old_name}\\b' {search_path} {include} 2>/dev/null "
            f"| xargs sed -i 's/\\b{old_name}\\b/{new_name}/g' 2>/dev/null"
        )
        await asyncio.create_subprocess_shell(sed_cmd)
        return f"Renamed '{old_name}' → '{new_name}' across ~{match_count} occurrences in {search_path}"
