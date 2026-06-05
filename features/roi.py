"""ROI calculator — quantifies AI productivity savings for management reports."""
from models import ROIRequest, ROIResponse

# Plan costs per user/month (USD)
PLAN_COSTS = {"pro": 25.0, "team": 40.0, "enterprise": 199.0}


def calculate_roi(req: ROIRequest, plan: str = "pro") -> ROIResponse:
    weeks_per_month = 4.33

    # Task automation savings
    weekly_hours_task = (req.tasks_automated_per_week * req.avg_task_minutes_saved) / 60
    monthly_hours_task = weekly_hours_task * weeks_per_month

    # Bug prevention savings
    monthly_hours_bugs = req.bugs_prevented_per_month * req.avg_bug_fix_hours

    # Code review / QA time saved (estimate: 15 min per review, assume 2x tasks_automated reviews)
    monthly_hours_review = (req.tasks_automated_per_week * 2 * 15 / 60) * weeks_per_month

    total_monthly_hours = monthly_hours_task + monthly_hours_bugs + monthly_hours_review
    monthly_cost_saved = total_monthly_hours * req.avg_hourly_rate
    annual_cost_saved = monthly_cost_saved * 12

    # Plan cost
    plan_cost_per_user = PLAN_COSTS.get(plan, PLAN_COSTS["pro"])
    plan_monthly = req.team_size * plan_cost_per_user
    plan_annual = plan_monthly * 12

    net_annual = annual_cost_saved - plan_annual
    roi_pct = (net_annual / plan_annual * 100) if plan_annual > 0 else 0
    payback_months = plan_monthly / (monthly_cost_saved / 1) if monthly_cost_saved > 0 else 0

    breakdown = {
        "task_automation_hours_monthly": round(monthly_hours_task, 1),
        "bug_prevention_hours_monthly": round(monthly_hours_bugs, 1),
        "code_review_hours_monthly": round(monthly_hours_review, 1),
        "task_automation_savings_usd": round(monthly_hours_task * req.avg_hourly_rate, 2),
        "bug_prevention_savings_usd": round(monthly_hours_bugs * req.avg_hourly_rate, 2),
        "code_review_savings_usd": round(monthly_hours_review * req.avg_hourly_rate, 2),
        "plan_cost_monthly_usd": round(plan_monthly, 2),
        "net_monthly_savings_usd": round(monthly_cost_saved - plan_monthly, 2),
        "annual_net_savings_usd": round(net_annual, 2),
    }

    return ROIResponse(
        weekly_hours_saved=round(weekly_hours_task, 1),
        monthly_hours_saved=round(total_monthly_hours, 1),
        monthly_cost_saved=round(monthly_cost_saved, 2),
        annual_cost_saved=round(annual_cost_saved, 2),
        roi_percentage=round(roi_pct, 1),
        payback_period_months=round(payback_months, 2),
        breakdown=breakdown,
    )
