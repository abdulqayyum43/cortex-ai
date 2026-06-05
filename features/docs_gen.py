"""Documentation generator — docstrings, README sections, API reference."""
import re
from models import DocsGenRequest, DocsGenResponse
from features.ai_base import ask

SYSTEM = """You are a technical writer and documentation expert.
Generate comprehensive, developer-useful documentation:

DOCSTRINGS: Every function/class/module gets full docstrings following the requested style.
Include: purpose, parameters (name, type, description), return value, raises, working examples.

README SECTION: Clear markdown section with:
- What it does (1-2 sentences)
- Installation / dependencies if relevant
- Quick-start usage example
- Configuration options
- Common gotchas

API REFERENCE: Structured markdown with all public APIs:
- Method signatures with type hints
- Parameter table (name | type | required | description)
- Return type and shape
- Error conditions
- Code example for each endpoint/function

Follow the doc style precisely:
- google: Args:/Returns:/Raises: sections
- numpy: Parameters/Returns/Examples sections with dashes
- sphinx: :param name: :type name: :returns: :rtype:
- jsdoc: @param {type} name @returns {type}

Return ONLY valid JSON:
{
  "documented_code": "<original code with complete docstrings>",
  "readme_section": "<markdown README section, ready to paste>",
  "api_reference": "<markdown API reference with all public APIs>"
}"""


def generate_docs(req: DocsGenRequest) -> DocsGenResponse:
    user = (
        f"Language: {req.language}\n"
        f"Doc style: {req.doc_style}\n"
        f"Include working examples: {req.include_examples}\n\n"
        f"Code:\n```{req.language}\n{req.code}\n```"
    )
    raw = ask(SYSTEM, user, max_tokens=8000)

    # Try to extract JSON
    match = re.search(r'\{[\s\S]*\}', raw)
    if not match:
        # Fallback: return original code untouched
        return DocsGenResponse(documented_code=req.code, readme_section="", api_reference="")

    import json
    try:
        data = json.loads(match.group())
    except Exception:
        return DocsGenResponse(documented_code=req.code, readme_section="", api_reference="")

    return DocsGenResponse(
        documented_code=data.get("documented_code", req.code),
        readme_section=data.get("readme_section", ""),
        api_reference=data.get("api_reference", ""),
    )
