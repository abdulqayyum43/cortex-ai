from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any, Literal
from datetime import datetime
import uuid


def new_id() -> str:
    return str(uuid.uuid4())


# ── Agent Models ────────────────────────────────────────────────────────────

class AgentTaskRequest(BaseModel):
    task: str = Field(..., description="Natural language task description")
    repo_path: Optional[str] = None
    context_files: Optional[List[str]] = []
    max_iterations: int = 20
    auto_commit: bool = False
    run_tests: bool = True


class SubAgentConfig(BaseModel):
    name: str
    task: str
    repo_path: Optional[str] = None


class TeamTaskRequest(BaseModel):
    objective: str
    agents: List[SubAgentConfig]
    repo_path: Optional[str] = None


class AgentStep(BaseModel):
    step: int
    action: str
    tool: Optional[str] = None
    result: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class AgentTaskResponse(BaseModel):
    task_id: str = Field(default_factory=new_id)
    status: Literal["pending", "running", "completed", "failed"] = "pending"
    task: str
    steps: List[AgentStep] = []
    result: Optional[str] = None
    files_modified: List[str] = []
    tests_passed: Optional[bool] = None
    error: Optional[str] = None
    tokens_used: int = 0
    created_at: datetime = Field(default_factory=datetime.utcnow)


# ── Code Analysis Models ────────────────────────────────────────────────────

class CodeInput(BaseModel):
    code: str
    language: Optional[str] = "python"
    filename: Optional[str] = None
    context: Optional[str] = None


class ReviewIssue(BaseModel):
    severity: Literal["critical", "high", "medium", "low", "info"]
    category: str
    line: Optional[int] = None
    message: str
    suggestion: str


class CodeReviewResponse(BaseModel):
    score: int = Field(..., ge=0, le=100)
    grade: str
    issues: List[ReviewIssue] = []
    summary: str
    strengths: List[str] = []
    recommendations: List[str] = []


class SecurityVulnerability(BaseModel):
    severity: Literal["critical", "high", "medium", "low"]
    cve: Optional[str] = None
    owasp_category: Optional[str] = None
    line: Optional[int] = None
    description: str
    remediation: str


class SecurityScanResponse(BaseModel):
    risk_score: int = Field(..., ge=0, le=100)
    vulnerabilities: List[SecurityVulnerability] = []
    summary: str
    compliant: bool
    scan_time: datetime = Field(default_factory=datetime.utcnow)


class TestGenRequest(BaseModel):
    code: str
    language: str = "python"
    framework: str = "pytest"
    coverage_target: int = 80


class TestGenResponse(BaseModel):
    tests: str
    test_count: int
    estimated_coverage: int
    framework: str


class ComplianceRequest(BaseModel):
    code: str
    standards: List[Literal["GDPR", "HIPAA", "SOC2", "PCI-DSS", "ISO27001"]] = ["GDPR"]
    language: str = "python"


class ComplianceViolation(BaseModel):
    standard: str
    rule: str
    severity: Literal["critical", "high", "medium", "low"]
    description: str
    remediation: str
    line: Optional[int] = None


class ComplianceResponse(BaseModel):
    compliant: bool
    score: int
    violations: List[ComplianceViolation] = []
    summary: str
    standards_checked: List[str]


class TechDebtRequest(BaseModel):
    code: str
    language: str = "python"
    repo_context: Optional[str] = None


class TechDebtItem(BaseModel):
    category: str
    severity: Literal["critical", "high", "medium", "low"]
    effort_hours: float
    description: str
    location: Optional[str] = None
    refactoring_suggestion: str


class TechDebtResponse(BaseModel):
    debt_score: int
    total_effort_hours: float
    items: List[TechDebtItem] = []
    priority_order: List[str] = []
    summary: str


class ModernizeRequest(BaseModel):
    code: str
    source_language: str
    target_language: Optional[str] = None
    framework_from: Optional[str] = None
    framework_to: Optional[str] = None
    goals: Optional[List[str]] = []


class ModernizeResponse(BaseModel):
    modernized_code: str
    changes_summary: List[str] = []
    breaking_changes: List[str] = []
    migration_steps: List[str] = []


class ArchitectureRequest(BaseModel):
    code: Optional[str] = None
    repo_path: Optional[str] = None
    description: Optional[str] = None
    diagram_type: Literal["system", "sequence", "class", "er", "flowchart"] = "system"


class ArchitectureResponse(BaseModel):
    diagram_mermaid: str
    diagram_type: str
    components: List[Dict[str, Any]] = []
    description: str


class IncidentRequest(BaseModel):
    logs: str
    error_message: Optional[str] = None
    stack_trace: Optional[str] = None
    service_name: Optional[str] = None
    environment: str = "production"


class IncidentResponse(BaseModel):
    root_cause: str
    severity: Literal["critical", "high", "medium", "low"]
    affected_components: List[str] = []
    immediate_actions: List[str] = []
    long_term_fixes: List[str] = []
    estimated_resolution_minutes: int
    postmortem_template: str


class DependencyAuditRequest(BaseModel):
    requirements_content: str
    package_manager: Literal["pip", "npm", "yarn", "cargo", "go"] = "pip"
    language: str = "python"


class VulnerableDependency(BaseModel):
    package: str
    current_version: str
    safe_version: str
    severity: Literal["critical", "high", "medium", "low"]
    cve: Optional[str] = None
    description: str


class DependencyAuditResponse(BaseModel):
    vulnerable_count: int
    outdated_count: int
    vulnerable_packages: List[VulnerableDependency] = []
    updated_requirements: str
    summary: str


class BugPredictRequest(BaseModel):
    code: str
    language: str = "python"
    git_diff: Optional[str] = None


