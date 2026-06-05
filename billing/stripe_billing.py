"""Stripe billing — Free/Pro/Team/Enterprise subscription management."""
from typing import Optional
import stripe
from config import settings

stripe.api_key = settings.stripe_secret_key

PLANS = {
    "starter":    {"name": "Cortex AI", "price_monthly": 10,  "price_annual": 96},
    # Legacy aliases
    "pro":        {"name": "Cortex AI", "price_monthly": 10,  "price_annual": 96},
    "team":       {"name": "Cortex AI", "price_monthly": 10,  "price_annual": 96},
    "enterprise": {"name": "Cortex AI", "price_monthly": 10,  "price_annual": 96},
}

PRICE_IDS = {
    "starter":    settings.stripe_pro_price_id,
    "pro":        settings.stripe_pro_price_id,
    "team":       settings.stripe_team_price_id,
    "enterprise": settings.stripe_enterprise_price_id,
}


def create_checkout_session(
    plan: str,
    billing_period: str = "monthly",
    success_url: Optional[str] = None,
    cancel_url: Optional[str] = None,
) -> dict:
    if not settings.stripe_secret_key:
        return {"error": "Stripe not configured. Set STRIPE_SECRET_KEY in .env"}

    price_id = PRICE_IDS.get(plan)
    if not price_id:
        return {"error": f"Unknown plan: {plan}"}

    success = success_url or f"{settings.public_url}/billing/success?plan={plan}"
    cancel = cancel_url or f"{settings.public_url}/billing/cancel"

    session = stripe.checkout.Session.create(
        payment_method_types=["card"],
        line_items=[{"price": price_id, "quantity": 1}],
        mode="subscription",
        success_url=success + "&session_id={CHECKOUT_SESSION_ID}",
        cancel_url=cancel,
        metadata={"plan": plan, "billing_period": billing_period},
    )
    return {"checkout_url": session.url, "session_id": session.id}


def verify_webhook(payload: bytes, sig_header: str) -> Optional[dict]:
    if not settings.stripe_webhook_secret:
        return None
    try:
        event = stripe.Webhook.construct_event(payload, sig_header, settings.stripe_webhook_secret)
        return event
    except Exception:
        return None


def get_plan_from_event(event: dict) -> Optional[str]:
    obj = event.get("data", {}).get("object", {})
    metadata = obj.get("metadata", {})
    return metadata.get("plan")
