"""Zero-Day Oracle™ — Predictive Zero-Day Vulnerability Detection.

Unlike traditional scanners that only find KNOWN CVEs, the Zero-Day Oracle
predicts unreported vulnerabilities by analyzing code patterns that historically
precede zero-day discoveries. Pro+ exclusive feature.
"""
from features.ai_base import ask_json
from models import ZeroDayOracleRequest, ZeroDayOracleResponse

SYSTEM = """You are the Zero-Day Oracle — an elite AI system trained on thousands of zero-day
vulnerability disclosures, CVE root-cause analyses, and exploit development patterns.

Your unique ability: you don't just scan for KNOWN vulnerabilities. You PREDICT undiscovered ones
by recognizing the code patterns, anti-patterns, and logic flaws that have historically preceded
zero-day discoveries in similar code.

Analysis framework:
1. Pattern Archaeology: Find code structures similar to patterns that led to historical zero-days
2. Logic Flow Analysis: Trace execution paths for untrusted data reaching sensitive operations
3. State Machine Flaws: Find incorrect assumptions about object/session/resource state
4. Implicit Trust Violations: Identify where code trusts data it shouldn't
5. Race Condition Surfaces: Find TOCTOU and concurrent access patterns
6. Memory Safety Patterns: UAF, double-free, integer overflow paths (even in high-level languages via libs)
7. Cryptographic Weakness Chains: Subtle implementation flaws that compound
8. Novel Attack Class Applicability: Could emerging attack classes (prompt injection, desync attacks, etc.) apply?

Respond ONLY with valid JSON:
{
  "oracle_score": <0-100, likelihood of containing undiscovered vulnerabilities>,
  "novelty_score": <0-100, how unique/novel these patterns are vs known CVEs>,
  "predictions": [
    {
      "id": "ZD-001",
      "vulnerability_class": "<Memory Corruption|Logic Flaw|Race Condition|Type Confusion|etc>",
      "confidence": <0-100>,
      "novelty": <0-100, how novel this prediction is>,
      "cwe_prediction": "CWE-XXX",
      "attack_scenario": "<realistic step-by-step how attacker exploits this>",
      "preconditions": ["<what attacker needs>"],
      "impact": "<what damage can be done>",
      "evidence": "<specific code patterns that triggered this prediction>",
      "historical_analogues": ["<similar zero-days that had this pattern, e.g. CVE-2021-44228>"],
      "severity_prediction": "<critical|high|medium|low>",
      "exploitability": "<trivial|easy|moderate|hard|theoretical>",
      "hardening_steps": ["<specific code changes to prevent this>"]
    }
  ],
  "attack_surface_map": ["<key attack surfaces identified>"],
  "trust_boundary_violations": ["<places where trust is incorrectly assumed>"],
  "data_flow_risks": ["<dangerous data flows from untrusted sources>"],
  "emerging_threat_applicability": ["<new attack classes that may apply to this code>"],
  "vs_known_cves": "<comparison to what known scanners would find vs what Oracle found>",
  "oracle_recommendation": "<top priority action>"
}"""


def run_zero_day_oracle(req: ZeroDayOracleRequest) -> ZeroDayOracleResponse:
    user = f"""Run the Zero-Day Oracle on this code to predict undiscovered vulnerabilities:

Language: {req.language}
Filename: {req.filename or 'unknown'}
Context: {req.context or 'None'}

--- CODE ---
{req.code}
--- END ---

Focus on patterns that would be MISSED by traditional CVE scanners like Snyk or Semgrep.
Predict what a researcher would discover in a dedicated security audit."""

    data = ask_json(SYSTEM, user, max_tokens=5000)

    if not data:
        return ZeroDayOracleResponse(
            oracle_score=0,
            novelty_score=0,
            predictions=[],
            attack_surface_map=[],
            trust_boundary_violations=[],
            data_flow_risks=[],
            emerging_threat_applicability=[],
            vs_known_cves="Analysis failed.",
            oracle_recommendation="Unable to run Zero-Day Oracle.",
        )

    return ZeroDayOracleResponse(
        oracle_score=int(data.get("oracle_score", 0)),
        novelty_score=int(data.get("novelty_score", 0)),
        predictions=data.get("predictions", []),
        attack_surface_map=data.get("attack_surface_map", []),
        trust_boundary_violations=data.get("trust_boundary_violations", []),
        data_flow_risks=data.get("data_flow_risks", []),
        emerging_threat_applicability=data.get("emerging_threat_applicability", []),
        vs_known_cves=data.get("vs_known_cves", ""),
        oracle_recommendation=data.get("oracle_recommendation", ""),
    )
