"""Cortex AI — Comprehensive API Test Suite (62 tests)"""
import json
import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from main import app

API_KEY = "cortex-test-key-1"
HEADERS = {"X-API-Key": API_KEY}

SAMPLE_PY = """
def divide(a, b):
    return a / b

def greet(name):
    print("Hello, " + name)

class UserManager:
    def __init__(self):
        self.users = {}

    def add_user(self, user_id, data):
        self.users[user_id] = data

    def get_user(self, user_id):
        return self.users[user_id]
"""

SAMPLE_VULN_PY = """
import sqlite3
password = "admin123"
api_key = "sk-abcdef1234567890abcdef"

def get_user(user_id):
    conn = sqlite3.connect("db.sqlite")
    cur = conn.cursor()
    cur.execute("SELECT * FROM users WHERE id = " + user_id)
    return cur.fetchone()
"""

SAMPLE_REQS = """
flask==0.12.0
requests==2.18.0
cryptography==1.0.0
django==2.0.0
"""

# ── Mock helpers ──────────────────────────────────────────────────────────────

def mock_ask_json_code_review(**kwargs):
    return {
        "score": 72, "grade": "B", "complexity": "medium",
        "issues": [{"severity": "medium", "category": "quality", "line": 8,
                    "message": "Missing null check", "suggestion": "Add guard clause"}],
        "summary": "Code is functional but has some quality issues.",
        "strengths": ["Clear naming"], "recommendations": ["Add type hints"],
        "estimated_fix_time_minutes": 15
    }

def mock_ask_json_security(**kwargs):
    return {
        "risk_score": 80, "vulnerabilities": [
            {"severity": "critical", "cve": None, "owasp_category": "A03:2021",
             "line": 9, "description": "SQL injection via string concatenation",
             "remediation": "Use parameterized queries"}
        ],
        "summary": "High risk: SQL injection and hardcoded credentials.",
        "compliant": False, "attack_vectors": ["SQL injection"]
    }

def mock_ask_json_tech_debt(**kwargs):
    return {
        "debt_score": 45, "maintainability_index": 65, "total_effort_hours": 4.5,
        "items": [{"category": "complexity", "severity": "medium", "effort_hours": 2.0,
                   "description": "High cyclomatic complexity", "location": "divide",
                   "refactoring_suggestion": "Extract helper methods"}],
        "priority_order": ["High cyclomatic complexity"],
        "summary": "Moderate tech debt, prioritize complexity reduction.",
        "quick_wins": ["Add type hints"]
    }

def mock_ask_json_compliance(**kwargs):
    return {
        "compliant": False, "score": 40,
        "violations": [{"standard": "GDPR", "rule": "Article 32", "severity": "high",
                        "description": "No encryption for data at rest",
                        "remediation": "Encrypt sensitive data", "line": None}],
        "summary": "GDPR violations found.", "standards_checked": ["GDPR"],
        "positive_controls": []
    }

def mock_ask_json_bug_predict(**kwargs):
    return {
        "overall_risk": "high", "risk_score": 75,
        "predicted_bugs": [{"risk_level": "high", "probability": 0.8,
                            "bug_type": "ZeroDivisionError", "location": "divide",
                            "description": "Division by zero when b=0",
                            "prevention": "Add guard: if b == 0: raise ValueError"}],
        "summary": "Division by zero is highly likely.", "safe_patterns": []
    }

def mock_ask_json_architecture(**kwargs):
    return {
        "diagram_mermaid": "graph TD\n    A[Client] --> B[API]\n    B --> C[(DB)]",
        "diagram_type": "system",
        "components": [{"name": "API", "type": "service", "description": "REST API"}],
        "description": "Simple 3-tier architecture.",
        "key_patterns": ["REST"]
    }

