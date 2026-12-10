from math import expm1, log1p

from .schemas import Deal, EMI, Ownership


def analyze_deal(data: Deal, fair: float, high: float):
    difference = data.asking_price - data.estimated_price
    percent = 100 * difference / data.estimated_price
    if percent < -fair:
        verdict, tone = "Below estimated value", "green"
    elif percent <= fair:
        verdict, tone = "Fairly priced", "green"
    elif percent <= high:
        verdict, tone = "Slightly overpriced", "amber"
    else:
        verdict, tone = "Significantly overpriced", "red"
    return {"difference": difference, "absolute_difference": abs(difference), "percentage": percent,
            "verdict": verdict, "tone": tone, "fair_threshold": fair, "high_threshold": high,
            "negotiation": [round(data.estimated_price * (1 - fair / 100)), round(data.estimated_price)]}


def emi(data: EMI):
    principal = data.vehicle_price - data.down_payment
    rate = data.annual_rate / 1200
    monthly = principal / data.months if rate == 0 else principal * (rate / -expm1(-data.months * log1p(rate)))
    repayment = monthly * data.months
    balance = principal
    schedule = []
    for month in range(1, data.months + 1):
        interest = balance * rate
        paid = min(balance, monthly - interest)
        balance = max(0, balance - paid)
        schedule.append({"month": month, "principal": round(paid, 2), "interest": round(interest, 2), "balance": round(balance, 2)})
    return {"monthly": round(monthly, 2), "principal": principal, "interest": round(repayment - principal, 2),
            "repayment": round(repayment, 2), "schedule": schedule}


def ownership(data: Ownership):
    expenses = {
        "Net vehicle cost": data.purchase_price - data.resale_value,
        "Fuel": data.annual_km / data.mileage * data.fuel_cost * data.years,
        "Insurance": data.insurance * data.years,
        "Maintenance": data.maintenance * data.years,
        "Registration": data.registration,
        "Other": data.other_expenses,
    }
    total = sum(expenses.values())
    return {"total": round(total, 2), "annual": round(total / data.years, 2),
            "monthly": round(total / (12 * data.years), 2), "expenses": expenses}
