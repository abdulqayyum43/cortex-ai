"""LoadForge™ — Generate production load test scripts for k6, Locust, and Artillery."""
from models import LoadForgeRequest, LoadForgeResponse
from features.ai_base import ask_json

SYSTEM = """You are a performance engineering expert who writes production load test scripts.
You know k6, Locust (Python), Artillery, JMeter, and wrk deeply.

Generate complete, runnable load test scripts that:
- Model realistic user journeys, not just single endpoint hits
- Include think time / sleep between requests (realistic pacing)
- Handle authentication flows (login → token → authenticated requests)
- Parameterize with test data (CSV or inline data arrays)
- Assert response status, body content, and latency thresholds
- Ramp up gradually (avoid thundering herd)
- Report meaningful custom metrics
- Handle errors gracefully without aborting the test
- Include baseline, load, stress, and spike scenario configs

k6 specifics: ES6 modules, import { check, sleep } from 'k6'; export const options = { stages: [...] }
Locust specifics: class-based tasks, @task decorator, wait_time = between(1, 3)
Artillery specifics: YAML config with phases: warm-up, ramp-up, sustained load

Respond ONLY with valid JSON:
{
  "framework": "<k6|locust|artillery>",
  "script": "<complete runnable script content — use \\n for newlines>",
  "config": "<separate config file content if needed (e.g. k6 options, artillery YAML)>",
  "test_data_csv": "<sample CSV test data file content if parameterization is needed>",
  "scenarios": [
    {
      "name": "<scenario name>",
      "description": "<what this scenario tests>",
      "vus_or_users": <number>,
      "duration": "<e.g. 5m>",
      "ramp_up": "<e.g. 2m>",
      "target_rps": <requests per second>,
      "type": "<baseline|load|stress|spike|soak>"
    }
  ],
  "thresholds": [
    {"metric": "<e.g. http_req_duration>", "condition": "<p(95)<500>", "description": "<95th percentile under 500ms>"}
  ],
  "run_commands": ["<exact command to run each scenario>"],
  "ci_snippet": "<GitHub Actions / GitLab CI job snippet to run load tests>",
  "analysis_tips": ["<how to interpret the results>"],
  "baseline_expectations": {
    "p50_ms": <number>,
    "p95_ms": <number>,
    "p99_ms": <number>,
    "error_rate_max_percent": <number>
  },
  "endpoints_covered": ["<endpoint and method>"],
  "estimated_test_duration_minutes": <number>
}"""


def forge_load_test(req: LoadForgeRequest) -> LoadForgeResponse:
    user = f"Framework: {req.framework}\n"
    user += f"Target base URL: {req.base_url}\n"
    user += f"Load profile: {req.load_profile}\n"
    user += f"Virtual users / concurrent users: {req.vus}\n"
    user += f"Test duration: {req.duration}\n\n"

    if req.endpoints:
        user += "Endpoints to test:\n"
        for ep in req.endpoints:
            user += f"  {ep.get('method','GET')} {ep.get('path','')} — {ep.get('description','')}\n"
            if ep.get('body'):
                user += f"    Body: {ep['body']}\n"
            if ep.get('headers'):
                user += f"    Headers: {ep['headers']}\n"

    if req.auth_flow:
        user += f"\nAuthentication flow: {req.auth_flow}\n"
    if req.test_data:
        user += f"\nTest data / parameters: {req.test_data}\n"
    if req.sla_requirements:
        user += f"\nSLA requirements: {req.sla_requirements}\n"

    data = ask_json(SYSTEM, user, max_tokens=6000)
    if not data:
        return LoadForgeResponse(
            framework=req.framework,
            script=f"# Unable to generate {req.framework} load test script",
            config="",
            test_data_csv="",
            scenarios=[],
            thresholds=[],
            run_commands=[],
            ci_snippet="",
            analysis_tips=[],
            baseline_expectations={},
            endpoints_covered=[],
            estimated_test_duration_minutes=0,
        )

    return LoadForgeResponse(
        framework=str(data.get("framework", req.framework)),
        script=str(data.get("script", "")),
        config=str(data.get("config", "")),
        test_data_csv=str(data.get("test_data_csv", "")),
        scenarios=data.get("scenarios", []),
        thresholds=data.get("thresholds", []),
        run_commands=data.get("run_commands", []),
        ci_snippet=str(data.get("ci_snippet", "")),
        analysis_tips=data.get("analysis_tips", []),
        baseline_expectations=data.get("baseline_expectations", {}),
        endpoints_covered=data.get("endpoints_covered", []),
        estimated_test_duration_minutes=int(data.get("estimated_test_duration_minutes", 0)),
    )