def mock_ask_json_deps(**kwargs):
    return {
        "vulnerable_count": 3, "outdated_count": 2,
        "vulnerable_packages": [{"package": "flask", "current_version": "0.12.0",
                                  "safe_version": "3.0.0", "severity": "high",
                                  "cve": "CVE-2023-30861",
                                  "description": "Multiple security issues"}],
        "updated_requirements": "flask>=3.0.0\nrequests>=2.31.0",
        "summary": "Several critical vulnerabilities found.",
        "abandoned_packages": [], "license_issues": []
    }

def mock_ask_json_sprint(**kwargs):
    return {
        "sprint_goal": "Ship OAuth2 login",
        "tasks": [{"title": "Implement OAuth2 provider", "description": "Add Google OAuth2",
                   "story_points": 5, "priority": "high", "assignee_type": "backend",
                   "acceptance_criteria": ["User can login with Google"]}],
        "total_points": 5, "recommended_capacity": 24,
        "risks": ["OAuth provider rate limits"], "dependencies": []
    }

def mock_ask_json_incident(**kwargs):
    return {
        "root_cause": "Connection pool exhausted due to missing connection.close() calls",
        "severity": "high",
        "affected_components": ["api-gateway", "database"],
        "immediate_actions": ["Restart the service", "Increase pool size temporarily"],
        "long_term_fixes": ["Fix connection leaks", "Add connection pooling metrics"],
        "estimated_resolution_minutes": 30,
        "postmortem_template": "# Postmortem\n## Root Cause\nConnection leak",
        "signals_to_monitor": ["db_connection_pool_utilization"]
    }

def mock_ask_migration(*args, **kwargs):
    return json.dumps({
        "migration_code": "def upgrade():\n    op.add_column('users', sa.Column('email', sa.String(255)))",
        "rollback_code": "def downgrade():\n    op.drop_column('users', 'email')",
        "steps": ["Run alembic upgrade head"],
        "warnings": [], "estimated_downtime_minutes": 0, "is_reversible": True
    })

def mock_ask_iac(*args, **kwargs):
    return json.dumps({
        "code": 'resource "aws_instance" "api" { instance_type = "t3.micro" }',
        "tool": "terraform", "cloud_provider": "aws",
        "resources": ["aws_instance", "aws_rds_instance"],
        "estimated_monthly_cost": "$45-80/month",
        "deployment_steps": ["terraform init", "terraform plan", "terraform apply"],
        "security_notes": ["Encryption enabled"]
    })

def mock_ask_modernize(*args, **kwargs):
    return json.dumps({
        "modernized_code": "const add = (a, b) => a + b;",
        "changes_summary": ["Arrow function syntax", "const over var"],
        "breaking_changes": [],
        "migration_steps": ["Update Node.js to >= 14"],
        "dependencies_to_add": [], "dependencies_to_remove": []
    })

def mock_ask_onboard(*args, **kwargs):
    return json.dumps({
        "architecture_overview": "A FastAPI service with CRUD operations.",
        "key_components": [{"name": "UserManager", "purpose": "Manages users", "file": "main.py"}],
        "getting_started_steps": ["pip install -r requirements.txt", "uvicorn main:app"],
        "important_patterns": ["Repository pattern for data access"],
        "gotchas": ["UserManager.get_user raises KeyError if user not found"],
        "learning_path": ["Read models.py first", "Then main.py"],
        "first_tasks": ["Add error handling to get_user"]
    })

def mock_ask_docs(*args, **kwargs):
    return json.dumps({
        "documented_code": '"""Module docstring."""\n' + SAMPLE_PY,
        "readme_section": "## UserManager\nManages user data.",
        "api_reference": "### `divide(a, b)` -> float"
    })

def mock_ask_tests(*args, **kwargs):
    return "def test_divide():\n    assert divide(4, 2) == 2\n\ndef test_divide_by_zero():\n    with pytest.raises(ZeroDivisionError):\n        divide(1, 0)"

def mock_ask_slash(*args, **kwargs):
    return "Here is the AI response for the slash command."


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


# ── Health & Root ─────────────────────────────────────────────────────────────

