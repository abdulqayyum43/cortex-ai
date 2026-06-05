"""Custom slash commands — reusable AI workflow triggers."""
import json
import threading
from typing import List, Optional
from pathlib import Path
from models import SlashCommand
from features.ai_base import ask
from config import settings


class SlashCommandService:
    def __init__(self):
        self._commands: dict[str, SlashCommand] = {}
        self._lock = threading.Lock()
        self._data_file = Path(settings.data_dir) / "slash_commands.json"
        self._data_file.parent.mkdir(parents=True, exist_ok=True)
        self._load()
        self._seed_defaults()

    def _load(self):
        if self._data_file.exists():
            try:
                with open(self._data_file) as f:
                    for item in json.load(f):
                        c = SlashCommand(**item)
                        self._commands[c.name] = c
            except Exception:
                pass

    def _seed_defaults(self):
        defaults = [
            SlashCommand(name="review-pr", description="Review all changes in current branch",
                        prompt_template="Review the following code changes as a senior engineer. Identify bugs, improvements, and security issues:\n\n{diff}"),
            SlashCommand(name="deploy-staging", description="Generate deployment checklist for staging",
                        prompt_template="Create a deployment checklist for staging environment for:\n\n{description}"),
            SlashCommand(name="generate-docs", description="Generate documentation for a module",
                        prompt_template="Generate comprehensive documentation for:\n\n{code}"),
            SlashCommand(name="morning-standup", description="Summarize yesterday's commits",
                        prompt_template="Summarize these git commits for a morning standup:\n\n{commits}"),
            SlashCommand(name="security-audit", description="Full security audit of codebase",
                        prompt_template="Perform a comprehensive security audit:\n\n{code}"),
            SlashCommand(name="optimize", description="Optimize code for performance",
                        prompt_template="Optimize this code for maximum performance:\n\n{code}"),
        ]
        for cmd in defaults:
            if cmd.name not in self._commands:
                self._commands[cmd.name] = cmd
        self._save()

    def _save(self):
        with open(self._data_file, "w") as f:
            json.dump([c.model_dump() for c in self._commands.values()], f, default=str)

    def add(self, cmd: SlashCommand) -> SlashCommand:
        with self._lock:
            self._commands[cmd.name] = cmd
            self._save()
        return cmd

    def remove(self, name: str) -> bool:
        with self._lock:
            if name in self._commands:
                del self._commands[name]
                self._save()
                return True
            return False

    def list(self) -> List[SlashCommand]:
        return list(self._commands.values())

    def execute(self, name: str, variables: dict) -> str:
        cmd = self._commands.get(name)
        if not cmd:
            return f"Command /{name} not found."

        prompt = cmd.prompt_template
        for k, v in variables.items():
            prompt = prompt.replace(f"{{{k}}}", str(v))

        cmd.usage_count += 1
        self._save()

        return ask("You are a helpful AI assistant.", prompt)