class BugRisk(BaseModel):
    risk_level: Literal["critical", "high", "medium", "low"]
    probability: float
    bug_type: str
    location: Optional[str] = None
    description: str
    prevention: str


class BugPredictResponse(BaseModel):
    overall_risk: Literal["critical", "high", "medium", "low"]
    risk_score: int
    predicted_bugs: List[BugRisk] = []
    summary: str


class MigrationRequest(BaseModel):
    models_code: str
    language: str = "python"
    orm: Literal["sqlalchemy", "django", "prisma", "sequelize"] = "sqlalchemy"
    migration_name: str = "auto_migration"


class MigrationResponse(BaseModel):
    migration_code: str
    rollback_code: str
    steps: List[str] = []
    warnings: List[str] = []


class IaCRequest(BaseModel):
    description: str
    cloud_provider: Literal["aws", "gcp", "azure", "kubernetes"] = "aws"
    tool: Literal["terraform", "pulumi", "cdk", "helm"] = "terraform"
    services: Optional[List[str]] = []


class IaCResponse(BaseModel):
    code: str
    tool: str
    cloud_provider: str
    resources: List[str] = []
    estimated_monthly_cost: Optional[str] = None
    deployment_steps: List[str] = []


class SprintPlanRequest(BaseModel):
    epic_description: str
    team_size: int = 3
    sprint_duration_days: int = 14
    tech_stack: Optional[List[str]] = []
    existing_tasks: Optional[List[str]] = []


class SprintTask(BaseModel):
    title: str
    description: str
    story_points: int
    priority: Literal["high", "medium", "low"]
    assignee_type: str
    acceptance_criteria: List[str] = []


class SprintPlanResponse(BaseModel):
    sprint_goal: str
    tasks: List[SprintTask] = []
    total_points: int
    recommended_capacity: int
    risks: List[str] = []


class OnboardingRequest(BaseModel):
    repo_path: Optional[str] = None
    code_sample: Optional[str] = None
    role: str = "backend developer"
    experience_level: Literal["junior", "mid", "senior"] = "mid"


class OnboardingResponse(BaseModel):
    architecture_overview: str
    key_components: List[Dict[str, str]] = []
    getting_started_steps: List[str] = []
    important_patterns: List[str] = []
    gotchas: List[str] = []
    learning_path: List[str] = []


class DocsGenRequest(BaseModel):
    code: str
    language: str = "python"
    doc_style: Literal["google", "numpy", "sphinx", "jsdoc"] = "google"
    include_examples: bool = True


class DocsGenResponse(BaseModel):
    documented_code: str
    readme_section: str
    api_reference: str


class ROIRequest(BaseModel):
    team_size: int
    avg_hourly_rate: float = 75.0
    tasks_automated_per_week: int = 10
    avg_task_minutes_saved: int = 30
    bugs_prevented_per_month: int = 5
    avg_bug_fix_hours: float = 4.0


class ROIResponse(BaseModel):
    weekly_hours_saved: float
    monthly_hours_saved: float
    monthly_cost_saved: float
    annual_cost_saved: float
    roi_percentage: float
    payback_period_months: float
    breakdown: Dict[str, float] = {}


# ── Scheduler & Hooks ───────────────────────────────────────────────────────

class ScheduledJob(BaseModel):
    id: str = Field(default_factory=new_id)
    name: str
    task: str
    cron_expression: str
    repo_path: Optional[str] = None
    enabled: bool = True
    last_run: Optional[datetime] = None
    next_run: Optional[datetime] = None


class Hook(BaseModel):
    id: str = Field(default_factory=new_id)
    name: str
    trigger: Literal["before_edit", "after_edit", "before_commit", "after_commit", "on_error", "on_test_fail"]
    command: str
    enabled: bool = True


class SlashCommand(BaseModel):
    id: str = Field(default_factory=new_id)
    name: str
    description: str
    prompt_template: str
    author: Optional[str] = None
    public: bool = False
    usage_count: int = 0


# ── Knowledge Base ──────────────────────────────────────────────────────────

class KnowledgeEntry(BaseModel):
    id: str = Field(default_factory=new_id)
    title: str
    content: str
    tags: List[str] = []
    category: Literal["pattern", "standard", "decision", "gotcha", "workflow"]
    created_at: datetime = Field(default_factory=datetime.utcnow)


# ── Marketplace ─────────────────────────────────────────────────────────────

class MarketplaceItem(BaseModel):
    id: str = Field(default_factory=new_id)
    name: str
    description: str
    type: Literal["slash_command", "agent_template", "hook"]
    content: str
    author: str
    price: float = 0.0
    downloads: int = 0
    rating: float = 5.0
    tags: List[str] = []
    public: bool = False
    created_at: datetime = Field(default_factory=datetime.utcnow)


# ── Billing ─────────────────────────────────────────────────────────────────

class CheckoutRequest(BaseModel):
    plan: Literal["pro", "team", "enterprise"]
    billing_period: Literal["monthly", "annual"] = "monthly"
    success_url: Optional[str] = None
    cancel_url: Optional[str] = None


class KeyProvisionRequest(BaseModel):
    admin_secret: str
    label: Optional[str] = ""
    tier: Literal["free", "pro", "team", "enterprise"] = "free"


class KeyProvisionResponse(BaseModel):
    api_key: str
    tier: str
    label: str


# ── Discipline Agents / UltraWork ────────────────────────────────────────────

class DisciplineRequest(BaseModel):
    objective: str
    repo_path: Optional[str] = None
    agents: Optional[List[str]] = None  # e.g. ["hephaestus", "oracle"]


class UltraWorkRequest(BaseModel):
    objective: str
    repo_path: Optional[str] = None
    max_loops: int = 5


class IntentGateRequest(BaseModel):
    request: str
    context: Optional[str] = None


class RalphLoopRequest(BaseModel):
    objective: str
    repo_path: Optional[str] = None
    max_iterations: int = 15


