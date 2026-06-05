"""Cortex AI — The Autonomous Development Intelligence Platform."""
from contextlib import asynccontextmanager
import uuid
import asyncio
from typing import Optional

from fastapi import FastAPI, Depends, Request, BackgroundTasks, WebSocket, WebSocketDisconnect, Header, HTTPException
from fastapi.responses import JSONResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from slowapi.errors import RateLimitExceeded
from slowapi import _rate_limit_exceeded_handler

from config import settings
from auth import APIKeyStore, require_api_key, require_admin
from rate_limiter import limiter, set_key_store
from analytics import UsageTracker
from agents.core import CoreAgent, StreamingAgent
from agents.team import TeamAgent
from agents.memory import TaskStore
from agents.discipline import SisyphusOrchestrator, DisciplineAgent
from agents.ultrawork import UltraWorkEngine
from agents.intent_gate import IntentGate
from agents.background import BackgroundAgentManager
from agents.ralph_loop import RalphLoop
from agents.todo_enforcer import TodoEnforcer

from features.code_review import review_code
from features.security import scan_security
from features.test_gen import generate_tests
from features.compliance import check_compliance
from features.tech_debt import analyze_tech_debt
from features.modernizer import modernize_code
from features.architecture import generate_architecture
from features.incident import analyze_incident
from features.dependencies import audit_dependencies
from features.bug_predictor import predict_bugs
from features.migrations import generate_migration
from features.iac import generate_iac
from features.sprint import plan_sprint
from features.onboarding import generate_onboarding
from features.docs_gen import generate_docs
from features.diff_viewer import get_git_diff
from features.cost_tracker import CostTracker
from features.scheduler import SchedulerService
from features.hooks import HookService
from features.slash_commands import SlashCommandService
from features.roi import calculate_roi
from features.knowledge_base import KnowledgeBase
from features.marketplace import Marketplace
from features.multi_repo import run_across_repos
from features.comment_checker import check_comments
from features.tmux_integration import TmuxSession
from features.mcp_manager import ExaSearch, Context7, GrepApp
from features.prometheus_planner import PrometheusPlanner
from features.init_deep import init_deep
from features.threat_dna import analyze_threat_dna
from features.apt_attribution import attribute_apt
from features.zero_day_oracle import run_zero_day_oracle
from features.supply_chain import scan_supply_chain
from features.redteam_agent import run_redteam
from features.social_engineering import analyze_social_engineering
from features.scam_shield import analyze_scam
from features.privacy_dna import analyze_privacy_dna
from features.deepfake_detector import detect_deepfake
from features.metadata_xray import analyze_metadata
from features.account_sentinel import analyze_account_security
from features.threat_digest import generate_threat_digest
from features.phone_intelligence import analyze_phone
from features.investment_fraud_scanner import scan_investment_fraud
from features.fake_job_detector import detect_fake_job
from features.dark_web_monitor import monitor_dark_web
from features.link_safety_scanner import scan_link_safety
from features.parcel_scam_detector import detect_parcel_scam
from features.pr_autopilot import generate_pr_description
from features.regex_whisperer import whisper_regex
from features.query_optimizer import optimize_query
from features.api_contract import generate_api_contract
from features.changelog_ai import generate_changelog
from features.docker_forge import forge_docker
from features.error_studio import improve_error
from features.load_forge import forge_load_test
from features.cve_intel import analyze_cve
from features.threat_modeler import model_threats
from features.secrets_scanner import scan_secrets
from features.jwt_inspector import inspect_jwt
from features.headers_auditor import audit_headers
from features.log_forensics import analyze_logs
from billing.stripe_billing import create_checkout_session, verify_webhook, get_plan_from_event
from billing.toyyibpay_billing import create_bill, verify_callback as toyyibpay_verify
from services.proxy import proxy

