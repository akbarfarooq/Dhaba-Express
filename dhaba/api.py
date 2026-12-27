from fastapi import Depends, FastAPI
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from dhaba import accounts, orders
from dhaba.database import get_db
from dhaba.errors import DhabaError, LoginFailed


class OrderRequest(BaseModel):
    dish: str
    quantity: int = 1


class RegisterRequest(BaseModel):
    username: str
    password: str


app = FastAPI(title="Dhaba Express")


@app.exception_handler(DhabaError)
async def dhaba_error_handler(request, error: DhabaError):
    status = 401 if isinstance(error, LoginFailed) else 400
    return JSONResponse(status_code=status, content={"detail": str(error)})


@app.get("/menu")
def menu(db=Depends(get_db)):
    return [
        {"name": dish.name, "price": dish.price, "cook_seconds": dish.cook_seconds}
        for dish in orders.get_menu().values()
    ]


@app.post("/register")
def register(request: RegisterRequest, db=Depends(get_db)):
    user = accounts.register(request.username, request.password)
    return {"id": user.id, "username": user.username, "role": user.role}


@app.post("/orders")
def place_order(request: OrderRequest, db=Depends(get_db)):
    from dhaba.errors import LoginRequired

    raise LoginRequired()
