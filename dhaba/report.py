"""Turn all orders into one summary."""
import json
from collections import Counter
from collections.abc import Iterable

from dhaba.models import Order


def build_report(orders: Iterable[Order]) -> dict:
    order_list = list(orders)
    by_status = Counter(order.status for order in order_list)
    delivered = [order for order in order_list if order.status == "delivered"]
    dishes = Counter(order.dish for order in delivered)

    return {
        "orders": len(order_list),
        "by_status": dict(by_status),
        "revenue": sum(order.total for order in delivered),
        "best_seller": dishes.most_common(1)[0][0] if dishes else None,
    }


def save_report(report: dict, path: str = "report.json") -> None:
    with open(path, "w", encoding="utf-8") as report_file:
        json.dump(report, report_file, ensure_ascii=False, indent=2)
