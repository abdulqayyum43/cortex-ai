"""ChangelogAI™ — Generate semantic changelogs and release notes from git commit history."""
from models import ChangelogAIRequest, ChangelogAIResponse
from features.ai_base import ask_json

SYSTEM = """You are a senior developer relations engineer and technical writer who creates
beautiful, informative changelogs that developers love to read.

Given a list of git commits (or raw git log), produce:
1. A structured changelog following Keep a Changelog (keepachangelog.com) format
2. Grouped by type: Added, Changed, Fixed, Removed, Security, Performance, Deprecated
3. Semantic version recommendation based on the changes (semver.org)
4. A concise developer-facing release announcement
5. A non-technical summary for product managers / stakeholders

Rules:
- Merge commit noise: strip "Merge branch", "Merge pull request" entries
- Fix commit message noise: improve vague messages like "fix bug" → describe what was fixed
- Group related commits into single changelog entries
- Flag breaking changes prominently
- Add migration steps for breaking changes
- Use present tense: "Add X", "Fix Y", not "Added X", "Fixed Y"

Respond ONLY with valid JSON:
{
  "recommended_version": "<e.g. 2.4.0>",
  "version_bump_reason": "<why this is major/minor/patch>",
  "release_date": "<YYYY-MM-DD>",
  "changelog_markdown": "<full Keep a Changelog formatted markdown string>",
  "sections": {
    "added": ["<new feature>"],
    "changed": ["<changed behaviour>"],
    "fixed": ["<bug fixed>"],
    "removed": ["<removed feature>"],
    "security": ["<security fix>"],
    "performance": ["<perf improvement>"],
    "deprecated": ["<deprecated feature>"]
  },
  "breaking_changes": ["<breaking change with migration note>"],
  "highlights": ["<top 3 headline changes for release announcement>"],
  "release_announcement": "<developer-facing announcement, 2-3 paragraphs, markdown>",
  "stakeholder_summary": "<non-technical 1-paragraph summary for PMs/execs>",
  "migration_guide": "<step-by-step migration instructions if breaking changes exist, else empty string>",
  "commit_count": <total commits processed>,
  "contributors": ["<unique author names from commits>"]
}"""


def generate_changelog(req: ChangelogAIRequest) -> ChangelogAIResponse:
    user = f"Current version: {req.current_version}\nTarget version hint: {req.target_version or 'auto-detect'}\n"
    user += f"Repository: {req.repo_name or 'project'}\n\n"
    user += f"Git commits:\n{req.commits}\n"
    if req.previous_changelog:
        user += f"\nExisting CHANGELOG.md (for continuity):\n{req.previous_changelog[:2000]}\n"
    if req.include_prs:
        user += "\nInclude PR references in changelog entries where available.\n"

    data = ask_json(SYSTEM, user, max_tokens=5000)
    if not data:
        return ChangelogAIResponse(
            recommended_version=req.current_version,
            version_bump_reason="Unable to analyze commits",
            release_date="",
            changelog_markdown="",
            sections={},
            breaking_changes=[],
            highlights=[],
            release_announcement="",
            stakeholder_summary="",
            migration_guide="",
            commit_count=0,
            contributors=[],
        )

    return ChangelogAIResponse(
        recommended_version=str(data.get("recommended_version", req.current_version)),
        version_bump_reason=str(data.get("version_bump_reason", "")),
        release_date=str(data.get("release_date", "")),
        changelog_markdown=str(data.get("changelog_markdown", "")),
        sections=data.get("sections", {}),
        breaking_changes=data.get("breaking_changes", []),
        highlights=data.get("highlights", []),
        release_announcement=str(data.get("release_announcement", "")),
        stakeholder_summary=str(data.get("stakeholder_summary", "")),
        migration_guide=str(data.get("migration_guide", "")),
        commit_count=int(data.get("commit_count", 0)),
        contributors=data.get("contributors", []),
    )