def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "ok"
    assert data["service"] == "Cortex AI"
    assert "version" in data


def test_root_returns_html(client):
    r = client.get("/")
    assert r.status_code == 200
    assert "Cortex AI" in r.text


def test_no_api_key_rejected(client):
    r = client.post("/review", json={"code": "x=1", "language": "python"})
    assert r.status_code == 401


def test_wrong_api_key_rejected(client):
    r = client.post("/review", json={"code": "x=1"}, headers={"X-API-Key": "bad-key-xyz"})
    assert r.status_code == 401


# ── Analytics & Cost ─────────────────────────────────────────────────────────

def test_analytics(client):
    r = client.get("/analytics", headers=HEADERS)
    assert r.status_code == 200
    data = r.json()
    assert "total_tasks" in data
    assert "top_features" in data
    assert "success_rate" in data


def test_cost_summary(client):
    r = client.get("/cost", headers=HEADERS)
    assert r.status_code == 200
    assert "total_cost_usd" in r.json()


def test_cost_recent(client):
    r = client.get("/cost/recent?limit=5", headers=HEADERS)
    assert r.status_code == 200
    assert "records" in r.json()


# ── Code Review ───────────────────────────────────────────────────────────────

def test_code_review_basic(client):
    with patch("features.code_review.ask_json", return_value=mock_ask_json_code_review()):
        r = client.post("/review", headers=HEADERS, json={"code": SAMPLE_PY, "language": "python"})
    assert r.status_code == 200
    data = r.json()
    assert 0 <= data["score"] <= 100
    assert data["grade"] in ["A", "B", "C", "D", "F"]
    assert "issues" in data
    assert "summary" in data


def test_code_review_with_filename(client):
    with patch("features.code_review.ask_json", return_value=mock_ask_json_code_review()):
        r = client.post("/review", headers=HEADERS, json={
            "code": SAMPLE_PY, "language": "python", "filename": "utils.py"
        })
    assert r.status_code == 200
    assert r.json()["score"] is not None


def test_code_review_missing_code_rejected(client):
    r = client.post("/review", headers=HEADERS, json={"language": "python"})
    assert r.status_code == 422


# ── Security Scan ─────────────────────────────────────────────────────────────

def test_security_scan_clean_code(client):
    with patch("features.security.ask_json", return_value=mock_ask_json_security()):
        r = client.post("/security/scan", headers=HEADERS, json={"code": SAMPLE_PY, "language": "python"})
    assert r.status_code == 200
    data = r.json()
    assert "risk_score" in data
    assert "vulnerabilities" in data
    assert "compliant" in data


def test_security_scan_catches_hardcoded_secret(client):
    # Pre-scan (regex) should fire WITHOUT needing the AI — no mock needed
    with patch("features.security.ask_json", return_value={
        "risk_score": 90, "vulnerabilities": [], "summary": "High risk.",
        "compliant": False, "attack_vectors": []
    }):
        r = client.post("/security/scan", headers=HEADERS, json={
            "code": SAMPLE_VULN_PY, "language": "python"
        })
    assert r.status_code == 200
    data = r.json()
    assert len(data["vulnerabilities"]) > 0  # pre-scan must catch hardcoded secret
    assert data["compliant"] is False


def test_security_scan_sql_injection(client):
    with patch("features.security.ask_json", return_value=mock_ask_json_security()):
        r = client.post("/security/scan", headers=HEADERS, json={
            "code": SAMPLE_VULN_PY, "language": "python"
        })
    assert r.status_code == 200
    assert r.json()["risk_score"] > 0


# ── Test Generation ────────────────────────────────────────────────────────────

def test_generate_tests_pytest(client):
    with patch("features.test_gen.ask", side_effect=mock_ask_tests):
        r = client.post("/tests/generate", headers=HEADERS, json={
            "code": SAMPLE_PY, "language": "python", "framework": "pytest", "coverage_target": 80
        })
    assert r.status_code == 200
    data = r.json()
    assert "tests" in data
    assert data["test_count"] >= 1
    assert data["framework"] == "pytest"