# ── Background Agents ────────────────────────────────────────────────────────

class BackgroundAgentSpec(BaseModel):
    specialist: str  # hephaestus | oracle | librarian | explore
    task: str


class BackgroundAgentsRequest(BaseModel):
    agents: List[BackgroundAgentSpec]
    repo_path: Optional[str] = None


# ── Comment Checker ──────────────────────────────────────────────────────────

class CommentCheckRequest(BaseModel):
    code: str
    language: str = "python"


# ── Tmux ────────────────────────────────────────────────────────────────────

class TmuxCreateRequest(BaseModel):
    session_name: str
    working_dir: Optional[str] = None


class TmuxSendRequest(BaseModel):
    session_name: str
    command: str
    enter: bool = True


class TmuxCaptureRequest(BaseModel):
    session_name: str
    lines: int = 50


# ── MCP / External Search ────────────────────────────────────────────────────

class ExaSearchRequest(BaseModel):
    query: str
    num_results: int = 5


class Context7Request(BaseModel):
    library: str
    topic: Optional[str] = None


class GrepAppRequest(BaseModel):
    query: str
    language: Optional[str] = None


# ── Prometheus Planner ───────────────────────────────────────────────────────

class PrometheusInterviewRequest(BaseModel):
    objective: str
    context: Optional[str] = None


class PrometheusBuildPlanRequest(BaseModel):
    objective: str
    questions: List[str]
    answers: List[str]


class PrometheusQuickPlanRequest(BaseModel):
    objective: str
    context: Optional[str] = None


# ── Init Deep ────────────────────────────────────────────────────────────────

class InitDeepRequest(BaseModel):
    project_path: str
    overwrite: bool = False
    max_depth: int = 3
    dry_run: bool = False


# ── ThreatDNA™ ───────────────────────────────────────────────────────────────

class ThreatDNARequest(BaseModel):
    content: str = Field(..., description="Code, logs, IOCs, malware sample, or attack patterns to fingerprint")
    content_type: Literal["code", "logs", "iocs", "malware", "network_traffic", "mixed"] = "mixed"
    context: Optional[str] = None


class ThreatDNAResponse(BaseModel):
    dna_string: str
    threat_name: str
    confidence: int
    kill_chain_phase: str
    kill_chain_completeness: int
    mitre_tactics: List[str]
    mitre_techniques: List[Dict[str, Any]]
    technique_chain: List[str]
    apt_similarities: List[Dict[str, Any]]
    skill_level: str
    persistence_indicators: List[str]
    lateral_movement_risk: str
    c2_patterns: List[str]
    unique_markers: List[str]
    estimated_dwell_time: str
    data_at_risk: List[str]
    analyst_notes: str
    threat_summary: str
    generated_at: datetime = Field(default_factory=datetime.utcnow)


# ── APT Attribution Engine ────────────────────────────────────────────────────

class APTAttributionRequest(BaseModel):
    content: str = Field(..., description="Logs, malware code, IOCs, or attack patterns to attribute")
    content_type: Literal["logs", "malware", "iocs", "ttps", "network", "mixed"] = "mixed"
    context: Optional[str] = None


class APTAttributionResponse(BaseModel):
    primary_attribution: Dict[str, Any]
    alternative_attributions: List[Dict[str, Any]]
    matching_ttps: List[Dict[str, Any]]
    mitre_groups: List[str]
    iocs_identified: List[Dict[str, Any]]
    campaign_similarities: List[Dict[str, Any]]
    false_flag_indicators: List[str]
    targeting_profile: str
    motivation: str
    sophistication_level: str
    analyst_notes: str
    attribution_summary: str
    analyzed_at: datetime = Field(default_factory=datetime.utcnow)


# ── Zero-Day Oracle™ ──────────────────────────────────────────────────────────

class ZeroDayOracleRequest(BaseModel):
    code: str
    language: str = "python"
    filename: Optional[str] = None
    context: Optional[str] = None


class ZeroDayOracleResponse(BaseModel):
    oracle_score: int = Field(..., ge=0, le=100)
    novelty_score: int = Field(..., ge=0, le=100)
    predictions: List[Dict[str, Any]]
    attack_surface_map: List[str]
    trust_boundary_violations: List[str]
    data_flow_risks: List[str]
    emerging_threat_applicability: List[str]
    vs_known_cves: str
    oracle_recommendation: str
    analyzed_at: datetime = Field(default_factory=datetime.utcnow)


# ── Supply Chain Poison Detector ──────────────────────────────────────────────

class SupplyChainRequest(BaseModel):
    requirements_content: str = Field(..., description="Content of requirements.txt, package.json, Cargo.toml, etc.")
    package_manager: Literal["pip", "npm", "yarn", "cargo", "go", "composer", "gem"] = "pip"
    project_type: Optional[str] = None


class SupplyChainResponse(BaseModel):
    poison_score: int = Field(..., ge=0, le=100)
    risk_summary: str
    poisoned_packages: List[Dict[str, Any]]
    dependency_confusion_risks: List[Dict[str, Any]]
    typosquat_candidates: List[Dict[str, Any]]
    abandoned_packages: List[Dict[str, Any]]
    critical_dependency_tree_risks: List[str]
    sbom_recommendations: List[str]
    lock_file_recommendation: str
    private_registry_recommendation: str
    total_packages_analyzed: int
    clean_packages: int
    remediation_priority: List[str]
    scanned_at: datetime = Field(default_factory=datetime.utcnow)


# ── RedTeam Agent™ ────────────────────────────────────────────────────────────

class RedTeamRequest(BaseModel):
    target: str = Field(..., description="Code, API spec, architecture diagram, or system description to assess")
    target_type: Literal["code", "api_spec", "architecture", "config", "mixed"] = "code"
    scope: Optional[str] = None
    authorization_confirmation: str = Field(..., description="Must be: 'I confirm this is authorized'")


