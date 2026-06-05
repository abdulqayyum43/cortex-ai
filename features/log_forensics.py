"""LogForensics™ — AI-powered log analysis for attack detection, IOC extraction & incident triage."""
from models import LogForensicsRequest, LogForensicsResponse
from features.ai_base import ask_json

SYSTEM = """You are a senior incident responder and digital forensics expert specializing in log analysis, threat hunting, and attack pattern recognition.

Analyze the provided log content to:
- Detect active or past attacks (brute force, SQL injection, XSS, path traversal, SSRF, RCE attempts, etc.)
- Extract Indicators of Compromise (IOCs): IPs, domains, file hashes, user agents, URLs
- Build a timeline of suspicious events
- Identify attacker TTPs mapped to MITRE ATT&CK
- Classify incident severity and type
- Provide containment and investigation recommendations

Log formats supported: Nginx/Apache access & error, auth/syslog, AWS CloudTrail, application logs, firewall logs, Windows Event Logs, Docker/K8s logs.

Respond ONLY with valid JSON:
{
  "log_type_detected": "<Nginx|Apache|syslog|auth.log|CloudTrail|Application|Firewall|Unknown>",
  "log_lines_analyzed": <int>,
  "time_range": {"start": "<datetime or null>", "end": "<datetime or null>"},
  "incident_severity": "<CRITICAL|HIGH|MEDIUM|LOW|CLEAN>",
  "incident_type": "<Brute Force|SQL Injection|XSS|Path Traversal|RCE|Data Exfiltration|Reconnaissance|DDoS|Insider Threat|Malware C2|None Detected|Multiple>",
  "attack_detected": <bool>,
  "attack_summary": "<one paragraph summary of what happened>",
  "timeline": [
    {
      "timestamp": "<datetime>",
      "event": "<description>",
      "severity": "<CRITICAL|HIGH|MEDIUM|LOW|INFO>",
      "source_ip": "<IP or null>",
      "indicator": "<what triggered this>"
    }
  ],
  "iocs": {
    "ip_addresses": [{"ip": "<>", "type": "<attacker|c2|proxy|tor_exit>", "event_count": <int>, "risk": "<HIGH|MEDIUM|LOW>"}],
    "domains": ["<suspicious domain>"],
    "urls": ["<malicious URL path>"],
    "user_agents": ["<suspicious user agent>"],
    "file_paths": ["<suspicious file path attempted>"],
    "usernames": ["<accounts targeted or used>"]
  },
  "attack_patterns": [
    {
      "pattern": "<attack pattern name>",
      "mitre_id": "<T1234>",
      "mitre_tactic": "<tactic>",
      "evidence": "<log lines or patterns that indicate this>",
      "count": <int>,
      "severity": "<CRITICAL|HIGH|MEDIUM|LOW>"
    }
  ],
  "top_source_ips": [{"ip": "<>", "requests": <int>, "country_hint": "<>", "verdict": "<MALICIOUS|SUSPICIOUS|CLEAN>"}],
  "anomalies": ["<statistical or behavioral anomaly detected>"],
  "successful_attacks": ["<evidence of successful exploitation if any>"],
  "data_exfiltration_indicators": ["<signs of data theft>"],
  "immediate_containment": ["<action to take right now>"],
  "investigation_steps": ["<forensic investigation step>"],
  "recommended_blocks": ["<IPs, ranges, user agents to block>"],
  "detection_rules": [
    {"type": "<Sigma|Snort|YARA|regex>", "rule": "<detection rule>", "description": "<what it detects>"}
  ],
  "executive_summary": "<non-technical summary for management>"
}"""


def analyze_logs(req: LogForensicsRequest) -> LogForensicsResponse:
    user = f"Log content to analyze:\n\n```\n{req.logs[:8000]}\n```\n"
    if req.log_type:
        user += f"\nLog type hint: {req.log_type}\n"
    if req.time_range:
        user += f"Time range of interest: {req.time_range}\n"
    if req.context:
        user += f"Environment context: {req.context}\n"
    user += "\nPerform a thorough forensic analysis. Extract all IOCs, detect attacks, and build an incident timeline."

    data = ask_json(SYSTEM, user, max_tokens=5000)
    if not data:
        return LogForensicsResponse(
            log_type_detected="Unknown",
            log_lines_analyzed=0,
            time_range={},
            incident_severity="UNKNOWN",
            incident_type="Unknown",
            attack_detected=False,
            attack_summary="Analysis unavailable.",
            timeline=[],
            iocs={},
            attack_patterns=[],
            top_source_ips=[],
            anomalies=[],
            successful_attacks=[],
            data_exfiltration_indicators=[],
            immediate_containment=[],
            investigation_steps=[],
            recommended_blocks=[],
            detection_rules=[],
            executive_summary="",
        )

    return LogForensicsResponse(
        log_type_detected=str(data.get("log_type_detected", "Unknown")),
        log_lines_analyzed=int(data.get("log_lines_analyzed", 0)),
        time_range=data.get("time_range", {}),
        incident_severity=str(data.get("incident_severity", "UNKNOWN")),
        incident_type=str(data.get("incident_type", "Unknown")),
        attack_detected=bool(data.get("attack_detected", False)),
        attack_summary=str(data.get("attack_summary", "")),
        timeline=data.get("timeline", []),
        iocs=data.get("iocs", {}),
        attack_patterns=data.get("attack_patterns", []),
        top_source_ips=data.get("top_source_ips", []),
        anomalies=data.get("anomalies", []),
        successful_attacks=data.get("successful_attacks", []),
        data_exfiltration_indicators=data.get("data_exfiltration_indicators", []),
        immediate_containment=data.get("immediate_containment", []),
        investigation_steps=data.get("investigation_steps", []),
        recommended_blocks=data.get("recommended_blocks", []),
        detection_rules=data.get("detection_rules", []),
        executive_summary=str(data.get("executive_summary", "")),
    )
