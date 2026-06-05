"""Supply Chain Poison Detector — Deep Dependency Attack Surface Analysis.

Detects typosquatting, dependency confusion, malicious commit injection,
maintainer compromise signals, and abandoned package risks. Team+ feature.
"""
import re
from features.ai_base import ask_json
from models import SupplyChainRequest, SupplyChainResponse

SYSTEM = """You are a supply chain security expert specializing in dependency poisoning attacks.
Your job is to analyze package dependency files and identify supply chain attack vectors that
traditional tools (npm audit, pip-audit) completely miss.

Attack types to detect:

1. TYPOSQUATTING: Package names that are one keystroke away from popular packages
   - Examples: 'requets' (requests), 'coloers' (colors), 'lodahs' (lodash)
   - Check for: transposed chars, missing chars, extra chars, homoglyphs

2. DEPENDENCY CONFUSION: Internal package names that could be hijacked on public registries
   - Internal names: @company/pkg, company-internal-lib, private-utils
   - If an attacker publishes these on npm/PyPI with higher version numbers...

3. MALICIOUS COMMIT INJECTION: Packages where maintainer was recently compromised
   - Signs: sudden version bump, new maintainer, unusual new dependencies, obfuscated code

4. MAINTAINER COMPROMISE INDICATORS: Packages at risk of account takeover
   - Signs: single maintainer, no 2FA indicators, dormant maintainer, email domain changes

5. ABANDONED PACKAGES: Unmaintained packages that may never get security patches
   - Signs: last update >2 years, no security policy, no active maintainers

6. VERSION PINNING ATTACKS: Packages pinned to known-compromised versions

7. PROTESTWARE RISK: Packages with known political/protest behavior history

8. PHANTOM PACKAGES: Dependencies of dependencies you don't know about

Respond ONLY with valid JSON:
{
  "poison_score": <0-100, overall supply chain risk>,
  "risk_summary": "<executive summary>",
  "poisoned_packages": [
    {
      "name": "<package name>",
      "risk_type": "<typosquat|dep_confusion|malicious_commit|maintainer_compromise|abandoned|version_pinning|protestware>",
      "severity": "<critical|high|medium|low>",
      "confidence": <0-100>,
      "evidence": "<specific evidence for this risk>",
      "safe_alternative": "<what to use instead>",
      "remediation": "<specific fix>"
    }
  ],
  "dependency_confusion_risks": [
    {"package": "<name>", "reason": "<why it could be confused>", "risk_level": "<high|medium|low>"}
  ],
  "typosquat_candidates": [
    {"found": "<suspicious name>", "likely_target": "<real package name>", "similarity": <0-100>}
  ],
  "abandoned_packages": [
    {"name": "<name>", "last_known_update": "<estimate>", "concern": "<why this matters>"}
  ],
  "critical_dependency_tree_risks": ["<transitive dependency risks>"],
  "sbom_recommendations": ["<software bill of materials improvements>"],
  "lock_file_recommendation": "<pip freeze/package-lock.json advice>",
  "private_registry_recommendation": "<should they use a private registry>",
  "total_packages_analyzed": <count>,
  "clean_packages": <count>,
  "remediation_priority": ["<ordered list of what to fix first>"]
}"""


def _count_packages(content: str, manager: str) -> int:
    if manager in ("pip", "poetry"):
        return len([l for l in content.split('\n') if l.strip() and not l.startswith('#') and '=' in l])
    elif manager in ("npm", "yarn"):
        return content.count('"version"')
    return len([l for l in content.split('\n') if l.strip()])


def scan_supply_chain(req: SupplyChainRequest) -> SupplyChainResponse:
    pkg_count = _count_packages(req.requirements_content, req.package_manager)

    user = f"""Analyze this dependency file for supply chain attack vectors:

Package Manager: {req.package_manager}
Project Type: {req.project_type or 'Unknown'}
Approximate Package Count: {pkg_count}

--- DEPENDENCY FILE ---
{req.requirements_content}
--- END ---

Focus on attacks that npm audit / pip-audit would MISS. Be thorough on typosquatting."""

    data = ask_json(SYSTEM, user, max_tokens=5000)

    if not data:
        return SupplyChainResponse(
            poison_score=0,
            risk_summary="Analysis failed.",
            poisoned_packages=[],
            dependency_confusion_risks=[],
            typosquat_candidates=[],
            abandoned_packages=[],
            critical_dependency_tree_risks=[],
            sbom_recommendations=[],
            lock_file_recommendation="",
            private_registry_recommendation="",
            total_packages_analyzed=pkg_count,
            clean_packages=pkg_count,
            remediation_priority=[],
        )

    clean = data.get("clean_packages", max(0, pkg_count - len(data.get("poisoned_packages", []))))
    return SupplyChainResponse(
        poison_score=int(data.get("poison_score", 0)),
        risk_summary=data.get("risk_summary", ""),
        poisoned_packages=data.get("poisoned_packages", []),
        dependency_confusion_risks=data.get("dependency_confusion_risks", []),
        typosquat_candidates=data.get("typosquat_candidates", []),
        abandoned_packages=data.get("abandoned_packages", []),
        critical_dependency_tree_risks=data.get("critical_dependency_tree_risks", []),
        sbom_recommendations=data.get("sbom_recommendations", []),
        lock_file_recommendation=data.get("lock_file_recommendation", ""),
        private_registry_recommendation=data.get("private_registry_recommendation", ""),
        total_packages_analyzed=int(data.get("total_packages_analyzed", pkg_count)),
        clean_packages=int(clean),
        remediation_priority=data.get("remediation_priority", []),
    )