class RedTeamResponse(BaseModel):
    authorized: bool
    error: Optional[str] = None
    overall_risk: str
    cvss_base_score: float
    attack_chains: List[Dict[str, Any]]
    entry_points: List[Dict[str, Any]]
    privilege_escalation_paths: List[str]
    data_exfiltration_vectors: List[str]
    defense_evasion_opportunities: List[str]
    quick_wins: List[str]
    executive_summary: str
    technical_findings: List[Dict[str, Any]]
    remediation_roadmap: List[Dict[str, Any]]
    security_maturity_score: int
    pentest_conclusion: str
    assessed_at: datetime = Field(default_factory=datetime.utcnow)


# ── Social Engineering Defense™ ───────────────────────────────────────────────

class SocialEngineeringRequest(BaseModel):
    content: str = Field(..., description="Code, config, API response, error messages, or email templates to analyze")
    content_type: Literal["code", "config", "api_response", "error_message", "email", "mixed"] = "mixed"
    org_context: Optional[str] = None


class SocialEngineeringResponse(BaseModel):
    se_risk_score: int = Field(..., ge=0, le=100)
    information_richness: str
    exposed_data_points: List[Dict[str, Any]]
    phishing_simulation: Dict[str, Any]
    pretexting_scenarios: List[Dict[str, Any]]
    osint_correlation_risks: List[str]
    hardening_recommendations: List[Dict[str, Any]]
    information_disclosure_score: int
    awareness_training_focus: List[str]
    analyzed_at: datetime = Field(default_factory=datetime.utcnow)


# ── Scam Shield™ ─────────────────────────────────────────────────────────────

class ScamShieldRequest(BaseModel):
    content: str = Field(..., description="Suspicious message, email, call script, or URL to analyze")
    message_type: Literal["whatsapp", "sms", "email", "call_script", "social_media", "url", "mixed"] = "mixed"
    sender_info: Optional[str] = None
    country: Optional[str] = "Malaysia"


class ScamShieldResponse(BaseModel):
    verdict: Literal["SCAM", "LIKELY_SCAM", "SUSPICIOUS", "LEGITIMATE", "UNKNOWN"]
    confidence: int
    scam_type: str
    danger_level: Literal["critical", "high", "medium", "low"]
    scam_category: str
    target_demographic: str
    manipulation_tactics: List[Dict[str, Any]]
    red_flags: List[str]
    what_scammer_wants: str
    financial_risk: str
    immediate_actions: List[str]
    what_NOT_to_do: List[str]
    how_to_report: List[str]
    similar_known_scam: str
    script_analysis: str
    legitimate_version: str
    safety_score: int
    analyzed_at: datetime = Field(default_factory=datetime.utcnow)


# ── Privacy DNA™ ──────────────────────────────────────────────────────────────

class PrivacyDNARequest(BaseModel):
    content: str = Field(..., description="Personal information, social media profile, bio, or digital footprint to analyze")
    source_type: Literal["social_profile", "email_signature", "resume_cv", "website_bio", "mixed", "general"] = "general"
    context: Optional[str] = None


class PrivacyDNAResponse(BaseModel):
    privacy_score: int
    exposure_grade: str
    identity_theft_risk: str
    stalking_risk: str
    targeted_phishing_risk: str
    exposed_domains: Dict[str, Any]
    exposed_data_points: List[Dict[str, Any]]
    attack_scenarios: List[Dict[str, Any]]
    data_broker_exposure: Dict[str, Any]
    digital_shadow: str
    cleanup_roadmap: List[Dict[str, Any]]
    immediate_risks: List[str]
    privacy_dna_code: str
    executive_summary: str
    analyzed_at: datetime = Field(default_factory=datetime.utcnow)


# ── Deepfake Detector™ ────────────────────────────────────────────────────────

class DeepfakeDetectorRequest(BaseModel):
    content: str = Field(..., description="Text, conversation, profile, review, or message to analyze for AI generation")
    content_type: Literal["chat_message", "email", "profile_bio", "review", "social_post", "news_article", "video_call", "audio_call", "image", "mixed"] = "mixed"
    platform: Optional[str] = None
    context: Optional[str] = None


class DeepfakeDetectorResponse(BaseModel):
    authenticity_score: int
    ai_probability: int
    verdict: str
    confidence: int
    content_type_detected: str
    ai_model_fingerprint: str
    linguistic_indicators: List[Dict[str, Any]]
    persona_red_flags: List[str]
    human_authenticity_markers: List[str]
    burstiness_score: int
    perplexity_score: int
    romance_scam_risk: str
    bot_type_if_detected: str
    use_case_risk: str
    verification_tests: List[str]
    what_to_do: List[str]
    analysis_summary: str
    analyzed_at: datetime = Field(default_factory=datetime.utcnow)


# ── Metadata X-Ray™ ───────────────────────────────────────────────────────────

class MetadataXRayRequest(BaseModel):
    content: str = Field(..., description="File description, document text, image info, or code to scan for hidden metadata")
    file_type: Literal["image", "pdf", "word_doc", "excel", "code", "email", "mixed"] = "mixed"
    share_platform: Optional[str] = None
    description: Optional[str] = None


class MetadataXRayResponse(BaseModel):
    privacy_risk: str
    safe_to_share_score: int
    metadata_found: List[Dict[str, Any]]
    inferred_information: List[Dict[str, Any]]
    platform_safety: Dict[str, Any]
    stripping_guide: List[Dict[str, Any]]
    forensic_reconstruction: str
    immediate_action: str
    clean_version_checklist: List[str]
    analyzed_at: datetime = Field(default_factory=datetime.utcnow)