def test_generate_tests_jest(client):
    mock_js_tests = 'it("adds numbers", () => { expect(add(1,2)).toBe(3); })'
    with patch("features.test_gen.ask", return_value=mock_js_tests):
        r = client.post("/tests/generate", headers=HEADERS, json={
            "code": "function add(a,b){return a+b;}", "language": "javascript",
            "framework": "jest", "coverage_target": 90
        })
    assert r.status_code == 200
    assert len(r.json()["tests"]) > 0


# ── Tech Debt ─────────────────────────────────────────────────────────────────

def test_tech_debt_analyze(client):
    with patch("features.tech_debt.ask_json", return_value=mock_ask_json_tech_debt()):
        r = client.post("/tech-debt/analyze", headers=HEADERS, json={
            "code": SAMPLE_PY, "language": "python"
        })
    assert r.status_code == 200
    data = r.json()
    assert "debt_score" in data
    assert "items" in data
    assert "summary" in data
    assert "total_effort_hours" in data


# ── Compliance ────────────────────────────────────────────────────────────────

def test_compliance_check(client):
    with patch("features.compliance.ask_json", return_value=mock_ask_json_compliance()):
        r = client.post("/compliance/check", headers=HEADERS, json={
            "code": SAMPLE_VULN_PY, "standards": ["GDPR"], "language": "python"
        })
    assert r.status_code == 200
    data = r.json()
    assert "compliant" in data
    assert "score" in data
    assert "violations" in data


def test_compliance_multiple_standards(client):
    mock_result = {**mock_ask_json_compliance(), "standards_checked": ["GDPR", "SOC2"]}
    with patch("features.compliance.ask_json", return_value=mock_result):
        r = client.post("/compliance/check", headers=HEADERS, json={
            "code": SAMPLE_PY, "standards": ["GDPR", "SOC2"], "language": "python"
        })
    assert r.status_code == 200


# ── Bug Prediction ────────────────────────────────────────────────────────────

def test_bug_predict(client):
    with patch("features.bug_predictor.ask_json", return_value=mock_ask_json_bug_predict()):
        r = client.post("/bugs/predict", headers=HEADERS, json={"code": SAMPLE_PY, "language": "python"})
    assert r.status_code == 200
    data = r.json()
    assert data["overall_risk"] in ["critical", "high", "medium", "low"]
    assert 0 <= data["risk_score"] <= 100
    assert "predicted_bugs" in data


def test_bug_predict_with_diff(client):
    with patch("features.bug_predictor.ask_json", return_value=mock_ask_json_bug_predict()):
        r = client.post("/bugs/predict", headers=HEADERS, json={
            "code": SAMPLE_PY, "language": "python",
            "git_diff": "+ return a / b  # potential division by zero"
        })
    assert r.status_code == 200
    assert "risk_score" in r.json()


# ── Architecture ──────────────────────────────────────────────────────────────

def test_architecture_diagram(client):
    with patch("features.architecture.ask", return_value=json.dumps(mock_ask_json_architecture())):
        r = client.post("/architecture/diagram", headers=HEADERS, json={
            "description": "A FastAPI service with PostgreSQL and Redis",
            "diagram_type": "system"
        })
    assert r.status_code == 200
    data = r.json()
    assert "diagram_mermaid" in data
    assert len(data["diagram_mermaid"]) > 0


def test_architecture_from_code(client):
    with patch("features.architecture.ask", return_value=json.dumps(mock_ask_json_architecture())):
        r = client.post("/architecture/diagram", headers=HEADERS, json={
            "code": SAMPLE_PY, "diagram_type": "class"
        })
    assert r.status_code == 200
    assert "diagram_mermaid" in r.json()


# ── Dependency Audit ──────────────────────────────────────────────────────────

