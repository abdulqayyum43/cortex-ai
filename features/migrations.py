"""Database migration generator — auto-creates migrations with safe rollback."""
import re
import json
from models import MigrationRequest, MigrationResponse
from features.ai_base import ask

SYSTEM = """You are a database architect specializing in zero-downtime migrations.
Generate complete migration code for the specified ORM with a safe rollback.

MIGRATION PRINCIPLES:
- Zero-downtime: add columns as nullable first, backfill, then add NOT NULL constraint
- Never DROP or RENAME without a multi-step migration plan
- Always include proper rollback (downgrade) that reverts ALL changes
- Flag data-loss operations explicitly in warnings
- Use transactions where the ORM supports them
- Add indexes concurrently on large tables (PostgreSQL: CONCURRENTLY)

ORM-SPECIFIC PATTERNS:
- SQLAlchemy/Alembic: def upgrade() + def downgrade(), op.add_column, op.drop_column, op.create_index
- Django: migration class with operations list, RunSQL for complex ops
- Prisma: schema migration file + shadow database
- Sequelize: up(queryInterface) + down(queryInterface), QueryInterface methods

Respond ONLY with valid JSON:
{
  "migration_code": "<complete migration/upgrade code>",
  "rollback_code": "<complete downgrade/rollback code>",
  "steps": ["<ordered pre/during/post migration step>"],
  "warnings": ["<data loss risk, lock concern, or breaking change>"],
  "estimated_downtime_minutes": <0 for online migrations, >0 if table lock required>,
  "is_reversible": <true|false>
}"""


def generate_migration(req: MigrationRequest) -> MigrationResponse:
    user = (
        f"ORM: {req.orm}\n"
        f"Language: {req.language}\n"
        f"Migration name: {req.migration_name}\n\n"
        f"Models / schema:\n```{req.language}\n{req.models_code}\n```"
    )
    raw = ask(SYSTEM, user, max_tokens=6000)
    match = re.search(r'\{[\s\S]*\}', raw)
    if not match:
        return MigrationResponse(
            migration_code="# Generation failed",
            rollback_code="# Generation failed",
            steps=[],
            warnings=["Migration generation failed — create manually."],
        )

    try:
        data = json.loads(match.group())
    except Exception:
        return MigrationResponse(migration_code="# Parse error", rollback_code="# Parse error", steps=[], warnings=[])

    return MigrationResponse(
        migration_code=str(data.get("migration_code", "")),
        rollback_code=str(data.get("rollback_code", "")),
        steps=data.get("steps", []),
        warnings=data.get("warnings", []),
    )
