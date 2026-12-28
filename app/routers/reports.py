from collections import Counter

from fastapi import APIRouter
from sqlalchemy.orm import selectinload
from sqlmodel import select

from app.database import SessionDep
from app.models import Order
from app.schemas import SalesReport
from app.security import StaffUser

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/sales")
def sales_report(staff: StaffUser, session: SessionDep) -> SalesReport:
    orders = session.exec(select(Order).options(selectinload(Order.items))).all()
    sold = Counter()
    revenue = 0
    for order in orders:
        if order.status == "delivered":
            revenue += order.total
            for item in order.items:
                sold[item.dish_name] += item.quantity
    best_seller = min(sold, key=lambda dish: (-sold[dish], dish), default=None)
    return SalesReport(
        orders=len(orders), by_status=dict(Counter(order.status for order in orders)),
        revenue=revenue, best_seller=best_seller,
    )
