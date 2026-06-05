"""Metadata X-Ray™ — Hidden Data & Privacy Leak Scanner.

Analyzes files, documents, images, and code for hidden metadata that could
expose private information without the user realizing it. Before you share
a document or photo, X-Ray it for invisible data.

UNIQUE: The only tool that teaches everyday users about metadata risks in plain
English, with platform-specific stripping guides (WhatsApp, email, Shopee, etc.)
and a "safe to share" verdict per platform.
"""
from features.ai_base import ask_json
from models import MetadataXRayRequest, MetadataXRayResponse

SYSTEM = """You are a digital forensics expert specializing in metadata analysis and
privacy-preserving file handling. You analyze files, documents, images, and code
to identify hidden metadata that could expose private information.

METADATA TYPES TO ANALYZE:

IMAGE METADATA (EXIF):
- GPS coordinates (exact home/location)
- Device model and serial number
- Camera settings, lens info
- Date/time stamps (reveals daily routines)
- Software used (reveals OS, editing apps)
- Thumbnail images (can differ from main image after editing)
- Copyright/creator info

DOCUMENT METADATA (Office, PDF, etc.):
- Author name (real name from OS account)
- Company/organization name
- Last modified by (reveals multiple editors)
- Creation date and edit history
- Revision count
- Total editing time
- Printer name (reveals workplace)
- Template path (can reveal internal file structure)
- Hidden text, comments, tracked changes
- Embedded fonts with organization info
- Digital signatures

CODE / SCRIPT METADATA:
- Author comments with names/emails
- Internal server paths
- API keys or tokens in comments
- Database credentials in configs
- Internal hostnames and IPs
- Debug information

COMMUNICATION METADATA:
- Email headers (IP address, mail server, client)
- Message timestamps (timezone inference)
- Read receipts timing
- Attachment creation dates

PLATFORM-SPECIFIC RISKS:
- Which platforms strip metadata (WhatsApp does for images, email clients don't)
- Which platforms preserve metadata (raw email attachments, direct file sharing)
- LinkedIn / Facebook / Shopee product photo risks

Respond ONLY with valid JSON:
{
  "privacy_risk": "<critical|high|medium|low|safe>",
  "safe_to_share_score": <0-100>,
  "metadata_found": [
    {
      "field": "<metadata field name>",
      "value": "<detected or inferred value>",
      "category": "<location|identity|device|temporal|organizational|financial|behavioral>",
      "exposure_risk": "<what this reveals about you>",
      "severity": "<critical|high|medium|low>",
      "who_can_see_this": ["<anyone|recipients only|platform|forensic analyst>"]
    }
  ],
  "inferred_information": [
    {
      "inference": "<what can be inferred by combining multiple metadata fields>",
      "confidence": "<high|medium|low>",
      "danger": "<what harm this could enable>"
    }
  ],
  "platform_safety": {
    "whatsapp": {"safe": true/false, "notes": "<what WhatsApp strips vs keeps>"},
    "email_attachment": {"safe": true/false, "notes": "<risk level>"},
    "facebook": {"safe": true/false, "notes": "<what FB strips>"},
    "linkedin": {"safe": true/false, "notes": "<risk level>"},
    "shopee_lazada": {"safe": true/false, "notes": "<product photo risks>"},
    "direct_download": {"safe": true/false, "notes": "<highest risk scenario>"}
  },
  "stripping_guide": [
    {
      "platform": "<Windows|Mac|iPhone|Android|Online tool>",
      "steps": ["<step 1>", "<step 2>"],
      "tool": "<recommended free tool>",
      "removes": ["<what metadata this removes>"]
    }
  ],
  "forensic_reconstruction": "<what a forensic analyst or stalker could reconstruct from this metadata alone>",
  "immediate_action": "<most urgent thing to do before sharing>",
  "clean_version_checklist": ["<item to verify before sharing>"]
}"""


def analyze_metadata(req: MetadataXRayRequest) -> MetadataXRayResponse:
    user = f"""Perform a metadata X-Ray on this file/content:

File Type: {req.file_type}
Platform Planning to Share On: {req.share_platform or 'Not specified'}
Description/Context: {req.description or 'None provided'}

--- CONTENT / FILE INFO ---
{req.content}
--- END ---

Identify all metadata risks. Be specific about what each piece of metadata reveals
and give clear stripping instructions for non-technical users.
Assume the user wants to share this safely and needs to know exactly what to do."""

    data = ask_json(SYSTEM, user, max_tokens=2500)

    if not data:
        return MetadataXRayResponse(
            privacy_risk="medium",
            safe_to_share_score=50,
            metadata_found=[],
            inferred_information=[],
            platform_safety={},
            stripping_guide=[],
            forensic_reconstruction="Analysis failed.",
            immediate_action="Do not share until analysis is complete.",
            clean_version_checklist=[],
        )

    return MetadataXRayResponse(
        privacy_risk=data.get("privacy_risk", "medium"),
        safe_to_share_score=int(data.get("safe_to_share_score", 50)),
        metadata_found=data.get("metadata_found", []),
        inferred_information=data.get("inferred_information", []),
        platform_safety=data.get("platform_safety", {}),
        stripping_guide=data.get("stripping_guide", []),
        forensic_reconstruction=data.get("forensic_reconstruction", ""),
        immediate_action=data.get("immediate_action", ""),
        clean_version_checklist=data.get("clean_version_checklist", []),
    )
