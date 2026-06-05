"""ThreatDNA™ — Behavioral Attack Fingerprinting Engine.

EXCLUSIVE FEATURE: Generates a unique DNA fingerprint for every attack pattern,
mapping behavioral signatures to MITRE ATT&CK tactics, APT group similarities,
and kill chain positions. No other platform does this at this price point.
"""
import hashlib
import re
from features.ai_base import ask_json
from models import ThreatDNARequest, ThreatDNAResponse

SYSTEM = """You are an elite threat intelligence analyst and behavioral attack fingerprinting expert.
Your job is to analyze attack patterns, malicious code, logs, or IOCs and generate a unique
behavioral DNA fingerprint for the threat — like a genetic fingerprint but for cyberattacks.

Analyze deeply for:
- Attacker behavioral patterns (HOW they move, not just WHAT they do)
- MITRE ATT&CK tactic and technique chains (ordered by kill chain phase)
- APT group behavioral similarities (Lazarus, Sandworm, APT28, APT41, Cozy Bear, etc.)
- Kill chain phase (Recon, Weaponize, Deliver, Exploit, Install, C2, Exfil)
- Persistence mechanisms, lateral movement indicators, C2 patterns
- Attacker skill level assessment
- Unique behavioral markers that identify this specific threat actor

Respond ONLY with valid JSON:
{
  "dna_string": "<short 12-char alphanumeric DNA code like TH-A3F9-B2C1>",
  "threat_name": "<descriptive name for this threat pattern>",
  "confidence": <0-100>,
  "kill_chain_phase": "<Reconnaissance|Weaponization|Delivery|Exploitation|Installation|Command & Control|Actions on Objectives>",
  "kill_chain_completeness": <0-100, how complete the kill chain is>,
  "mitre_tactics": ["<TA0001 - Initial Access>", ...],
  "mitre_techniques": [
    {"id": "T1059.001", "name": "PowerShell", "evidence": "<what in the input triggered this>"}
  ],
  "technique_chain": ["<step 1>", "<step 2>", ...],
  "apt_similarities": [
    {"group": "Lazarus Group", "nation": "North Korea", "similarity_score": 78, "matching_behaviors": ["<behavior>"]}
  ],
  "skill_level": "<script_kiddie|low|medium|high|nation_state>",
  "persistence_indicators": ["<indicator>"],
  "lateral_movement_risk": "<none|low|medium|high|critical>",
  "c2_patterns": ["<pattern>"],
  "unique_markers": ["<behavioral marker unique to this actor>"],
  "estimated_dwell_time": "<how long attacker may have been in environment>",
  "data_at_risk": ["<type of data this TTP chain targets>"],
  "analyst_notes": "<key observations and red flags>",
  "threat_summary": "<2-sentence executive summary>"
}"""


def _generate_dna_prefix(content: str) -> str:
    """Generate a deterministic DNA prefix from content hash."""
    h = hashlib.sha256(content.encode()).hexdigest()[:8].upper()
    return f"TH-{h[:4]}-{h[4:8]}"


def analyze_threat_dna(req: ThreatDNARequest) -> ThreatDNAResponse:
    content = req.content
    dna_prefix = _generate_dna_prefix(content)

    user = f"""Analyze this threat data and generate a ThreatDNA fingerprint:

Content Type: {req.content_type}
Context: {req.context or 'None provided'}

--- THREAT DATA ---
{content}
--- END ---

Generate the DNA fingerprint. The dna_string should start with: {dna_prefix}"""

    data = ask_json(SYSTEM, user, max_tokens=4000)

    if not data:
        return ThreatDNAResponse(
            dna_string=dna_prefix,
            threat_name="Analysis Failed",
            confidence=0,
            kill_chain_phase="Unknown",
            kill_chain_completeness=0,
            mitre_tactics=[],
            mitre_techniques=[],
            technique_chain=[],
            apt_similarities=[],
            skill_level="unknown",
            persistence_indicators=[],
            lateral_movement_risk="unknown",
            c2_patterns=[],
            unique_markers=[],
            estimated_dwell_time="Unknown",
            data_at_risk=[],
            analyst_notes="Analysis failed.",
            threat_summary="Unable to generate ThreatDNA fingerprint.",
        )

    return ThreatDNAResponse(
        dna_string=data.get("dna_string", dna_prefix),
        threat_name=data.get("threat_name", "Unknown Threat"),
        confidence=int(data.get("confidence", 50)),
        kill_chain_phase=data.get("kill_chain_phase", "Unknown"),
        kill_chain_completeness=int(data.get("kill_chain_completeness", 0)),
        mitre_tactics=data.get("mitre_tactics", []),
        mitre_techniques=data.get("mitre_techniques", []),
        technique_chain=data.get("technique_chain", []),
        apt_similarities=data.get("apt_similarities", []),
        skill_level=data.get("skill_level", "medium"),
        persistence_indicators=data.get("persistence_indicators", []),
        lateral_movement_risk=data.get("lateral_movement_risk", "unknown"),
        c2_patterns=data.get("c2_patterns", []),
        unique_markers=data.get("unique_markers", []),
        estimated_dwell_time=data.get("estimated_dwell_time", "Unknown"),
        data_at_risk=data.get("data_at_risk", []),
        analyst_notes=data.get("analyst_notes", ""),
        threat_summary=data.get("threat_summary", ""),
    )