# ── Account Takeover Sentinel™ ────────────────────────────────────────────────

class AccountSentinelRequest(BaseModel):
    content: str = Field(..., description="Description of your account setup, security settings, and recent activity")
    account_type: str = Field(..., description="e.g. Gmail, Maybank online banking, Instagram, company laptop")
    security_setup: str = Field(..., description="What security you currently have: 2FA type, password manager, etc.")
    suspicious_activity: Optional[str] = None
    context: Optional[str] = None


class AccountSentinelResponse(BaseModel):
    overall_risk_score: int
    security_grade: str
    takeover_likelihood: str
    dimension_scores: Dict[str, Any]
    critical_weaknesses: List[Dict[str, Any]]
    attack_chain: Dict[str, Any]
    hardening_roadmap: List[Dict[str, Any]]
    quick_wins: List[str]
    password_manager_recommendation: str
    mfa_upgrade_path: str
    breach_check_result: str
    executive_summary: str
    analyzed_at: datetime = Field(default_factory=datetime.utcnow)


# ── Threat Intel Digest™ ─────────────────────────────────────────────────────

class ThreatDigestRequest(BaseModel):
    industry: str = Field(..., description="e.g. fintech, healthcare, e-commerce, government, freelancer")
    location: Optional[str] = "Malaysia"
    tech_stack: Optional[str] = None
    role: Optional[str] = None
    company_size: Optional[str] = None
    specific_concerns: Optional[str] = None


class ThreatDigestResponse(BaseModel):
    threat_level: str
    threat_level_explanation: str
    briefing_date: str
    profile_summary: str
    executive_bullets: List[str]
    active_threats: List[Dict[str, Any]]
    cve_watchlist: List[Dict[str, Any]]
    attack_trends: List[Dict[str, Any]]
    role_specific_scams: List[Dict[str, Any]]
    immediate_action_items: List[Dict[str, Any]]
    watchlist_next_30_days: List[str]
    regional_alerts: List[str]
    positive_intelligence: List[str]
    generated_at: datetime = Field(default_factory=datetime.utcnow)


# ── Phone Intelligence™ ─────────────────────────────────────────────────────

class PhoneIntelligenceRequest(BaseModel):
    phone_number: str
    purpose: Optional[str] = None
    context: Optional[str] = None
    message_received: Optional[str] = None

class PhoneIntelligenceResponse(BaseModel):
    phone_number: str
    is_valid_format: bool
    country: str
    country_code: str
    region: str
    carrier: str
    line_type: str
    line_type_risk: str
    overall_risk_score: int
    risk_level: str
    verdict: str
    scam_type_likelihood: List[Dict[str, Any]]
    risk_indicators: List[str]
    safe_indicators: List[str]
    what_they_might_want: str
    caller_profile: str
    immediate_actions: List[str]
    if_you_answered: str
    how_to_report: str
    carrier_details: Dict[str, Any]
    malaysia_context: str
    confidence: int
    generated_at: datetime = Field(default_factory=datetime.utcnow)


# ── Romance Scam Profiler™ ───────────────────────────────────────────────────

class RomanceScamRequest(BaseModel):
    platform: Optional[str] = None
    profile_text: Optional[str] = None
    messages: Optional[str] = None
    duration: Optional[str] = None
    money_requested: Optional[str] = None
    context: Optional[str] = None

class RomanceScamResponse(BaseModel):
    authenticity_score: int
    romance_scam_probability: int
    verdict: str
    scam_stage: str
    scam_type: str
    scam_syndicate_profile: str
    manipulation_patterns_detected: List[Dict[str, Any]]
    profile_red_flags: List[str]
    message_red_flags: List[str]
    authenticity_signals: List[str]
    psychological_assessment: str
    current_danger_level: str
    money_request_likelihood: str
    what_happens_next: str
    verification_tests: List[Dict[str, Any]]
    immediate_actions: List[str]
    how_to_safely_investigate: List[str]
    if_money_already_sent: str
    emotional_support_note: str
    report_to: List[str]
    generated_at: datetime = Field(default_factory=datetime.utcnow)


# ── Investment Fraud Scanner™ ────────────────────────────────────────────────

class InvestmentFraudRequest(BaseModel):
    pitch_text: str
    investment_type: Optional[str] = None
    promised_returns: Optional[str] = None
    platform: Optional[str] = None
    amount_invested: Optional[str] = None
    context: Optional[str] = None

class InvestmentFraudResponse(BaseModel):
    fraud_probability: int
    verdict: str
    fraud_type: str
    fraud_severity: str
    is_sc_licensed: str
    is_bnm_licensed: str
    promised_returns: str
    returns_reality_check: str
    red_flags: List[Dict[str, Any]]
    legitimacy_signals: List[str]
    how_the_scam_works: str
    who_profits: str
    victim_profile: str
    money_flow: str
    when_it_collapses: str
    estimated_financial_risk: str
    sc_check_url: str
    bnm_check_url: str
    legal_alternatives: List[str]
    immediate_actions: List[str]
    how_to_report: str
    malaysian_law_violated: List[str]
    generated_at: datetime = Field(default_factory=datetime.utcnow)


# ── Fake Job Detector™ ───────────────────────────────────────────────────────

class FakeJobRequest(BaseModel):
    job_description: str
    job_title: Optional[str] = None
    company: Optional[str] = None
    location: Optional[str] = None
    salary: Optional[str] = None
    platform: Optional[str] = None
    contact_method: Optional[str] = None
    context: Optional[str] = None

