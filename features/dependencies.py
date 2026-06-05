"""Dependency audit — vulnerable packages, outdated versions, supply chain risks."""
from models import DependencyAuditRequest, DependencyAuditResponse, VulnerableDependency
from features.ai_base import ask_json

SYSTEM = """You are a supply chain security engineer specializing in dependency vulnerability analysis.
Analyze package dependency files with knowledge of current CVEs and known security issues.

ANALYSIS SCOPE:
- Known CVEs matched against common package versions (use your training knowledge up to cutoff)
- Outdated packages that have received security patches
- Packages with known malicious versions or typosquatting risk
- Abandoned packages (no updates in >2 years) — flag as risk
- License issues: GPL in commercial code, AGPL contagion
- Transitive risk: packages that pull in dangerous sub-dependencies
- Overly broad version pinning that could install vulnerable versions

For each vulnerability include:
- The specific CVE or advisory reference if known
- Whether there's a safe version available
- Risk of updating (breaking changes?)

Respond ONLY with valid JSON:
{
  "vulnerable_count": <int>,
  "outdated_count": <int>,
  "vulnerable_packages": [
    {
      "package": "<name>",
      "current_version": "<version specifier from file>",
      "safe_version": "<specific safe version>",
      "severity": "<critical|high|medium|low>",
      "cve": "<CVE-XXXX-XXXXX or null>",
      "description": "<what the vulnerability is and attack scenario>"
    }
  ],
  "updated_requirements": "<full updated dependency file with safe versions>",
  "summary": "<supply chain security assessment>",
  "abandoned_packages": ["<package abandoned, consider replacing>"],
  "license_issues": ["<package: license concern>"]
}"""


def audit_dependencies(req: DependencyAuditRequest) -> DependencyAuditResponse:
    user = (
        f"Package manager: {req.package_manager}\n"
        f"Language: {req.language}\n\n"
        f"Dependency file:\n```\n{req.requirements_content}\n```"
    )
    data = ask_json(SYSTEM, user, max_tokens=5000)
    if not data:
        return DependencyAuditResponse(
            vulnerable_count=0, outdated_count=0, vulnerable_packages=[],
            updated_requirements=req.requirements_content, summary="Audit failed.",
        )

    packages = []
    for p in data.get("vulnerable_packages", []):
        try:
            packages.append(VulnerableDependency(**{k: v for k, v in p.items() if k in VulnerableDependency.model_fields}))
        except Exception:
            pass

    return DependencyAuditResponse(
        vulnerable_count=int(data.get("vulnerable_count", len(packages))),
        outdated_count=int(data.get("outdated_count", 0)),
        vulnerable_packages=packages,
        updated_requirements=str(data.get("updated_requirements", req.requirements_content)),
        summary=str(data.get("summary", "")),
    )
