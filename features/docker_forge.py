"""DockerForge™ — Generate production-grade Dockerfile + docker-compose.yml from tech stack."""
from models import DockerForgeRequest, DockerForgeResponse
from features.ai_base import ask_json

SYSTEM = """You are a Docker and Kubernetes infrastructure expert who writes production-grade container configurations.

Generate optimized, security-hardened Dockerfile(s) and docker-compose.yml that follow best practices:

Dockerfile best practices:
- Multi-stage builds (builder + runtime stages) for minimal image size
- Non-root user (USER directive, uid 1001)
- Layer caching optimisation (copy deps files first, then source)
- .dockerignore hints
- Health checks (HEALTHCHECK CMD)
- No secrets in layers (use build args only for non-secret build config)
- Pin base image tags (not :latest)
- Use distroless or alpine where possible
- WORKDIR, proper COPY, minimal RUN chains with && to reduce layers

docker-compose.yml best practices:
- version "3.9"
- Named volumes (not bind mounts for data)
- Network isolation (custom bridge networks, not default)
- Environment variables via .env file
- Health check dependencies (depends_on: condition: service_healthy)
- Resource limits (deploy.resources)
- Restart policies
- Separate profiles for dev vs prod

Respond ONLY with valid JSON:
{
  "dockerfile": "<complete Dockerfile content as string — use \\n for newlines>",
  "dockerfile_multistage": "<multi-stage Dockerfile if applicable, else same as dockerfile>",
  "dockercompose": "<complete docker-compose.yml content as string>",
  "dockercompose_prod": "<production-hardened compose with secrets, limits, logging>",
  "dockerignore": "<recommended .dockerignore content>",
  "env_template": "<.env.example template with all required variables>",
  "build_commands": ["<docker build commands to run>"],
  "run_commands": ["<docker run / docker-compose commands>"],
  "image_size_estimate": "<estimated final image size e.g. ~180MB>",
  "services": [
    {"name": "<service>", "image": "<base image>", "port": "<exposed port>", "purpose": "<what it does>"}
  ],
  "security_notes": ["<security consideration>"],
  "optimisation_tips": ["<further optimisation possible>"],
  "ci_integration": "<snippet for building in GitHub Actions / GitLab CI>"
}"""


def forge_docker(req: DockerForgeRequest) -> DockerForgeResponse:
    user = f"Application: {req.app_name}\n"
    user += f"Tech stack: {req.tech_stack}\n"
    user += f"Language/Runtime: {req.language} {req.runtime_version or ''}\n"
    user += f"Services needed: {', '.join(req.services)}\n"
    user += f"Environment: {req.environment}\n"
    if req.port:
        user += f"Application port: {req.port}\n"
    if req.requirements_content:
        user += f"\nDependencies file:\n```\n{req.requirements_content}\n```\n"
    if req.existing_dockerfile:
        user += f"\nExisting Dockerfile to improve:\n```dockerfile\n{req.existing_dockerfile}\n```\n"

    data = ask_json(SYSTEM, user, max_tokens=6000)
    if not data:
        return DockerForgeResponse(
            dockerfile="# Unable to generate Dockerfile",
            dockerfile_multistage="",
            dockercompose="# Unable to generate docker-compose.yml",
            dockercompose_prod="",
            dockerignore="node_modules/\n.env\n__pycache__/\n*.pyc\n.git/",
            env_template="# Add your environment variables here",
            build_commands=[],
            run_commands=[],
            image_size_estimate="Unknown",
            services=[],
            security_notes=[],
            optimisation_tips=[],
            ci_integration="",
        )

    return DockerForgeResponse(
        dockerfile=str(data.get("dockerfile", "")),
        dockerfile_multistage=str(data.get("dockerfile_multistage", "")),
        dockercompose=str(data.get("dockercompose", "")),
        dockercompose_prod=str(data.get("dockercompose_prod", "")),
        dockerignore=str(data.get("dockerignore", "")),
        env_template=str(data.get("env_template", "")),
        build_commands=data.get("build_commands", []),
        run_commands=data.get("run_commands", []),
        image_size_estimate=str(data.get("image_size_estimate", "")),
        services=data.get("services", []),
        security_notes=data.get("security_notes", []),
        optimisation_tips=data.get("optimisation_tips", []),
        ci_integration=str(data.get("ci_integration", "")),
    )