from pydantic import BaseModel
from models import (
    AgentTaskRequest, AgentTaskResponse, TeamTaskRequest,
    CodeInput, TestGenRequest, ComplianceRequest, TechDebtRequest,
    ModernizeRequest, ArchitectureRequest, IncidentRequest,
    DependencyAuditRequest, BugPredictRequest, MigrationRequest,
    IaCRequest, SprintPlanRequest, OnboardingRequest, DocsGenRequest,
    ROIRequest, KnowledgeEntry, MarketplaceItem, SlashCommand, Hook,
    ScheduledJob, CheckoutRequest, KeyProvisionRequest, KeyProvisionResponse,
    DisciplineRequest, UltraWorkRequest, IntentGateRequest, RalphLoopRequest,
    BackgroundAgentsRequest, CommentCheckRequest,
    TmuxCreateRequest, TmuxSendRequest, TmuxCaptureRequest,
    ExaSearchRequest, Context7Request, GrepAppRequest,
    PrometheusInterviewRequest, PrometheusBuildPlanRequest, PrometheusQuickPlanRequest,
    InitDeepRequest,
    ThreatDNARequest, APTAttributionRequest, ZeroDayOracleRequest,
    SupplyChainRequest, RedTeamRequest, SocialEngineeringRequest,
    ScamShieldRequest, PrivacyDNARequest, DeepfakeDetectorRequest,
    MetadataXRayRequest, AccountSentinelRequest, ThreatDigestRequest,
    PhoneIntelligenceRequest, InvestmentFraudRequest,
    FakeJobRequest, DarkWebMonitorRequest, LinkSafetyRequest, ParcelScamRequest,
    PRAutopilotRequest, RegexWhispererRequest, QueryOptimizerRequest, APIContractRequest,
    ChangelogAIRequest, DockerForgeRequest, ErrorStudioRequest, LoadForgeRequest,
    CVEIntelRequest, ThreatModelerRequest, SecretsScannerRequest,
    JWTInspectorRequest, HeadersAuditorRequest, LogForensicsRequest,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize all services
    app.state.key_store = APIKeyStore(set(settings.initial_api_keys.split(",")))
    set_key_store(app.state.key_store)
    app.state.tracker = UsageTracker()
    app.state.task_store = TaskStore()
    app.state.cost_tracker = CostTracker()
    app.state.scheduler = SchedulerService()
    app.state.hooks = HookService()
    app.state.slash_commands = SlashCommandService()
    app.state.knowledge_base = KnowledgeBase()
    app.state.marketplace = Marketplace()
    app.state.bg_agents = BackgroundAgentManager(task_store=app.state.task_store)
    app.state.ws_clients = set()
    yield


app = FastAPI(
    title="Cortex AI",
    description="The Autonomous Development Intelligence Platform",
    version="1.0.0",
    lifespan=lifespan,
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
app.mount("/static", StaticFiles(directory="static"), name="static")


# ── Root & Health ────────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
async def root():
    with open("static/index.html") as f:
        return f.read()


@app.get("/health")
async def health():
    return {"status": "ok", "version": settings.app_version, "service": settings.app_name}


# ── WebSocket (real-time agent updates) ─────────────────────────────────────

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    app.state.ws_clients.add(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        app.state.ws_clients.discard(websocket)


async def broadcast(data: dict):
    dead = set()
    for ws in app.state.ws_clients:
        try:
            await ws.send_json(data)
        except Exception:
            dead.add(ws)
    app.state.ws_clients -= dead


# ── Agent Endpoints ──────────────────────────────────────────────────────────

@app.post("/agent/task", tags=["Agent"])
async def submit_task(req: AgentTaskRequest, background_tasks: BackgroundTasks,
                      api_key: str = Depends(require_api_key)):
    task_id = str(uuid.uuid4())
    agent = CoreAgent(task_store=app.state.task_store)

    async def run():
        async def progress_cb(step):
            await broadcast({"type": "agent_step", "task_id": task_id, "step": step})
        await agent.run(
            task_id=task_id, task=req.task, repo_path=req.repo_path,
            context_files=req.context_files, max_iterations=req.max_iterations,
            auto_commit=req.auto_commit, run_tests=req.run_tests,
            progress_callback=progress_cb,
        )
        app.state.tracker.record("agent_task")

    background_tasks.add_task(run)
    return {"task_id": task_id, "status": "running", "message": "Task started. Connect to /ws for live updates."}


@app.get("/agent/task/{task_id}", tags=["Agent"])
async def get_task(task_id: str, api_key: str = Depends(require_api_key)):
    task = app.state.task_store.load(task_id)
    if not task:
        raise HTTPException(404, "Task not found")
    return task


@app.get("/agent/tasks", tags=["Agent"])
async def list_tasks(api_key: str = Depends(require_api_key)):
    return {"tasks": app.state.task_store.list_all()}


@app.post("/agent/team", tags=["Agent"])
async def submit_team_task(req: TeamTaskRequest, background_tasks: BackgroundTasks,
                           api_key: str = Depends(require_api_key)):
    team_task_id = str(uuid.uuid4())
    team = TeamAgent(task_store=app.state.task_store)

    async def run():
        result = await team.run(
            team_task_id=team_task_id, objective=req.objective,
            agents=[a.model_dump() for a in req.agents] if req.agents else None,
            repo_path=req.repo_path,
        )
        await broadcast({"type": "team_done", "team_task_id": team_task_id, "result": result})
        app.state.tracker.record("team_task")

    background_tasks.add_task(run)
    return {"team_task_id": team_task_id, "status": "running"}


@app.post("/agent/multi-repo", tags=["Agent"])
async def multi_repo_task(task: str, repo_paths: list[str], background_tasks: BackgroundTasks,
                          api_key: str = Depends(require_api_key)):
    agent = CoreAgent(task_store=app.state.task_store)

    async def run():
        result = await run_across_repos(task, repo_paths, agent)
        await broadcast({"type": "multi_repo_done", "result": result})
        app.state.tracker.record("multi_repo")

    background_tasks.add_task(run)
    return {"status": "running", "repos": len(repo_paths)}


# ── Code Analysis ────────────────────────────────────────────────────────────

@app.post("/review", tags=["Code Analysis"])
async def code_review(req: CodeInput, api_key: str = Depends(require_api_key)):
    app.state.tracker.record("code_review")
    return review_code(req)


@app.post("/security/scan", tags=["Code Analysis"])
async def security_scan(req: CodeInput, api_key: str = Depends(require_api_key)):
    app.state.tracker.record("security_scan")
    return scan_security(req)


@app.post("/tests/generate", tags=["Code Analysis"])
async def test_generate(req: TestGenRequest, api_key: str = Depends(require_api_key)):
    app.state.tracker.record("test_generate")
    return generate_tests(req)


@app.post("/compliance/check", tags=["Code Analysis"])
async def compliance_check(req: ComplianceRequest, api_key: str = Depends(require_api_key)):
    app.state.tracker.record("compliance_check")
    return check_compliance(req)


@app.post("/tech-debt/analyze", tags=["Code Analysis"])
async def tech_debt_analyze(req: TechDebtRequest, api_key: str = Depends(require_api_key)):
    app.state.tracker.record("tech_debt")
    return analyze_tech_debt(req)


@app.post("/legacy/modernize", tags=["Code Analysis"])
async def legacy_modernize(req: ModernizeRequest, api_key: str = Depends(require_api_key)):
    app.state.tracker.record("modernize")
    return modernize_code(req)


@app.post("/architecture/diagram", tags=["Code Analysis"])
async def architecture_diagram(req: ArchitectureRequest, api_key: str = Depends(require_api_key)):
    app.state.tracker.record("architecture")
    return generate_architecture(req)


@app.post("/bugs/predict", tags=["Code Analysis"])
async def bug_predict(req: BugPredictRequest, api_key: str = Depends(require_api_key)):
    app.state.tracker.record("bug_predict")
    return predict_bugs(req)


@app.post("/dependencies/audit", tags=["Code Analysis"])
async def dependency_audit(req: DependencyAuditRequest, api_key: str = Depends(require_api_key)):
    app.state.tracker.record("dependency_audit")
    return audit_dependencies(req)


@app.post("/migrations/generate", tags=["DevOps"])
async def migration_generate(req: MigrationRequest, api_key: str = Depends(require_api_key)):
    app.state.tracker.record("migration")
    return generate_migration(req)


# ── DevOps & Infrastructure ──────────────────────────────────────────────────

@app.post("/iac/generate", tags=["DevOps"])
async def iac_generate(req: IaCRequest, api_key: str = Depends(require_api_key)):
    app.state.tracker.record("iac")
    return generate_iac(req)


@app.post("/incident/analyze", tags=["DevOps"])
async def incident_analyze(req: IncidentRequest, api_key: str = Depends(require_api_key)):
    app.state.tracker.record("incident")
    return analyze_incident(req)


@app.get("/diff", tags=["DevOps"])
async def diff_view(repo_path: str, staged: bool = False, api_key: str = Depends(require_api_key)):
    app.state.tracker.record("diff_view")
    return get_git_diff(repo_path, staged)


# ── Productivity ─────────────────────────────────────────────────────────────

@app.post("/sprint/plan", tags=["Productivity"])
async def sprint_plan(req: SprintPlanRequest, api_key: str = Depends(require_api_key)):
    app.state.tracker.record("sprint_plan")
    return plan_sprint(req)


@app.post("/onboard", tags=["Productivity"])
async def onboard(req: OnboardingRequest, api_key: str = Depends(require_api_key)):
    app.state.tracker.record("onboarding")
    return generate_onboarding(req)


@app.post("/docs/generate", tags=["Productivity"])
async def docs_generate(req: DocsGenRequest, api_key: str = Depends(require_api_key)):
    app.state.tracker.record("docs_gen")
    return generate_docs(req)


@app.post("/roi/calculate", tags=["Productivity"])
async def roi_calculate(req: ROIRequest, api_key: str = Depends(require_api_key)):
    return calculate_roi(req)


# ── Cost Tracking ────────────────────────────────────────────────────────────

@app.get("/cost", tags=["Analytics"])
async def cost_summary(api_key: str = Depends(require_api_key)):
    return app.state.cost_tracker.summary()


@app.get("/cost/recent", tags=["Analytics"])
async def cost_recent(limit: int = 20, api_key: str = Depends(require_api_key)):
    return {"records": app.state.cost_tracker.recent(limit)}


@app.get("/analytics", tags=["Analytics"])
async def analytics(api_key: str = Depends(require_api_key)):
    return app.state.tracker.stats()


# ── Scheduler ────────────────────────────────────────────────────────────────

@app.post("/scheduler/jobs", tags=["Scheduler"])
async def add_job(job: ScheduledJob, api_key: str = Depends(require_api_key)):
    return app.state.scheduler.add(job)


@app.get("/scheduler/jobs", tags=["Scheduler"])
async def list_jobs(api_key: str = Depends(require_api_key)):
    return {"jobs": app.state.scheduler.list()}


@app.delete("/scheduler/jobs/{job_id}", tags=["Scheduler"])
async def remove_job(job_id: str, api_key: str = Depends(require_api_key)):
    removed = app.state.scheduler.remove(job_id)
    return {"removed": removed}


@app.patch("/scheduler/jobs/{job_id}/toggle", tags=["Scheduler"])
async def toggle_job(job_id: str, api_key: str = Depends(require_api_key)):
    job = app.state.scheduler.toggle(job_id)
    return job or {"error": "Job not found"}


# ── Hooks ────────────────────────────────────────────────────────────────────

@app.post("/hooks", tags=["Hooks"])
async def add_hook(hook: Hook, api_key: str = Depends(require_api_key)):
    return app.state.hooks.add(hook)


@app.get("/hooks", tags=["Hooks"])
async def list_hooks(api_key: str = Depends(require_api_key)):
    return {"hooks": app.state.hooks.list()}


@app.delete("/hooks/{hook_id}", tags=["Hooks"])
async def remove_hook(hook_id: str, api_key: str = Depends(require_api_key)):
    return {"removed": app.state.hooks.remove(hook_id)}


# ── Slash Commands ────────────────────────────────────────────────────────────

@app.get("/slash-commands", tags=["Slash Commands"])
async def list_slash_commands(api_key: str = Depends(require_api_key)):
    return {"commands": app.state.slash_commands.list()}


@app.post("/slash-commands", tags=["Slash Commands"])
async def add_slash_command(cmd: SlashCommand, api_key: str = Depends(require_api_key)):
    return app.state.slash_commands.add(cmd)


@app.post("/slash-commands/{name}/run", tags=["Slash Commands"])
async def run_slash_command(name: str, variables: dict = {}, api_key: str = Depends(require_api_key)):
    result = app.state.slash_commands.execute(name, variables)
    app.state.tracker.record(f"slash_{name}")
    return {"command": name, "result": result}


@app.delete("/slash-commands/{name}", tags=["Slash Commands"])
async def delete_slash_command(name: str, api_key: str = Depends(require_api_key)):
    return {"removed": app.state.slash_commands.remove(name)}


# ── Knowledge Base ────────────────────────────────────────────────────────────

@app.post("/knowledge-base", tags=["Knowledge Base"])
async def add_knowledge(entry: KnowledgeEntry, api_key: str = Depends(require_api_key)):
    return app.state.knowledge_base.add(entry)


@app.get("/knowledge-base", tags=["Knowledge Base"])
async def list_knowledge(category: Optional[str] = None, tag: Optional[str] = None,
                         api_key: str = Depends(require_api_key)):
    return {"entries": app.state.knowledge_base.list(category, tag)}


@app.get("/knowledge-base/search", tags=["Knowledge Base"])
async def search_knowledge(q: str, api_key: str = Depends(require_api_key)):
    return {"results": app.state.knowledge_base.search(q)}


@app.delete("/knowledge-base/{entry_id}", tags=["Knowledge Base"])
async def delete_knowledge(entry_id: str, api_key: str = Depends(require_api_key)):
    return {"removed": app.state.knowledge_base.remove(entry_id)}


# ── Marketplace ───────────────────────────────────────────────────────────────

@app.get("/marketplace", tags=["Marketplace"])
async def list_marketplace(item_type: Optional[str] = None, tag: Optional[str] = None,
                           free_only: bool = False, api_key: str = Depends(require_api_key)):
    return {"items": app.state.marketplace.list(item_type, tag, free_only)}


@app.post("/marketplace", tags=["Marketplace"])
async def publish_to_marketplace(item: MarketplaceItem, api_key: str = Depends(require_api_key)):
    item.public = True
    return app.state.marketplace.publish(item)


@app.post("/marketplace/{item_id}/install", tags=["Marketplace"])
async def install_marketplace_item(item_id: str, api_key: str = Depends(require_api_key)):
    item = app.state.marketplace.install(item_id)
    if not item:
        raise HTTPException(404, "Item not found")
    return {"installed": True, "item": item}


# ── Billing — Stripe ──────────────────────────────────────────────────────────

@app.post("/billing/checkout", tags=["Billing"])
async def billing_checkout(req: CheckoutRequest, api_key: str = Depends(require_api_key)):
    return create_checkout_session(req.plan, req.billing_period, req.success_url, req.cancel_url)


@app.post("/billing/stripe/webhook", tags=["Billing"])
async def stripe_webhook(request: Request):
    payload = await request.body()
    sig = request.headers.get("stripe-signature", "")
    event = verify_webhook(payload, sig)
    if not event:
        raise HTTPException(400, "Invalid webhook signature")
    plan = get_plan_from_event(event)
    return {"received": True, "plan": plan}


@app.get("/billing/success", tags=["Billing"], response_class=HTMLResponse)
async def billing_success(plan: str = "pro"):
    return f"""<html><body style="font-family:sans-serif;text-align:center;padding:60px;background:#0d1117;color:#58d68d">
    <h1>Payment Successful!</h1><p>Welcome to Cortex AI {plan.title()} plan.</p>
    <a href="/" style="color:#58a6ff">Back to Dashboard</a></body></html>"""


# ── Billing — ToyyibPay ────────────────────────────────────────────────────────

class ToyyibPayRequest(BaseModel):
    plan: str
    customer_name: str = "Cortex User"
    customer_email: str
    customer_phone: str = "0123456789"

@app.post("/billing/toyyibpay/create", tags=["Billing"])
async def toyyibpay_create(req: ToyyibPayRequest, _=Depends(require_api_key)):
    return create_bill(req.plan, req.customer_name, req.customer_email, req.customer_phone)


@app.post("/billing/toyyibpay/callback", tags=["Billing"])
async def toyyibpay_callback(billcode: str, order_id: str, status: str, reason: str = ""):
    return toyyibpay_verify(billcode, order_id, status, reason)


# ── Admin ─────────────────────────────────────────────────────────────────────

@app.post("/admin/keys/provision", tags=["Admin"], response_model=KeyProvisionResponse)
async def provision_key(req: KeyProvisionRequest):
    if req.admin_secret != settings.admin_secret:
        raise HTTPException(403, "Invalid admin secret")
    key = app.state.key_store.generate(tier=req.tier, label=req.label or "")
    return KeyProvisionResponse(api_key=key, tier=req.tier, label=req.label or "")


@app.get("/admin/keys", tags=["Admin"])
async def list_keys(is_admin: bool = Depends(require_admin)):
    return {"keys": app.state.key_store.all_keys()}


# ── Security & Commerce Suite Proxies ────────────────────────────────────────

@app.api_route("/suite/password/{path:path}", methods=["GET", "POST", "DELETE"], tags=["Suite"])
async def suite_password(path: str, request: Request, _=Depends(require_api_key)):
    return await proxy("password", path, request)


@app.api_route("/suite/phishing/{path:path}", methods=["GET", "POST", "DELETE"], tags=["Suite"])
async def suite_phishing(path: str, request: Request, _=Depends(require_api_key)):
    return await proxy("phishing", path, request)


@app.api_route("/suite/ssl/{path:path}", methods=["GET", "POST", "DELETE"], tags=["Suite"])
async def suite_ssl(path: str, request: Request, _=Depends(require_api_key)):
    return await proxy("ssl", path, request)


@app.api_route("/suite/email/{path:path}", methods=["GET", "POST", "DELETE"], tags=["Suite"])
async def suite_email(path: str, request: Request, _=Depends(require_api_key)):
    return await proxy("email", path, request)


@app.get("/suite/seller-ai", tags=["Suite"])
async def suite_seller_ai(_=Depends(require_api_key)):
    """Redirect to the Seller AI standalone app."""
    from fastapi.responses import RedirectResponse
    return RedirectResponse(url="/static/seller-ai.html")


@app.get("/suite/status", tags=["Suite"])
async def suite_status(_=Depends(require_api_key)):
    """Check which suite services are online."""
    import httpx
    services = {
        "password_analyzer": settings.password_analyzer_url,
        "phishing_detector": settings.phishing_detector_url,
        "ssl_analyzer":      settings.ssl_analyzer_url,
        "email_analyzer":    settings.email_analyzer_url,
    }
    results = {}
    async with httpx.AsyncClient(timeout=3.0) as client:
        for name, url in services.items():
            try:
                r = await client.get(f"{url}/health")
                results[name] = {"online": r.status_code == 200, "url": url}
            except Exception:
                results[name] = {"online": False, "url": url}
    return {"services": results}


# ── Discipline Agents (Sisyphus) ─────────────────────────────────────────────

@app.post("/agent/discipline", tags=["Discipline Agents"])
async def discipline_run(req: DisciplineRequest, background_tasks: BackgroundTasks,
                         api_key: str = Depends(require_api_key)):
    """Sisyphus orchestrates Hephaestus, Oracle, Librarian, Explore in parallel."""
    session_id = str(uuid.uuid4())
    orchestrator = SisyphusOrchestrator(task_store=app.state.task_store)

    async def run():
        result = await orchestrator.run(
            session_id=session_id,
            objective=req.objective,
            repo_path=req.repo_path,
            agents=req.agents,
        )
        await broadcast({"type": "discipline_done", "session_id": session_id, "result": result})
        app.state.tracker.record("discipline_agent")

    background_tasks.add_task(run)
    return {"session_id": session_id, "status": "running", "message": "Sisyphus + discipline agents started"}


@app.post("/agent/discipline/single", tags=["Discipline Agents"])
async def discipline_single(agent: str, task: str, context: Optional[str] = None,
                            api_key: str = Depends(require_api_key)):
    """Run a single discipline agent: hephaestus, oracle, librarian, or explore."""
    result = await DisciplineAgent(agent).run(task, context)
    app.state.tracker.record(f"discipline_{agent}")
    return result


# ── UltraWork ────────────────────────────────────────────────────────────────

@app.post("/agent/ultrawork", tags=["UltraWork"])
async def ultrawork(req: UltraWorkRequest, background_tasks: BackgroundTasks,
                    api_key: str = Depends(require_api_key)):
    """One word. Every agent activates. Loops until done."""
    session_id = str(uuid.uuid4())
    engine = UltraWorkEngine(task_store=app.state.task_store)

    async def run():
        async def cb(step):
            await broadcast({"type": "ultrawork_step", "session_id": session_id, "step": step})

        result = await engine.run(
            session_id=session_id,
            objective=req.objective,
            repo_path=req.repo_path,
            max_loops=req.max_loops,
            progress_callback=cb,
        )
        await broadcast({"type": "ultrawork_done", "session_id": session_id, "result": result})
        app.state.tracker.record("ultrawork")

    background_tasks.add_task(run)
    return {"session_id": session_id, "status": "running", "message": "UltraWork engaged. All agents active."}


# ── IntentGate ───────────────────────────────────────────────────────────────

@app.post("/agent/intent", tags=["IntentGate"])
async def analyze_intent(req: IntentGateRequest, api_key: str = Depends(require_api_key)):
    """Analyze true user intent before classifying or acting."""
    gate = IntentGate()
    result = await gate.gate_and_route(req.request, req.context)
    app.state.tracker.record("intent_gate")
    return result


# ── Ralph Loop ───────────────────────────────────────────────────────────────

@app.post("/agent/ralph-loop", tags=["Ralph Loop"])
async def ralph_loop(req: RalphLoopRequest, background_tasks: BackgroundTasks,
                     api_key: str = Depends(require_api_key)):
    """Self-referential loop. Doesn't stop until 0 todos remain."""
    session_id = str(uuid.uuid4())
    loop = RalphLoop(task_store=app.state.task_store)

    async def run():
        async def cb(step):
            await broadcast({"type": "ralph_step", "session_id": session_id, "step": step})

        result = await loop.run(
            session_id=session_id,
            objective=req.objective,
            repo_path=req.repo_path,
            max_iterations=req.max_iterations,
            progress_callback=cb,
        )
        await broadcast({"type": "ralph_done", "session_id": session_id, "result": result})
        app.state.tracker.record("ralph_loop")

    background_tasks.add_task(run)
    return {"session_id": session_id, "status": "running"}


# ── Background Agents ────────────────────────────────────────────────────────

@app.post("/agent/background/fire", tags=["Background Agents"])
async def bg_fire(req: BackgroundAgentsRequest, api_key: str = Depends(require_api_key)):
    """Fire multiple specialist agents in the background. Returns agent_ids immediately."""
    agent_ids = app.state.bg_agents.fire_many(
        [a.model_dump() for a in req.agents],
        repo_path=req.repo_path,
    )
    app.state.tracker.record("background_agents")
    return {"agent_ids": agent_ids, "count": len(agent_ids), "status": "fired"}


@app.get("/agent/background/{agent_id}", tags=["Background Agents"])
async def bg_status(agent_id: str, api_key: str = Depends(require_api_key)):
    """Get status/result of a background agent."""
    result = app.state.bg_agents.status(agent_id)
    if not result:
        raise HTTPException(404, "Background agent not found")
    return result


@app.get("/agent/background", tags=["Background Agents"])
async def bg_list(api_key: str = Depends(require_api_key)):
    """List currently active background agent IDs."""
    return {"active_agents": app.state.bg_agents.list_active()}


# ── Comment Checker ───────────────────────────────────────────────────────────

@app.post("/code/comment-check", tags=["Code Quality"])
async def comment_check(req: CommentCheckRequest, api_key: str = Depends(require_api_key)):
    """Detect and remove AI-slop comments. Code reads like a senior wrote it."""
    result = check_comments(req.code, req.language)
    app.state.tracker.record("comment_check")
    return result


# ── Tmux Integration ──────────────────────────────────────────────────────────

@app.post("/tmux/create", tags=["Tmux"])
async def tmux_create(req: TmuxCreateRequest, api_key: str = Depends(require_api_key)):
    """Create a named tmux session."""
    session = TmuxSession(req.session_name)
    return session.create(req.working_dir)


@app.post("/tmux/send", tags=["Tmux"])
async def tmux_send(req: TmuxSendRequest, api_key: str = Depends(require_api_key)):
    """Send a command to a tmux session."""
    session = TmuxSession(req.session_name)
    return session.send(req.command, req.enter)


@app.post("/tmux/capture", tags=["Tmux"])
async def tmux_capture(req: TmuxCaptureRequest, api_key: str = Depends(require_api_key)):
    """Capture output from a tmux session."""
    session = TmuxSession(req.session_name)
    output = session.capture(req.lines)
    return {"session": req.session_name, "output": output}


@app.get("/tmux/sessions", tags=["Tmux"])
async def tmux_sessions(api_key: str = Depends(require_api_key)):
    """List all active tmux sessions."""
    return {
        "available": TmuxSession.is_available(),
        "sessions": TmuxSession.list_sessions(),
    }


@app.delete("/tmux/{session_name}", tags=["Tmux"])
async def tmux_kill(session_name: str, api_key: str = Depends(require_api_key)):
    """Kill a tmux session."""
    return TmuxSession(session_name).kill()


# ── Built-in MCPs ─────────────────────────────────────────────────────────────

@app.post("/mcp/exa/search", tags=["MCPs"])
async def mcp_exa_search(req: ExaSearchRequest, api_key: str = Depends(require_api_key)):
    """Exa AI semantic web search."""
    result = await ExaSearch().search(req.query, req.num_results)
    app.state.tracker.record("mcp_exa")
    return result


@app.post("/mcp/context7/docs", tags=["MCPs"])
async def mcp_context7_docs(req: Context7Request, api_key: str = Depends(require_api_key)):
    """Context7 official library documentation lookup."""
    result = await Context7().search_and_fetch(req.library, req.topic or req.library)
    app.state.tracker.record("mcp_context7")
    return result


@app.post("/mcp/grep-app/search", tags=["MCPs"])
async def mcp_grep_app(req: GrepAppRequest, api_key: str = Depends(require_api_key)):
    """Grep.app GitHub code search across millions of repos."""
    result = await GrepApp().search(req.query, req.language)
    app.state.tracker.record("mcp_grepapp")
    return result


# ── Prometheus Planner ────────────────────────────────────────────────────────

@app.post("/planner/interview", tags=["Prometheus Planner"])
async def planner_interview(req: PrometheusInterviewRequest, api_key: str = Depends(require_api_key)):
    """Phase 1: Prometheus interviews you before planning."""
    planner = PrometheusPlanner()
    result = await planner.start_interview(req.objective, req.context)
    app.state.tracker.record("planner_interview")
    return result


@app.post("/planner/build", tags=["Prometheus Planner"])
async def planner_build(req: PrometheusBuildPlanRequest, api_key: str = Depends(require_api_key)):
    """Phase 2: Build execution plan from interview answers."""
    planner = PrometheusPlanner()
    result = await planner.build_plan(req.objective, req.answers, req.questions)
    app.state.tracker.record("planner_build")
    return result


@app.post("/planner/quick", tags=["Prometheus Planner"])
async def planner_quick(req: PrometheusQuickPlanRequest, api_key: str = Depends(require_api_key)):
    """Direct plan without interview — for well-defined objectives."""
    planner = PrometheusPlanner()
    result = await planner.quick_plan(req.objective, req.context)
    app.state.tracker.record("planner_quick")
    return result


# ── Init Deep ────────────────────────────────────────────────────────────────

@app.post("/agent/init-deep", tags=["Init Deep"])
async def agent_init_deep(req: InitDeepRequest, background_tasks: BackgroundTasks,
                          api_key: str = Depends(require_api_key)):
    """Auto-generate hierarchical AGENTS.md files throughout a project."""
    run_id = str(uuid.uuid4())

    async def run():
        result = init_deep(
            project_path=req.project_path,
            overwrite=req.overwrite,
            max_depth=req.max_depth,
            dry_run=req.dry_run,
        )
        await broadcast({"type": "init_deep_done", "run_id": run_id, "result": result})
        app.state.tracker.record("init_deep")

    background_tasks.add_task(run)
    return {"run_id": run_id, "status": "running", "project": req.project_path}


# ══════════════════════════════════════════════════════════════════════════════
# ── CyberShield Suite — Exclusive AI Cybersecurity Intelligence ───────────────
# ══════════════════════════════════════════════════════════════════════════════

@app.post("/cyber/threat-dna", tags=["CyberShield"])
async def threat_dna(req: ThreatDNARequest, api_key: str = Depends(require_api_key)):
    """ThreatDNA™ — Behavioral DNA fingerprint for any attack pattern. Full access included."""
    result = await asyncio.to_thread(analyze_threat_dna, req)
    app.state.tracker.record("threat_dna")
    return result


@app.post("/cyber/apt-attribution", tags=["CyberShield"])
async def apt_attribution(req: APTAttributionRequest, api_key: str = Depends(require_api_key)):
    """APT Attribution Engine — Nation-state & criminal group attribution. Full access included."""
    result = await asyncio.to_thread(attribute_apt, req)
    app.state.tracker.record("apt_attribution")
    return result


@app.post("/cyber/zero-day-oracle", tags=["CyberShield"])
async def zero_day_oracle(req: ZeroDayOracleRequest, api_key: str = Depends(require_api_key)):
    """Zero-Day Oracle™ — Predicts undiscovered vulnerabilities. Full access included."""
    result = await asyncio.to_thread(run_zero_day_oracle, req)
    app.state.tracker.record("zero_day_oracle")
    return result


@app.post("/cyber/supply-chain", tags=["CyberShield"])
async def supply_chain_scan(req: SupplyChainRequest, api_key: str = Depends(require_api_key)):
    """Supply Chain Poison Detector — Full access included."""
    result = await asyncio.to_thread(scan_supply_chain, req)
    app.state.tracker.record("supply_chain")
    return result


@app.post("/cyber/redteam", tags=["CyberShield"])
async def redteam_assessment(req: RedTeamRequest, api_key: str = Depends(require_api_key)):
    """RedTeam Agent™ — AI autonomous pentester. Full access included.
    REQUIRES authorization_confirmation: 'I confirm this is authorized'"""
    result = await asyncio.to_thread(run_redteam, req)
    app.state.tracker.record("redteam")
    return result


@app.post("/cyber/social-engineering", tags=["CyberShield"])
async def social_engineering_defense(req: SocialEngineeringRequest, api_key: str = Depends(require_api_key)):
    """Social Engineering Defense™ — SE attack surface analyzer. Full access included."""
    result = await asyncio.to_thread(analyze_social_engineering, req)
    app.state.tracker.record("social_engineering")
    return result


@app.post("/cyber/scam-shield", tags=["CyberShield"])
async def scam_shield(req: ScamShieldRequest, api_key: str = Depends(require_api_key)):
    """Scam Shield™ — AI scam & fraud message analyzer. Covers Malaysian and global scam patterns."""
    result = await asyncio.to_thread(analyze_scam, req)
    app.state.tracker.record("scam_shield")
    return result


@app.post("/cyber/privacy-dna", tags=["CyberShield"])
async def privacy_dna(req: PrivacyDNARequest, api_key: str = Depends(require_api_key)):
    """Privacy DNA™ — Personal digital exposure analyzer with cleanup roadmap."""
    result = await asyncio.to_thread(analyze_privacy_dna, req)
    app.state.tracker.record("privacy_dna")
    return result


@app.post("/cyber/deepfake-detector", tags=["CyberShield"])
async def deepfake_detector(req: DeepfakeDetectorRequest, api_key: str = Depends(require_api_key)):
    """Deepfake Detector™ — AI-generated content and synthetic identity analyzer."""
    result = await asyncio.to_thread(detect_deepfake, req)
    app.state.tracker.record("deepfake_detector")
    return result


@app.post("/cyber/metadata-xray", tags=["CyberShield"])
async def metadata_xray(req: MetadataXRayRequest, api_key: str = Depends(require_api_key)):
    """Metadata X-Ray™ — Hidden metadata and privacy leak scanner for files and documents."""
    result = await asyncio.to_thread(analyze_metadata, req)
    app.state.tracker.record("metadata_xray")
    return result


@app.post("/cyber/account-sentinel", tags=["CyberShield"])
async def account_sentinel(req: AccountSentinelRequest, api_key: str = Depends(require_api_key)):
    """Account Takeover Sentinel™ — 12-dimension account security risk analyzer."""
    result = await asyncio.to_thread(analyze_account_security, req)
    app.state.tracker.record("account_sentinel")
    return result


@app.post("/cyber/threat-digest", tags=["CyberShield"])
async def threat_digest(req: ThreatDigestRequest, api_key: str = Depends(require_api_key)):
    """Threat Intel Digest™ — Personalized threat briefing for your industry and tech stack."""
    result = await asyncio.to_thread(generate_threat_digest, req)
    app.state.tracker.record("threat_digest")
    return result


@app.post("/cyber/phone-intelligence", tags=["CyberShield"])
async def phone_intelligence(req: PhoneIntelligenceRequest, api_key: str = Depends(require_api_key)):
    """Phone Intelligence™ — Phone number risk, carrier, and scam call analysis."""
    result = await asyncio.to_thread(analyze_phone, req)
    app.state.tracker.record("phone_intelligence")
    return result


@app.post("/cyber/investment-fraud-scanner", tags=["CyberShield"])
async def investment_fraud_scanner(req: InvestmentFraudRequest, api_key: str = Depends(require_api_key)):
    """Investment Fraud Scanner™ — Ponzi/pyramid/forex/crypto scam detector."""
    result = await asyncio.to_thread(scan_investment_fraud, req)
    app.state.tracker.record("investment_fraud_scanner")
    return result


@app.post("/cyber/fake-job-detector", tags=["CyberShield"])
async def fake_job_detector(req: FakeJobRequest, api_key: str = Depends(require_api_key)):
    """Fake Job Detector™ — Job offer legitimacy + human trafficking risk analyzer."""
    result = await asyncio.to_thread(detect_fake_job, req)
    app.state.tracker.record("fake_job_detector")
    return result


@app.post("/cyber/dark-web-monitor", tags=["CyberShield"])
async def dark_web_monitor(req: DarkWebMonitorRequest, api_key: str = Depends(require_api_key)):
    """Dark Web Exposure Monitor™ — Personal data breach intelligence."""
    result = await asyncio.to_thread(monitor_dark_web, req)
    app.state.tracker.record("dark_web_monitor")
    return result


@app.post("/cyber/link-safety-scanner", tags=["CyberShield"])
async def link_safety_scanner(req: LinkSafetyRequest, api_key: str = Depends(require_api_key)):
    """Link Safety Scanner™ — URL and QR code risk analyzer."""
    result = await asyncio.to_thread(scan_link_safety, req)
    app.state.tracker.record("link_safety_scanner")
    return result


@app.post("/cyber/parcel-scam-detector", tags=["CyberShield"])
async def parcel_scam_detector(req: ParcelScamRequest, api_key: str = Depends(require_api_key)):
    """Parcel Scam Detector™ — Fake courier and delivery fraud analyzer."""
    result = await asyncio.to_thread(detect_parcel_scam, req)
    app.state.tracker.record("parcel_scam_detector")
    return result


@app.post("/cyber/cve-intel", tags=["CyberShield"])
async def cve_intel(req: CVEIntelRequest, api_key: str = Depends(require_api_key)):
    """CVEIntel™ — CVE & vulnerability intelligence with CVSS, EPSS, PoC status & remediation."""
    result = await asyncio.to_thread(analyze_cve, req)
    app.state.tracker.record("cve_intel")
    return result


@app.post("/cyber/threat-modeler", tags=["CyberShield"])
async def threat_modeler(req: ThreatModelerRequest, api_key: str = Depends(require_api_key)):
    """ThreatModeler™ — STRIDE + MITRE ATT&CK threat modeling from architecture description."""
    result = await asyncio.to_thread(model_threats, req)
    app.state.tracker.record("threat_modeler")
    return result


@app.post("/cyber/secrets-scanner", tags=["CyberShield"])
async def secrets_scanner(req: SecretsScannerRequest, api_key: str = Depends(require_api_key)):
    """SecretsScanner™ — Detect exposed credentials, API keys & tokens in code/config."""
    result = await asyncio.to_thread(scan_secrets, req)
    app.state.tracker.record("secrets_scanner")
    return result


@app.post("/cyber/jwt-inspector", tags=["CyberShield"])
async def jwt_inspector(req: JWTInspectorRequest, api_key: str = Depends(require_api_key)):
    """JWTInspector™ — Decode, validate & find vulnerabilities in JWT tokens."""
    result = await asyncio.to_thread(inspect_jwt, req)
    app.state.tracker.record("jwt_inspector")
    return result


@app.post("/cyber/headers-auditor", tags=["CyberShield"])
async def headers_auditor(req: HeadersAuditorRequest, api_key: str = Depends(require_api_key)):
    """HeadersAuditor™ — Security headers analysis with grade, fixes & server config snippets."""
    result = await asyncio.to_thread(audit_headers, req)
    app.state.tracker.record("headers_auditor")
    return result


@app.post("/cyber/log-forensics", tags=["CyberShield"])
async def log_forensics(req: LogForensicsRequest, api_key: str = Depends(require_api_key)):
    """LogForensics™ — AI-powered log analysis for attack detection, IOC extraction & incident triage."""
    result = await asyncio.to_thread(analyze_logs, req)
    app.state.tracker.record("log_forensics")
    return result


@app.post("/dev/pr-autopilot", tags=["Dev Suite"])
async def pr_autopilot(req: PRAutopilotRequest, api_key: str = Depends(require_api_key)):
    """PR Autopilot™ — Generate complete PR title, description, review checklist & risk assessment from git diff."""
    result = await asyncio.to_thread(generate_pr_description, req)
    app.state.tracker.record("pr_autopilot")
    return result


@app.post("/dev/regex-whisperer", tags=["Dev Suite"])
async def regex_whisperer(req: RegexWhispererRequest, api_key: str = Depends(require_api_key)):
    """Regex Whisperer™ — Bidirectional: natural language → regex or regex → plain English explanation."""
    result = await asyncio.to_thread(whisper_regex, req)
    app.state.tracker.record("regex_whisperer")
    return result


@app.post("/dev/query-optimizer", tags=["Dev Suite"])
async def query_optimizer(req: QueryOptimizerRequest, api_key: str = Depends(require_api_key)):
    """QueryForge™ — Optimize SQL queries with index recommendations and rewritten query."""
    result = await asyncio.to_thread(optimize_query, req)
    app.state.tracker.record("query_optimizer")
    return result


@app.post("/dev/api-contract", tags=["Dev Suite"])
async def api_contract(req: APIContractRequest, api_key: str = Depends(require_api_key)):
    """APIContract™ — Auto-generate complete OpenAPI 3.0 spec from code or description."""
    result = await asyncio.to_thread(generate_api_contract, req)
    app.state.tracker.record("api_contract")
    return result


@app.post("/dev/changelog", tags=["Dev Suite"])
async def changelog(req: ChangelogAIRequest, api_key: str = Depends(require_api_key)):
    """ChangelogAI™ — Generate semantic changelog and release notes from git commit history."""
    result = await asyncio.to_thread(generate_changelog, req)
    app.state.tracker.record("changelog_ai")
    return result


@app.post("/dev/docker-forge", tags=["Dev Suite"])
async def docker_forge(req: DockerForgeRequest, api_key: str = Depends(require_api_key)):
    """DockerForge™ — Generate production-grade Dockerfile + docker-compose from tech stack."""
    result = await asyncio.to_thread(forge_docker, req)
    app.state.tracker.record("docker_forge")
    return result


@app.post("/dev/error-studio", tags=["Dev Suite"])
async def error_studio(req: ErrorStudioRequest, api_key: str = Depends(require_api_key)):
    """ErrorStudio™ — Transform cryptic errors into user-friendly, RFC 7807 compliant responses."""
    result = await asyncio.to_thread(improve_error, req)
    app.state.tracker.record("error_studio")
    return result


@app.post("/dev/load-forge", tags=["Dev Suite"])
async def load_forge(req: LoadForgeRequest, api_key: str = Depends(require_api_key)):
    """LoadForge™ — Generate k6, Locust, or Artillery load test scripts for any API."""
    result = await asyncio.to_thread(forge_load_test, req)
    app.state.tracker.record("load_forge")
    return result


@app.get("/cyber/capabilities", tags=["CyberShield"])
async def cyber_capabilities(_=Depends(require_api_key)):
    """List all CyberShield exclusive features and their tier requirements."""
    return {
        "cybershield_suite": {
            "description": "Cortex AI's exclusive cybersecurity intelligence suite — features no other platform offers",
            "features": [
                {
                    "name": "ThreatDNA™",
                    "endpoint": "POST /cyber/threat-dna",
                    "tier": "enterprise",
                    "description": "Behavioral attack fingerprinting with MITRE ATT&CK mapping and APT group attribution",
                    "exclusive": True,
                    "why_exclusive": "No other platform generates behavioral DNA fingerprints at this price point"
                },
                {
                    "name": "APT Attribution Engine",
                    "endpoint": "POST /cyber/apt-attribution",
                    "tier": "enterprise",
                    "description": "Nation-state & criminal group attribution from logs, IOCs, or TTPs",
                    "exclusive": True,
                    "why_exclusive": "Recorded Future charges $100k+/yr for this. We do it with AI."
                },
                {
                    "name": "Zero-Day Oracle™",
                    "endpoint": "POST /cyber/zero-day-oracle",
                    "tier": "pro",
                    "description": "Predicts UNDISCOVERED vulnerabilities that Snyk, Semgrep, and Bandit all miss",
                    "exclusive": True,
                    "why_exclusive": "Pattern-based prediction of unreported zero-days — not just CVE matching"
                },
                {
                    "name": "Supply Chain Poison Detector",
                    "endpoint": "POST /cyber/supply-chain",
                    "tier": "team",
                    "description": "Typosquatting, dependency confusion, malicious commits, maintainer compromise",
                    "exclusive": False,
                    "why_exclusive": "Deeper analysis than npm audit or pip-audit"
                },
                {
                    "name": "RedTeam Agent™",
                    "endpoint": "POST /cyber/redteam",
                    "tier": "enterprise",
                    "description": "AI autonomous penetration tester — chains vulns into realistic attack paths",
                    "exclusive": True,
                    "why_exclusive": "Not a scanner — thinks like an APT, generates full pentest reports"
                },
                {
                    "name": "Social Engineering Defense™",
                    "endpoint": "POST /cyber/social-engineering",
                    "tier": "team",
                    "description": "Find what attackers could use for phishing/pretexting, generate realistic simulations",
                    "exclusive": True,
                    "why_exclusive": "Generates actual AI phishing simulations from your own code's data leaks"
                }
            ]
        }
    }
