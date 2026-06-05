"""Diff viewer — parses and renders git diffs with AI summary."""
import subprocess
import os
from features.ai_base import ask_fast


def get_git_diff(repo_path: str, staged: bool = False, commit_range: str = None) -> dict:
    """Get git diff for a repository."""
    if not os.path.exists(repo_path):
        return {"error": f"Path not found: {repo_path}", "diff": "", "files": []}

    try:
        if commit_range:
            cmd = ["git", "diff", commit_range]
        elif staged:
            cmd = ["git", "diff", "--staged"]
        else:
            cmd = ["git", "diff", "HEAD"]

        result = subprocess.run(cmd, cwd=repo_path, capture_output=True, text=True, timeout=30)
        diff_text = result.stdout

        # Get list of changed files
        stat_result = subprocess.run(
            ["git", "diff", "--name-status"] + (["--staged"] if staged else ["HEAD"]),
            cwd=repo_path, capture_output=True, text=True, timeout=10
        )
        files = []
        for line in stat_result.stdout.strip().split("\n"):
            if line:
                parts = line.split("\t")
                if len(parts) >= 2:
                    files.append({"status": parts[0], "file": parts[1]})

        summary = ""
        if diff_text:
            summary = summarize_diff(diff_text[:3000])

        return {
            "diff": diff_text,
            "files": files,
            "summary": summary,
            "lines_added": diff_text.count("\n+"),
            "lines_removed": diff_text.count("\n-"),
        }
    except Exception as e:
        return {"error": str(e), "diff": "", "files": []}


def summarize_diff(diff: str) -> str:
    """AI-generated summary of a diff."""
    return ask_fast(
        "You are a code reviewer. Summarize this git diff in 2-3 sentences: what changed and why it matters.",
        f"```diff\n{diff}\n```",
        max_tokens=256
    )


def parse_diff_hunks(diff: str) -> list:
    """Parse diff into structured hunks."""
    hunks = []
    current_file = None
    current_hunk = None

    for line in diff.split("\n"):
        if line.startswith("--- ") or line.startswith("+++ "):
            if line.startswith("+++ "):
                current_file = line[4:].strip()
        elif line.startswith("@@ "):
            if current_hunk:
                hunks.append(current_hunk)
            current_hunk = {"file": current_file, "header": line, "lines": []}
        elif current_hunk is not None:
            current_hunk["lines"].append({"type": line[0] if line else " ", "content": line[1:] if line else ""})

    if current_hunk:
        hunks.append(current_hunk)

    return hunks
