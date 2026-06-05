"""ToyyibPay billing — Malaysian payment gateway integration."""
import httpx
from typing import Optional
from config import settings

TOYYIBPAY_BASE = "https://toyyibpay.com/index.php/api"

PLANS = {
    "starter":    {"name": "Cortex AI",            "amount": 4900},    # RM 49/month — full access
    # Legacy aliases kept for backward compat
    "pro":        {"name": "Cortex AI",            "amount": 4900},
    "team":       {"name": "Cortex AI",            "amount": 4900},
    "enterprise": {"name": "Cortex AI",            "amount": 4900},
}


def create_bill(
    plan: str,
    customer_name: str,
    customer_email: str,
    customer_phone: str = "0123456789",
) -> dict:
    if not settings.toyyibpay_secret_key or not settings.toyyibpay_category_code:
        return {"error": "ToyyibPay not configured. Set TOYYIBPAY_SECRET_KEY and TOYYIBPAY_CATEGORY_CODE in .env"}

    plan_info = PLANS.get(plan)
    if not plan_info:
        return {"error": f"Unknown plan: {plan}"}

    payload = {
        "userSecretKey": settings.toyyibpay_secret_key,
        "categoryCode": settings.toyyibpay_category_code,
        "billName": plan_info["name"],
        "billDescription": f"Cortex AI {plan.title()} Plan - Monthly Subscription",
        "billPriceSetting": 1,
        "billPayorInfo": 1,
        "billAmount": plan_info["amount"],
        "billReturnUrl": f"{settings.public_url}/billing/toyyibpay/success",
        "billCallbackUrl": f"{settings.public_url}/billing/toyyibpay/callback",
        "billExternalReferenceNo": f"cortex-{plan}-{customer_email}",
        "billTo": customer_name,
        "billEmail": customer_email,
        "billPhone": customer_phone,
        "billPaymentChannel": 0,
    }

    try:
        resp = httpx.post(f"{TOYYIBPAY_BASE}/createBill", data=payload, timeout=30)
        result = resp.json()
        if result and isinstance(result, list) and result[0].get("BillCode"):
            bill_code = result[0]["BillCode"]
            return {
                "bill_code": bill_code,
                "payment_url": f"https://toyyibpay.com/{bill_code}",
                "plan": plan,
                "amount_myr": plan_info["amount"] / 100,
            }
        return {"error": "Failed to create bill", "details": result}
    except Exception as e:
        return {"error": str(e)}


def verify_callback(bill_code: str, order_id: str, status: str, reason: str = "") -> dict:
    return {
        "bill_code": bill_code,
        "order_id": order_id,
        "status": "paid" if status == "1" else "failed",
        "reason": reason,
    }
