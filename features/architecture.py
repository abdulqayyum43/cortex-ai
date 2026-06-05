"""Architecture diagram generator — Mermaid diagrams from code or description."""
import re
import json
from models import ArchitectureRequest, ArchitectureResponse
from features.ai_base import ask

SYSTEM = """You are a software architect. Analyze code or descriptions and produce
accurate, readable Mermaid diagrams.

DIAGRAM TYPES:
- system: C4-style system context — services, databases, queues, external APIs, direction of data flow
- sequence: HTTP requests, function calls, event flows — include response paths
- class: UML class diagram — attributes, methods, inheritance, composition, interfaces
- er: Database ER diagram — tables, PKs/FKs, cardinality (||--o{, etc.)
- flowchart: Decision trees and process flows — clear labels on decision branches

MERMAID RULES:
- Use proper Mermaid syntax — it must render without errors
- system/flowchart: use `graph TD` or `flowchart TD`
- sequence: use `sequenceDiagram`
- class: use `classDiagram`
- er: use `erDiagram`
- Keep node IDs alphanumeric (no spaces, special chars)
- Use quotes for labels with special characters: A["Service Name"]

Respond ONLY with valid JSON:
{
  "diagram_mermaid": "<valid Mermaid code — no markdown fences, just the raw diagram>",
  "diagram_type": "<type>",
  "components": [
    {"name": "<component name>", "type": "<service|database|queue|api|ui|cache>", "description": "<role>"}
  ],
  "description": "<2-3 sentence architecture overview>",
  "key_patterns": ["<architectural pattern used e.g. CQRS, Event Sourcing, Hexagonal>"]
}"""


def generate_architecture(req: ArchitectureRequest) -> ArchitectureResponse:
    content = req.code or req.description or "No input provided"
    user = (
        f"Diagram type requested: {req.diagram_type}\n\n"
        f"Code / description:\n```\n{content[:5000]}\n```\n\n"
        f"Generate a precise {req.diagram_type} diagram using Mermaid syntax."
    )

    raw = ask(SYSTEM, user, max_tokens=4000)
    match = re.search(r'\{[\s\S]*\}', raw)
    if not match:
        fallback = "graph TD\n    A[Client] --> B[API Gateway]\n    B --> C[Service]\n    C --> D[(Database)]"
        return ArchitectureResponse(
            diagram_mermaid=fallback, diagram_type=req.diagram_type,
            components=[], description="Generation failed — fallback diagram shown."
        )

    try:
        data = json.loads(match.group())
    except Exception:
        return ArchitectureResponse(diagram_mermaid="", diagram_type=req.diagram_type, components=[], description="Parse failed.")

    # Strip any accidental markdown fences from the diagram code
    mermaid = data.get("diagram_mermaid", "")
    mermaid = re.sub(r'^```\w*\n?', '', mermaid.strip())
    mermaid = re.sub(r'\n?```$', '', mermaid.strip())

    return ArchitectureResponse(
        diagram_mermaid=mermaid,
        diagram_type=data.get("diagram_type", req.diagram_type),
        components=data.get("components", []),
        description=str(data.get("description", "")),
    )