def test_dependency_audit(client):
    with patch("features.dependencies.ask_json", return_value=mock_ask_json_deps()):
        r = client.post("/dependencies/audit", headers=HEADERS, json={
            "requirements_content": SAMPLE_REQS, "package_manager": "pip", "language": "python"
        })
    assert r.status_code == 200
    data = r.json()
    assert "vulnerable_count" in data
    assert "vulnerable_packages" in data
    assert "summary" in data


# ── Migration ─────────────────────────────────────────────────────────────────

def test_migration_generate(client):
    with patch("features.migrations.ask", side_effect=mock_ask_migration):
        r = client.post("/migrations/generate", headers=HEADERS, json={
            "models_code": "class User(Base):\n    id = Column(Integer, primary_key=True)",
            "language": "python", "orm": "sqlalchemy", "migration_name": "add_users"
        })
    assert r.status_code == 200
    data = r.json()
    assert "migration_code" in data
    assert "rollback_code" in data


# ── IaC Generation ────────────────────────────────────────────────────────────

def test_iac_generate(client):
    with patch("features.iac.ask", side_effect=mock_ask_iac):
        r = client.post("/iac/generate", headers=HEADERS, json={
            "description": "Web API with EC2 and RDS",
            "cloud_provider": "aws", "tool": "terraform", "services": ["ec2", "rds"]
        })
    assert r.status_code == 200
    data = r.json()
    assert "code" in data
    assert data["tool"] == "terraform"
    assert data["cloud_provider"] == "aws"


# ── Sprint Planning ────────────────────────────────────────────────────────────

def test_sprint_plan(client):
    with patch("features.sprint.ask_json", return_value=mock_ask_json_sprint()):
        r = client.post("/sprint/plan", headers=HEADERS, json={
            "epic_description": "Build user authentication with OAuth2",
            "team_size": 3, "sprint_duration_days": 14,
            "tech_stack": ["python", "fastapi"]
        })
    assert r.status_code == 200
    data = r.json()
    assert "sprint_goal" in data
    assert "tasks" in data
    assert len(data["tasks"]) > 0
    assert data["total_points"] > 0
    for task in data["tasks"]:
        assert task["story_points"] in [1, 2, 3, 5, 8, 13]


# ── Incident Analysis ─────────────────────────────────────────────────────────

def test_incident_analyze(client):
    with patch("features.incident.ask_json", return_value=mock_ask_json_incident()):
        r = client.post("/incident/analyze", headers=HEADERS, json={
            "logs": "2024-01-15 03:42:11 ERROR Connection pool exhausted",
            "error_message": "Connection pool exhausted",
            "service_name": "api-gateway", "environment": "production"
        })
    assert r.status_code == 200
    data = r.json()
    assert "root_cause" in data
    assert data["severity"] in ["critical", "high", "medium", "low"]
    assert len(data["immediate_actions"]) > 0


# ── Docs Generation ────────────────────────────────────────────────────────────

def test_docs_generate(client):
    with patch("features.docs_gen.ask", side_effect=mock_ask_docs):
        r = client.post("/docs/generate", headers=HEADERS, json={
            "code": SAMPLE_PY, "language": "python",
            "doc_style": "google", "include_examples": True
        })
    assert r.status_code == 200
    data = r.json()
    assert "documented_code" in data
    assert "readme_section" in data
    assert "api_reference" in data


# ── Onboarding ────────────────────────────────────────────────────────────────

def test_onboard(client):
    with patch("features.onboarding.ask", side_effect=mock_ask_onboard):
        r = client.post("/onboard", headers=HEADERS, json={
            "code_sample": SAMPLE_PY, "role": "backend developer", "experience_level": "mid"
        })
    assert r.status_code == 200
    data = r.json()
    assert "architecture_overview" in data
    assert "getting_started_steps" in data
    assert "gotchas" in data


# ── Legacy Modernize ──────────────────────────────────────────────────────────

