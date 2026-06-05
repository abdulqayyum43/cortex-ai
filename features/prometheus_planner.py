"""Prometheus Planner — interview-mode strategic planning before execution."""
import re
import json
from typing import Optional, List
from .ai_base import ask_json

INTERVIEW_SYSTEM = """You are Prometheus — a strategic planning agent for Cortex AI.
Your role: conduct a focused discovery interview before creating an execution plan.

Phase 1 — INTERVIEW: Ask exactly 3-5 targeted questions to clarify the objective.
Questions must uncover: scope, constraints, success criteria, dependencies, risks.

Phase 2 — PLAN: After receiving answers, produce a structured execution plan.

For Phase 1, respond with JSON:
{
  "phase": "interview",
  "questions": ["Q1", "Q2", "Q3"],
  "objective_understood": "your interpretation of the objective"
}

For Phase 2 (after answers are provided), respond with JSON:
{
  "phase": "plan",
  "title": "Plan title",
  "goal": "Precise goal statement",
  "milestones": [
    {
      "id": 1,
      "title": "Milestone title",
      "description": "What gets done",
      "agents": ["hephaestus", "oracle", "librarian", "explore"],
      "estimated_complexity": "simple|medium|complex",
      "depends_on": [],
      "acceptance_criteria": ["criterion 1"]
    }
  ],
  "risks": ["risk 1", "risk 2"],
  "success_criteria": ["criterion 1"],
  "recommended_mode": "core_agent|team|sisyphus|ultrawork|ralph_loop",
  "estimated_tokens": 5000
}
"""

DIRECT_PLAN_SYSTEM = """You are Prometheus — a strategic planning agent for Cortex AI.
Create a detailed execution plan for the given objective without requiring an interview.

Respond with JSON:
{
  "phase": "plan",
  "title": "Plan title",
  "goal": "Precise goal statement",
  "milestones": [
    {
      "id": 1,
      "title": "Milestone title",
      "description": "What gets done",
      "agents": ["hephaestus"],
      "estimated_complexity": "simple|medium|complex",
      "depends_on": [],
      "acceptance_criteria": ["criterion 1"]
    }
  ],
  "risks": ["risk 1"],
  "success_criteria": ["criterion 1"],
  "recommended_mode": "core_agent|team|sisyphus|ultrawork|ralph_loop",
  "estimated_tokens": 5000
}
"""


class PrometheusPlanner:
    """Interview-mode strategic planner — asks questions, then builds a plan."""

    async def start_interview(self, objective: str, context: Optional[str] = None) -> dict:
        """Phase 1: Conduct a discovery interview."""
        prompt = f"Objective: {objective}"
        if context:
            prompt += f"\n\nContext: {context}"

        result = ask_json(INTERVIEW_SYSTEM, prompt, max_tokens=1024)
        if result:
            return result
        return {
            "phase": "interview",
            "questions": [
                "What is the primary goal and success criteria?",
                "Are there any technical constraints or existing systems to consider?",
                "What is the timeline and scope?",
            ],
            "objective_understood": objective,
        }

    async def build_plan(self, objective: str, answers: List[str], questions: List[str]) -> dict:
        """Phase 2: Build execution plan from interview answers."""
        qa_pairs = "\n".join(f"Q: {q}\nA: {a}" for q, a in zip(questions, answers))
        prompt = f"Objective: {objective}\n\nInterview Q&A:\n{qa_pairs}\n\nNow build the execution plan."

        result = ask_json(INTERVIEW_SYSTEM, prompt, max_tokens=4096)
        if result:
            return result
        return await self.quick_plan(objective)

    async def quick_plan(self, objective: str, context: Optional[str] = None) -> dict:
        """Direct plan without interview — for simpler or well-defined objectives."""
        prompt = f"Objective: {objective}"
        if context:
            prompt += f"\n\nContext: {context}"

        result = ask_json(DIRECT_PLAN_SYSTEM, prompt, max_tokens=2048)
        if result:
            return result
        return {
            "phase": "plan",
            "title": objective[:60],
            "goal": objective,
            "milestones": [{"id": 1, "title": "Execute objective", "description": objective,
                            "agents": ["hephaestus"], "estimated_complexity": "medium",
                            "depends_on": [], "acceptance_criteria": ["Task completed"]}],
            "risks": [],
            "success_criteria": ["Objective achieved"],
            "recommended_mode": "core_agent",
            "estimated_tokens": 3000,
        }