class FakeJobResponse(BaseModel):
    legitimacy_score: int
    fraud_probability: int
    verdict: str
    scam_type: str
    trafficking_risk: str
    trafficking_risk_explanation: str
    red_flags: List[Dict[str, Any]]
    legitimacy_signals: List[str]
    employer_verification: Dict[str, Any]
    salary_analysis: str
    application_process_red_flags: List[str]
    interview_red_flags: List[str]
    what_they_really_want: str
    immediate_actions: List[str]
    safe_verification_steps: List[str]
    report_to: List[str]
    emergency_contacts: Dict[str, Any]
    real_job_resources: List[str]
    generated_at: datetime = Field(default_factory=datetime.utcnow)


# ── Dark Web Monitor™ ────────────────────────────────────────────────────────

class DarkWebMonitorRequest(BaseModel):
    identifier: str
    identifier_type: str  # email | phone | username
    additional_context: Optional[str] = None
    services_used: Optional[str] = None

class DarkWebMonitorResponse(BaseModel):
    identifier: str
    identifier_type: str
    overall_exposure_score: int
    exposure_grade: str
    breach_likelihood: str
    estimated_breaches: int
    data_types_likely_exposed: List[Dict[str, Any]]
    known_major_breaches_relevant: List[Dict[str, Any]]
    dark_web_risk: Dict[str, Any]
    attack_chains_enabled: List[Dict[str, Any]]
    crimes_you_are_at_risk_for: List[str]
    malaysia_specific_risks: List[str]
    remediation_plan: Dict[str, Any]
    accounts_to_prioritize: List[str]
    check_these_services: List[str]
    positive_steps_taken: str
    summary: str
    generated_at: datetime = Field(default_factory=datetime.utcnow)


# ── Link Safety Scanner™ ─────────────────────────────────────────────────────

class LinkSafetyRequest(BaseModel):
    url: str
    context: Optional[str] = None
    received_from: Optional[str] = None
    message_context: Optional[str] = None

class LinkSafetyResponse(BaseModel):
    url_analyzed: str
    url_type: str
    safety_score: int
    risk_level: str
    verdict: str
    safe_to_click: bool
    domain_analysis: Dict[str, Any]
    url_red_flags: List[Dict[str, Any]]
    brand_being_spoofed: str
    attack_type: str
    what_happens_if_clicked: str
    data_at_risk: List[str]
    psychological_tactics: List[str]
    legitimate_url: str
    safe_alternative: str
    immediate_actions: List[str]
    if_already_clicked: List[str]
    qr_specific_notes: str
    generated_at: datetime = Field(default_factory=datetime.utcnow)


# ── Parcel Scam Detector™ ────────────────────────────────────────────────────

class ParcelScamRequest(BaseModel):
    message: str
    courier_mentioned: Optional[str] = None
    sender: Optional[str] = None
    link: Optional[str] = None
    context: Optional[str] = None

class ParcelScamResponse(BaseModel):
    verdict: str
    scam_probability: int
    courier_claimed: str
    is_real_courier_format: bool
    scam_type: str
    official_sender_check: Dict[str, Any]
    link_analysis: Dict[str, Any]
    red_flags: List[str]
    legitimate_signals: List[str]
    what_scammer_wants: str
    financial_risk: str
    data_at_risk: List[str]
    how_to_verify_legitimately: List[str]
    real_official_contacts: Dict[str, Any]
    immediate_actions: List[str]
    if_already_paid_or_clicked: List[str]
    report_to: str
    tracking_number_format: str
    generated_at: datetime = Field(default_factory=datetime.utcnow)


# ── Analytics ───────────────────────────────────────────────────────────────

class UsageStats(BaseModel):
    total_tasks: int = 0
    tasks_today: int = 0
    tokens_used: int = 0
    tokens_today: int = 0
    top_features: Dict[str, int] = {}
    success_rate: float = 0.0
    avg_task_duration_seconds: float = 0.0


# ── Dev Suite — 8 New Features ──────────────────────────────────────────────

# PR Autopilot™
class PRAutopilotRequest(BaseModel):
    diff: str = Field(..., description="git diff output (git diff main...HEAD or git diff --staged)")
    branch_name: Optional[str] = None
    base_branch: Optional[str] = "main"
    ticket_id: Optional[str] = None
    context: Optional[str] = None

class PRAutopilotResponse(BaseModel):
    title: str
    type: str
    summary: str
    motivation: str
    changes: List[Dict[str, Any]] = []
    breaking_changes: List[str] = []
    testing_notes: str
    review_checklist: List[str] = []
    related_areas: List[str] = []
    risk_level: str
    risk_reasons: List[str] = []
    suggested_reviewers_skills: List[str] = []
    deploy_notes: str
    commit_message: str


# Regex Whisperer™
class RegexWhispererRequest(BaseModel):
    input: str = Field(..., description="Natural language description OR existing regex to explain")
    mode: Literal["natural_to_regex", "regex_to_natural"] = "natural_to_regex"
    flavour: Literal["python", "javascript", "go", "rust", "java", "pcre", "posix"] = "python"
    examples: Optional[List[str]] = None
    non_examples: Optional[List[str]] = None
    context: Optional[str] = None

class RegexWhispererResponse(BaseModel):
    mode: str
    regex: str
    flags: str
    plain_english: str
    token_breakdown: List[Dict[str, str]] = []
    test_cases: List[Dict[str, Any]] = []
    non_matching_examples: List[str] = []
    flavour_notes: Dict[str, str] = {}
    common_pitfalls: List[str] = []
    optimised_version: str
    readability_version: str


# QueryForge™
class QueryOptimizerRequest(BaseModel):
    query: str = Field(..., description="SQL query to optimize")
    dialect: Literal["postgresql", "mysql", "sqlite", "sqlserver", "oracle", "generic"] = "postgresql"
    schema_context: Optional[str] = None
    slow_query_log: Optional[str] = None
    row_counts: Optional[Dict[str, int]] = None