def test_legacy_modernize(client):
    with patch("features.modernizer.ask", side_effect=mock_ask_modernize):
        r = client.post("/legacy/modernize", headers=HEADERS, json={
            "code": "var x = 1; function add(a, b) { return a + b; }",
            "source_language": "javascript",
            "target_language": "javascript",
            "goals": ["use modern ES6+"]
        })
    assert r.status_code == 200
    data = r.json()
    assert "modernized_code" in data
    assert "changes_summary" in data


# ── ROI Calculator ────────────────────────────────────────────────────────────

def test_roi_calculate(client):
    r = client.post("/roi/calculate", headers=HEADERS, json={
        "team_size": 5, "avg_hourly_rate": 75,
        "tasks_automated_per_week": 10, "avg_task_minutes_saved": 30,
        "bugs_prevented_per_month": 5, "avg_bug_fix_hours": 4
    })
    assert r.status_code == 200
    data = r.json()
    assert data["annual_cost_saved"] > 0
    assert data["roi_percentage"] > 0
    assert data["weekly_hours_saved"] > 0
    assert "breakdown" in data
    assert data["breakdown"]["plan_cost_monthly_usd"] > 0


def test_roi_single_dev(client):
    r = client.post("/roi/calculate", headers=HEADERS, json={
        "team_size": 1, "avg_hourly_rate": 100,
        "tasks_automated_per_week": 5, "avg_task_minutes_saved": 20,
        "bugs_prevented_per_month": 2, "avg_bug_fix_hours": 3
    })
    assert r.status_code == 200
    assert r.json()["monthly_cost_saved"] > 0


# ── Scheduler ─────────────────────────────────────────────────────────────────

def test_scheduler_crud(client):
    r = client.post("/scheduler/jobs", headers=HEADERS, json={
        "name": "test-job", "task": "run tests", "cron_expression": "0 9 * * *"
    })
    assert r.status_code == 200
    job_id = r.json()["id"]

    r2 = client.get("/scheduler/jobs", headers=HEADERS)
    assert any(j["id"] == job_id for j in r2.json()["jobs"])

    r3 = client.patch(f"/scheduler/jobs/{job_id}/toggle", headers=HEADERS)
    assert r3.status_code == 200

    client.delete(f"/scheduler/jobs/{job_id}", headers=HEADERS)
    r4 = client.get("/scheduler/jobs", headers=HEADERS)
    assert not any(j["id"] == job_id for j in r4.json()["jobs"])


# ── Hooks ─────────────────────────────────────────────────────────────────────

def test_hooks_crud(client):
    r = client.post("/hooks", headers=HEADERS, json={
        "name": "lint-hook", "trigger": "after_edit", "command": "ruff check ."
    })
    assert r.status_code == 200
    hook_id = r.json()["id"]

    r2 = client.get("/hooks", headers=HEADERS)
    assert any(h["id"] == hook_id for h in r2.json()["hooks"])

    r3 = client.delete(f"/hooks/{hook_id}", headers=HEADERS)
    assert r3.status_code == 200
    assert r3.json()["removed"] is True


# ── Slash Commands ────────────────────────────────────────────────────────────

def test_slash_commands_list(client):
    r = client.get("/slash-commands", headers=HEADERS)
    assert r.status_code == 200
    names = [c["name"] for c in r.json()["commands"]]
    assert "review-pr" in names


def test_slash_command_add_run_delete(client):
    r = client.post("/slash-commands", headers=HEADERS, json={
        "name": "test-cmd", "description": "test", "prompt_template": "Summarize: {code}"
    })
    assert r.status_code == 200

    with patch("features.slash_commands.ask", side_effect=mock_ask_slash):
        r2 = client.post("/slash-commands/test-cmd/run", headers=HEADERS, json={"code": "x = 1"})
    assert r2.status_code == 200
    assert "result" in r2.json()

    r3 = client.delete("/slash-commands/test-cmd", headers=HEADERS)
    assert r3.status_code == 200


# ── Knowledge Base ────────────────────────────────────────────────────────────

