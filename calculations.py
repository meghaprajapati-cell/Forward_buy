from typing import Iterable, Optional


def annual_sales_120(monthly_aug_nov: Iterable[float]) -> float:
    return sum(monthly_aug_nov) * 3.0


def annual_sales_since_launch(monthly_apr_nov: Iterable[float]) -> float:
    return sum(monthly_apr_nov) * 12.0 / 8.0


def waiting_time_months(on_hand: float, annual_rate: float, monthly_sales: float,
                        floor_days: float) -> float:
    if monthly_sales <= 0:
        return 0.0
    return max(0.0, (on_hand - annual_rate * floor_days / 365.0) / monthly_sales)


def carrying_cost(spend: float, annual_rate: float, on_hand: float,
                  cost_of_capital: float, floor_days: float,
                  max_average_months: float) -> float:
    if spend == 0:
        return 0.0
    if annual_rate <= 0:
        return spend * cost_of_capital * 3.0
    monthly_sales = annual_rate / 12.0
    waiting = waiting_time_months(on_hand, annual_rate, monthly_sales, floor_days)
    selling = spend / monthly_sales
    average_months = min(max_average_months, waiting + selling / 2.0)
    return spend * cost_of_capital * average_months / 12.0


def still_on_hand_after_days(trucks: int, cost_per_truck: float,
                             on_hand: float, annual_rate: float,
                             cost_of_capital: float, floor_days: float,
                             write_off_days: float, item_level_picking: bool,
                             item_level_zero_truck_limit: int) -> float:
    spend = trucks * cost_per_truck
    if spend == 0:
        return 0.0
    if annual_rate <= 0:
        return spend
    monthly_sales = annual_rate / 12.0
    waiting = waiting_time_months(on_hand, annual_rate, monthly_sales, floor_days)
    selling = spend / monthly_sales
    horizon_months = write_off_months(write_off_days)
    if item_level_picking and trucks <= item_level_zero_truck_limit:
        return 0.0
    if waiting >= horizon_months:
        return spend
    if waiting + selling > horizon_months:
        return spend * (1.0 - (horizon_months - waiting) / selling)
    return 0.0


def approver(spend: float, vp_limit: float, coo_limit: float) -> str:
    if spend > coo_limit:
        return "COO"
    if spend >= vp_limit:
        return "CSCO / CPO"
    return "VP"


def doh(on_hand: float, annual_rate: float) -> Optional[float]:
    if annual_rate <= 0:
        return None
    return on_hand / (annual_rate / 365.0)


def calculate_line(line: dict, trucks: int, settings: dict) -> dict:
    annual_rate = decision_annual_rate(line, settings)
    monthly_sales = annual_rate / 12.0
    spend = trucks * line["cost_per_truck"]
    carrying = carrying_cost(
        spend, annual_rate, line["on_hand"], settings["cost_of_capital"],
        settings["floor_days"], settings["max_average_months"])
    remaining = still_on_hand_after_days(
        trucks, line["cost_per_truck"], line["on_hand"], annual_rate,
        settings["cost_of_capital"], settings["floor_days"],
        settings["write_off_days"], line.get("item_level_picking", False),
        settings["item_level_zero_truck_limit"])
    savings = spend * settings["savings_rate"]
    return {
        "spend": spend,
        "carrying_cost": carrying,
        "still_on_hand": remaining,
        "savings": savings,
        "net_benefit": savings - carrying,
        "approver": approver(spend, settings["vp_limit"], settings["coo_limit"]),
    }


def calculate_option(lines: list, trucks_by_line: dict, settings: dict) -> dict:
    details = []
    for line in lines:
        trucks = int(trucks_by_line.get(line["name"], 0))
        detail = calculate_line(line, trucks, settings)
        detail["line"] = line["name"]
        detail["trucks"] = trucks
        details.append(detail)
    spend = sum(item["spend"] for item in details)
    return {
        "spend": spend,
        "carrying_cost": sum(item["carrying_cost"] for item in details),
        "still_on_hand": sum(item["still_on_hand"] for item in details),
        "savings": sum(item["savings"] for item in details),
        "net_benefit": sum(item["net_benefit"] for item in details),
        "approver": approver(spend, settings["vp_limit"], settings["coo_limit"]),
        "details": details,
    }


def line_detail(line: dict, recommended_trucks: int, settings: dict) -> dict:
    annual = decision_annual_rate(line, settings)
    monthly = annual / 12.0 if annual > 0 else 0.0
    waiting = waiting_time_months(line["on_hand"], annual, monthly, settings["floor_days"])
    spend = recommended_trucks * line["cost_per_truck"]

    months = None
    if recommended_trucks == 0:
        months = "-"
    elif annual <= 0:
        months = "n/a"
    else:
        months = waiting + spend / monthly

    if line.get("item_level_picking"):
        accessory_months = []
        for item in line.get("items", []):
            item_monthly = item["annual_120"] / 12.0
            if item["add"] > 0 and item_monthly > 0:
                accessory_months.append((item["on_hand"] + item["add"]) / item_monthly)
        months = max(accessory_months) if accessory_months else "-"

    bases = {
        "ttm": line["ttm"],
        "120": annual,
        "f12m": line["f12m"],
    }
    before = {name: doh(line["on_hand"], rate) for name, rate in bases.items()}
    after = {name: doh(line["on_hand"] + spend, rate) for name, rate in bases.items()}
    return {"before": before, "after": after, "months": months}


def decision_annual_rate(line: dict, settings: dict) -> float:
    basis = settings.get("preferred_basis", "Last 120 days")
    if basis == "Trailing 12 months":
        return float(line.get("ttm", 0))
    if basis == "Next 12-month forecast":
        return float(line.get("f12m", 0))
    return float(line.get("annual_120", 0))


def write_off_months(write_off_days: float) -> float:
    return write_off_days / 365.0 * 12.0