class QueryOptimizerResponse(BaseModel):
    performance_score: int = Field(..., ge=0, le=100)
    estimated_improvement: str
    dialect: str
    issues: List[Dict[str, Any]] = []
    optimised_query: str
    optimisation_notes: str
    index_recommendations: List[Dict[str, Any]] = []
    explain_plan_hints: str
    schema_suggestions: List[str] = []
    parameterised_version: str
    execution_tips: List[str] = []


# APIContract™
class APIContractRequest(BaseModel):
    api_title: str = Field(..., description="API name e.g. 'User Management API'")
    version: str = "1.0.0"
    base_url: Optional[str] = None
    code: Optional[str] = None
    language: Optional[str] = None
    description: Optional[str] = None
    auth_type: Optional[Literal["bearer_jwt", "api_key", "oauth2", "basic", "none"]] = "bearer_jwt"
    existing_spec: Optional[str] = None

class APIContractResponse(BaseModel):
    spec: Dict[str, Any]
    spec_yaml_hint: str
    endpoint_count: int
    schema_count: int
    security_schemes: List[str] = []
    validation_issues: List[str] = []
    postman_import_note: str
    swagger_ui_note: str


# ChangelogAI™
class ChangelogAIRequest(BaseModel):
    commits: str = Field(..., description="Git log output: git log --oneline or full git log")
    current_version: str = "1.0.0"
    target_version: Optional[str] = None
    repo_name: Optional[str] = None
    previous_changelog: Optional[str] = None
    include_prs: bool = False

class ChangelogAIResponse(BaseModel):
    recommended_version: str
    version_bump_reason: str
    release_date: str
    changelog_markdown: str
    sections: Dict[str, List[str]] = {}
    breaking_changes: List[str] = []
    highlights: List[str] = []
    release_announcement: str
    stakeholder_summary: str
    migration_guide: str
    commit_count: int
    contributors: List[str] = []


# DockerForge™
class DockerForgeRequest(BaseModel):
    app_name: str = Field(..., description="Application name")
    tech_stack: str = Field(..., description="e.g. 'FastAPI + PostgreSQL + Redis + Celery'")
    language: str = "python"
    runtime_version: Optional[str] = None
    services: List[str] = Field(default=[], description="e.g. ['postgres', 'redis', 'nginx', 'celery']")
    environment: Literal["development", "production", "both"] = "both"
    port: Optional[int] = None
    requirements_content: Optional[str] = None
    existing_dockerfile: Optional[str] = None

class DockerForgeResponse(BaseModel):
    dockerfile: str
    dockerfile_multistage: str
    dockercompose: str
    dockercompose_prod: str
    dockerignore: str
    env_template: str
    build_commands: List[str] = []
    run_commands: List[str] = []
    image_size_estimate: str
    services: List[Dict[str, Any]] = []
    security_notes: List[str] = []
    optimisation_tips: List[str] = []
    ci_integration: str


# ErrorStudio™
class ErrorStudioRequest(BaseModel):
    error_message: str = Field(..., description="The raw/technical error message to improve")
    context: Optional[str] = None
    audience: Literal["end_user", "developer", "both"] = "both"
    app_type: Literal["web_app", "mobile_app", "api", "cli", "desktop"] = "api"
    stack_trace: Optional[str] = None
    error_category: Optional[str] = None

class ErrorStudioResponse(BaseModel):
    error_code: str
    http_status: int
    user_message: str
    user_title: str
    user_action: str
    developer_message: str
    rfc7807_body: Dict[str, Any] = {}
    graphql_error: Dict[str, Any] = {}
    i18n_keys: Dict[str, str] = {}
    logging_template: str
    support_snippet: str
    similar_errors: List[str] = []
    prevention: str
    severity: str
    retryable: bool
    retry_after_seconds: Optional[int] = None


# LoadForge™
class LoadForgeEndpoint(BaseModel):
    method: str = "GET"
    path: str
    description: Optional[str] = None
    body: Optional[Dict[str, Any]] = None
    headers: Optional[Dict[str, str]] = None

class LoadForgeRequest(BaseModel):
    base_url: str = Field(..., description="Target API base URL e.g. https://api.example.com")
    framework: Literal["k6", "locust", "artillery"] = "k6"
    endpoints: List[Dict[str, Any]] = Field(default=[], description="List of endpoints to load test")
    load_profile: Literal["baseline", "load", "stress", "spike", "soak", "all"] = "load"
    vus: int = Field(default=50, description="Virtual users / concurrent users")
    duration: str = Field(default="5m", description="Test duration e.g. 5m, 30m, 1h")
    auth_flow: Optional[str] = None
    test_data: Optional[str] = None
    sla_requirements: Optional[str] = None

class LoadForgeResponse(BaseModel):
    framework: str
    script: str
    config: str
    test_data_csv: str
    scenarios: List[Dict[str, Any]] = []
    thresholds: List[Dict[str, Any]] = []
    run_commands: List[str] = []
    ci_snippet: str
    analysis_tips: List[str] = []
    baseline_expectations: Dict[str, Any] = {}
    endpoints_covered: List[str] = []
    estimated_test_duration_minutes: int


# ── CVEIntel™ ──────────────────────────────────────────────────────────────────
class CVEIntelRequest(BaseModel):
    query: str = Field(..., description="CVE ID (e.g. CVE-2024-3094), package name, or vulnerability description")
    tech_stack: Optional[str] = None
    version: Optional[str] = None
    context: Optional[str] = None

