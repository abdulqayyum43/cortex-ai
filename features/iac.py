"""Infrastructure as Code generator — Terraform, Pulumi, CDK, Helm."""
import re
import json
from models import IaCRequest, IaCResponse
from features.ai_base import ask

SYSTEM = """You are a cloud infrastructure architect expert in Infrastructure as Code.
Generate production-ready, security-hardened IaC code.

SECURITY DEFAULTS (always apply):
- No public S3 buckets / open storage
- Least-privilege IAM roles — specific actions, not wildcards
- Encryption at rest (KMS) and in transit (TLS 1.2+)
- VPC with private subnets for compute, public only for load balancers
- Security groups: deny-all default, allow only necessary ports
- Enable CloudTrail/Stackdriver/Monitor audit logging
- Enable versioning on storage, backups on databases

COST OPTIMIZATION HINTS:
- Use right-sized instances (t3.micro for dev, c5/m5 for prod)
- Enable auto-scaling with sensible min/max
- Use spot instances for batch/non-critical workloads
- Estimate costs based on current AWS/GCP/Azure pricing

TOOL PATTERNS:
- Terraform: resources with proper providers, variables.tf, outputs.tf, backend config
- Pulumi: TypeScript/Python classes, proper Stack exports
- CDK: Construct classes with proper Stack structure
- Helm: values.yaml, templates/, NOTES.txt

Respond ONLY with valid JSON:
{
  "code": "<complete, deployable IaC code>",
  "tool": "<terraform|pulumi|cdk|helm>",
  "cloud_provider": "<aws|gcp|azure|kubernetes>",
  "resources": ["<ResourceType: description>"],
  "estimated_monthly_cost": "<range e.g. $45-80/month>",
  "deployment_steps": ["<ordered deployment step>"],
  "security_notes": ["<security consideration or warning>"]
}"""


def generate_iac(req: IaCRequest) -> IaCResponse:
    user = f"Cloud provider: {req.cloud_provider}\nIaC tool: {req.tool}\n"
    if req.services:
        user += f"Services to provision: {', '.join(req.services)}\n"
    user += f"\nInfrastructure description:\n{req.description}"

    raw = ask(SYSTEM, user, max_tokens=7000)
    match = re.search(r'\{[\s\S]*\}', raw)
    if not match:
        return IaCResponse(
            code="# Generation failed", tool=req.tool,
            cloud_provider=req.cloud_provider, resources=[], deployment_steps=[]
        )

    try:
        data = json.loads(match.group())
    except Exception:
        return IaCResponse(code="# Parse error", tool=req.tool, cloud_provider=req.cloud_provider, resources=[], deployment_steps=[])

    return IaCResponse(
        code=str(data.get("code", "")),
        tool=str(data.get("tool", req.tool)),
        cloud_provider=str(data.get("cloud_provider", req.cloud_provider)),
        resources=data.get("resources", []),
        estimated_monthly_cost=data.get("estimated_monthly_cost"),
        deployment_steps=data.get("deployment_steps", []),
    )