def test_knowledge_base_crud(client):
    r = client.post("/knowledge-base", headers=HEADERS, json={
        "title": "Avoid N+1 queries",
        "content": "Use select_related() in Django ORM.",
        "tags": ["django", "performance"], "category": "pattern"
    })
    assert r.status_code == 200
    eid = r.json()["id"]

    r2 = client.get("/knowledge-base", headers=HEADERS)
    assert any(e["id"] == eid for e in r2.json()["entries"])

    r3 = client.get("/knowledge-base/search?q=N%2B1", headers=HEADERS)
    assert r3.status_code == 200
    assert "results" in r3.json()

    client.delete(f"/knowledge-base/{eid}", headers=HEADERS)


def test_knowledge_base_filter_by_category(client):
    r = client.get("/knowledge-base?category=pattern", headers=HEADERS)
    assert r.status_code == 200


# ── Marketplace ────────────────────────────────────────────────────────────────

def test_marketplace_list(client):
    r = client.get("/marketplace", headers=HEADERS)
    assert r.status_code == 200
    assert len(r.json()["items"]) > 0


def test_marketplace_publish_and_install(client):
    r = client.post("/marketplace", headers=HEADERS, json={
        "name": "test-plugin", "description": "A test plugin",
        "type": "slash_command", "content": "/test command",
        "author": "test-user", "price": 0.0, "tags": ["test"]
    })
    assert r.status_code == 200
    item_id = r.json()["id"]

    r2 = client.post(f"/marketplace/{item_id}/install", headers=HEADERS)
    assert r2.status_code == 200
    assert r2.json()["installed"] is True


def test_marketplace_install_404(client):
    r = client.post("/marketplace/nonexistent-id-xyz/install", headers=HEADERS)
    assert r.status_code == 404


# ── Admin ─────────────────────────────────────────────────────────────────────

def test_provision_api_key(client):
    r = client.post("/admin/keys/provision", json={
        "admin_secret": "cortex-admin-secret", "label": "test-key", "tier": "pro"
    })
    assert r.status_code == 200
    data = r.json()
    assert data["api_key"].startswith("cx-")
    assert data["tier"] == "pro"
    assert data["label"] == "test-key"


def test_provision_key_wrong_secret(client):
    r = client.post("/admin/keys/provision", json={
        "admin_secret": "wrong-secret", "label": "hack", "tier": "enterprise"
    })
    assert r.status_code == 403


def test_list_keys_requires_admin(client):
    r = client.get("/admin/keys")
    assert r.status_code == 403


def test_list_keys_with_admin(client):
    r = client.get("/admin/keys", headers={"X-Admin-Secret": "cortex-admin-secret"})
    assert r.status_code == 200
    assert "keys" in r.json()


# ── Billing ────────────────────────────────────────────────────────────────────

def test_billing_success_page(client):
    r = client.get("/billing/success?plan=pro")
    assert r.status_code == 200
    assert "pro" in r.text.lower() or "Payment" in r.text


def test_billing_toyyibpay_create_missing_email(client):
    r = client.post("/billing/toyyibpay/create", headers=HEADERS, json={
        "plan": "pro", "customer_name": "Test User"
    })
    assert r.status_code == 422


# ── Suite Status ──────────────────────────────────────────────────────────────

def test_suite_status(client):
    r = client.get("/suite/status", headers=HEADERS)
    assert r.status_code == 200
    data = r.json()
    assert "services" in data
    for svc in ["password_analyzer", "phishing_detector", "ssl_analyzer", "email_analyzer"]:
        assert svc in data["services"]
        assert "online" in data["services"][svc]


# ── Git Diff ──────────────────────────────────────────────────────────────────

def test_diff_view(client):
    r = client.get("/diff?repo_path=/tmp", headers=HEADERS)
    assert r.status_code in [200, 500]


# ── Agent Endpoints ────────────────────────────────────────────────────────────