class CVEIntelResponse(BaseModel):
    cve_id: str
    title: str
    description: str
    cvss_score: float
    cvss_severity: str
    cvss_vector: str
    cvss_breakdown: Dict[str, Any] = {}
    epss_score: float
    epss_percentile: int
    exploitation_status: str
    ransomware_associated: bool
    affected_products: List[Dict[str, Any]] = []
    patch_available: bool
    patch_details: str
    cwe_id: str
    cwe_name: str
    attack_scenarios: List[str] = []
    mitre_attack_techniques: List[Dict[str, Any]] = []
    indicators_of_compromise: List[str] = []
    remediation_steps: List[str] = []
    remediation_priority: str
    remediation_timeline_days: int
    workarounds: List[str] = []
    detection_methods: List[str] = []
    references: List[str] = []
    published_date: str
    last_modified: str
    analyst_notes: str


# ── ThreatModeler™ ─────────────────────────────────────────────────────────────
class ThreatModelerRequest(BaseModel):
    app_description: str = Field(..., description="Describe your application architecture and functionality")
    tech_stack: str = Field(..., description="e.g. React + FastAPI + PostgreSQL + Redis on AWS ECS")
    data_sensitivity: Literal["public", "internal", "confidential", "restricted"] = "confidential"
    deployment_type: Literal["cloud", "on_premise", "hybrid", "saas", "mobile", "iot"] = "cloud"
    authentication: Optional[str] = None
    external_integrations: Optional[str] = None
    compliance_requirements: Optional[str] = None

class ThreatModelerResponse(BaseModel):
    system_summary: str
    trust_boundaries: List[str] = []
    data_flows: List[Dict[str, Any]] = []
    assets: List[Dict[str, Any]] = []
    threats: List[Dict[str, Any]] = []
    top_risks: List[str] = []
    security_requirements: List[str] = []
    secure_design_principles: List[str] = []
    compliance_considerations: List[str] = []
    recommended_security_controls: Dict[str, Any] = {}
    attack_tree_summary: str
    overall_risk_rating: str
    threat_count: Dict[str, Any] = {}


# ── SecretsScanner™ ────────────────────────────────────────────────────────────
class SecretsScannerRequest(BaseModel):
    content: str = Field(..., description="Code, config file, .env, or any text to scan for secrets")
    content_type: Literal["source_code", "config", "env_file", "dockerfile", "ci_yaml", "generic"] = "source_code"
    filename: Optional[str] = None
    repo_context: Optional[str] = None

class SecretsScannerResponse(BaseModel):
    total_secrets_found: int
    critical_count: int
    high_count: int
    medium_count: int
    low_count: int
    overall_risk: str
    findings: List[Dict[str, Any]] = []
    git_history_warning: bool
    env_file_present: bool
    gitignore_recommendations: List[str] = []
    vault_recommendations: List[str] = []
    immediate_actions: List[str] = []
    prevention_checklist: List[str] = []
    tools_recommended: List[str] = []
    ci_precommit_snippet: str


# ── JWTInspector™ ──────────────────────────────────────────────────────────────
class JWTInspectorRequest(BaseModel):
    token: str = Field(..., description="Full JWT token string (header.payload.signature)")
    expected_algorithm: Optional[str] = None
    context: Optional[str] = None

class JWTInspectorResponse(BaseModel):
    header: Dict[str, Any] = {}
    payload: Dict[str, Any] = {}
    algorithm: str
    token_type: str
    is_expired: Optional[bool] = None
    expiry_timestamp: Optional[str] = None
    issued_at: Optional[str] = None
    not_before: Optional[str] = None
    issuer: Optional[str] = None
    audience: Optional[str] = None
    subject: Optional[str] = None
    token_lifetime_seconds: Optional[int] = None
    vulnerabilities: List[Dict[str, Any]] = []
    sensitive_claims_found: List[str] = []
    overall_risk: str
    algorithm_safety: str
    algorithm_notes: str
    key_confusion_risk: bool
    recommendations: List[str] = []
    secure_implementation_example: str
    test_payloads: List[str] = []


# ── HeadersAuditor™ ────────────────────────────────────────────────────────────
class HeadersAuditorRequest(BaseModel):
    headers: str = Field(..., description="Raw HTTP response headers (paste from curl -I or browser DevTools)")
    url: Optional[str] = None
    server_type: Optional[Literal["nginx", "apache", "express", "django", "fastapi", "iis", "other"]] = None
    context: Optional[str] = None

class HeadersAuditorResponse(BaseModel):
    overall_grade: str
    overall_score: int
    overall_risk: str
    headers_analyzed: List[Dict[str, Any]] = []
    missing_critical_headers: List[str] = []
    csp_analysis: Dict[str, Any] = {}
    hsts_analysis: Dict[str, Any] = {}
    cookie_analysis: List[str] = []
    server_config_snippets: Dict[str, Any] = {}
    quick_wins: List[str] = []
    remediation_priority: List[str] = []
    compliance_notes: List[str] = []


# ── LogForensics™ ──────────────────────────────────────────────────────────────
class LogForensicsRequest(BaseModel):
    logs: str = Field(..., description="Raw log content to analyze (nginx, apache, auth, syslog, CloudTrail, etc.)")
    log_type: Optional[Literal["nginx", "apache", "auth", "syslog", "cloudtrail", "application", "firewall", "windows_event", "auto"]] = "auto"
    time_range: Optional[str] = None
    context: Optional[str] = None

class LogForensicsResponse(BaseModel):
    log_type_detected: str
    log_lines_analyzed: int
    time_range: Dict[str, Any] = {}
    incident_severity: str
    incident_type: str
    attack_detected: bool
    attack_summary: str
    timeline: List[Dict[str, Any]] = []
    iocs: Dict[str, Any] = {}
    attack_patterns: List[Dict[str, Any]] = []
    top_source_ips: List[Dict[str, Any]] = []
    anomalies: List[str] = []
    successful_attacks: List[str] = []
    data_exfiltration_indicators: List[str] = []
    immediate_containment: List[str] = []
    investigation_steps: List[str] = []
    recommended_blocks: List[str] = []
    detection_rules: List[Dict[str, Any]] = []
    executive_summary: str