def test_agent_submit_task_returns_task_id(client):
    r = client.post("/agent/task", headers=HEADERS, json={
        "task": "List files in the current directory", "max_iterations": 1
    })
    assert r.status_code == 200
    data = r.json()
    assert "task_id" in data
    assert data["status"] == "running"


def test_agent_task_list(client):
    r = client.get("/agent/tasks", headers=HEADERS)
    assert r.status_code == 200
    assert "tasks" in r.json()


def test_agent_task_not_found(client):
    r = client.get("/agent/task/nonexistent-task-id", headers=HEADERS)
    assert r.status_code == 404


def test_background_agents_list(client):
    r = client.get("/agent/background", headers=HEADERS)
    assert r.status_code == 200
    assert "active_agents" in r.json()


def test_background_agent_not_found(client):
    r = client.get("/agent/background/nonexistent", headers=HEADERS)
    assert r.status_code == 404


# ── Comment Checker ───────────────────────────────────────────────────────────

def test_comment_check(client):
    from features.comment_checker import check_comments
    result = check_comments("# This adds two numbers\ndef add(a, b):\n    return a + b", "python")
    assert isinstance(result, dict)


# ── Tmux ─────────────────────────────────────────────────────────────────────

def test_tmux_sessions_list(client):
    r = client.get("/tmux/sessions", headers=HEADERS)
    assert r.status_code == 200
    data = r.json()
    assert "available" in data
    assert "sessions" in data


# ── MCP Endpoints ─────────────────────────────────────────────────────────────

def test_mcp_exa_search(client):
    r = client.post("/mcp/exa/search", headers=HEADERS, json={
        "query": "FastAPI best practices", "num_results": 3
    })
    assert r.status_code == 200


def test_mcp_context7_docs(client):
    r = client.post("/mcp/context7/docs", headers=HEADERS, json={
        "library": "fastapi", "topic": "dependency injection"
    })
    assert r.status_code == 200


def test_mcp_grep_app(client):
    r = client.post("/mcp/grep-app/search", headers=HEADERS, json={
        "query": "async def route", "language": "python"
    })
    assert r.status_code == 200


# ── Prometheus Planner ────────────────────────────────────────────────────────

def _make_mock_message(text: str):
    """Build a minimal mock Anthropic message response."""
    block = MagicMock()
    block.text = text
    msg = MagicMock()
    msg.content = [block]
    msg.usage = MagicMock(input_tokens=10, output_tokens=20)
    return msg

def test_planner_quick(client):
    mock_resp = json.dumps({
        "phase": "plan", "title": "Todo API", "goal": "Build a REST API",
        "milestones": [{"title": "Setup", "tasks": ["Init project"], "days": 1}],
        "risks": [], "success_criteria": ["API responds 200"]
    })
    with patch("features.prometheus_planner.client") as mock_client:
        mock_client.messages.create.return_value = _make_mock_message(mock_resp)
        r = client.post("/planner/quick", headers=HEADERS, json={
            "objective": "Build a REST API for a todo list app",
            "context": "Python, FastAPI, PostgreSQL"
        })
    assert r.status_code == 200


def test_planner_interview(client):
    mock_resp = json.dumps({
        "phase": "interview",
        "questions": ["What is the scope?", "What is the deadline?"],
        "objective_understood": "Migrate a monolith to microservices"
    })
    with patch("features.prometheus_planner.client") as mock_client:
        mock_client.messages.create.return_value = _make_mock_message(mock_resp)
        r = client.post("/planner/interview", headers=HEADERS, json={
            "objective": "Migrate a monolith to microservices"
        })
    assert r.status_code == 200


# ── Init Deep ─────────────────────────────────────────────────────────────────

def test_init_deep_dry_run(client, tmp_path):
    r = client.post("/agent/init-deep", headers=HEADERS, json={
        "project_path": str(tmp_path), "overwrite": False, "max_depth": 1, "dry_run": True
    })
    assert r.status_code == 200
    data = r.json()
    assert "run_id" in data
    assert data["status"] == "running"
