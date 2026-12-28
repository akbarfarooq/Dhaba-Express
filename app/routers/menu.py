from io import BytesIO
from typing import Annotated

from fastapi import APIRouter, File, HTTPException, Path, Query, Response, UploadFile
from PIL import Image, UnidentifiedImageError
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app.database import SessionDep
from app.models import Dish, DishPhoto
from app.schemas import DishCreate, DishPatch, DishPublic, DishStaff, MenuFilter
from app.security import StaffUser

router = APIRouter(prefix="/menu", tags=["menu"])
DishId = Annotated[int, Path(ge=1)]
PHOTO_LIMIT = 2 * 1024 * 1024
PHOTO_TYPES = {"JPEG": "image/jpeg", "PNG": "image/png", "WEBP": "image/webp"}


def public_menu(session: Session, filters: MenuFilter) -> list[DishPublic]:
    query = select(Dish).where(Dish.available.is_(True))
    if filters.max_price is not None:
        query = query.where(Dish.price <= filters.max_price)
    if filters.spicy is not None:
        query = query.where(Dish.spicy == filters.spicy)
    if filters.search:
        query = query.where(Dish.name.icontains(filters.search, autoescape=True))
    return [DishPublic.model_validate(dish) for dish in session.exec(query.order_by(Dish.name))]


def find_dish(session: Session, dish_id: int, public: bool = False) -> Dish:
    dish = session.get(Dish, dish_id)
    if dish is None or (public and not dish.available):
        raise HTTPException(404, "Dish not found")
    return dish


def save_dish(session: Session, dish: Dish) -> DishStaff:
    session.add(dish)
    try:
        session.commit()
    except IntegrityError as error:
        raise HTTPException(409, "Dish name already taken") from error
    return DishStaff.model_validate(dish)


@router.get("")
def read_menu(filters: Annotated[MenuFilter, Query()], session: SessionDep) -> list[DishPublic]:
    return public_menu(session, filters)


@router.get("/manage")
def manage_menu(staff: StaffUser, session: SessionDep) -> list[DishStaff]:
    return [DishStaff.model_validate(dish) for dish in session.exec(select(Dish).order_by(Dish.name))]


@router.get("/{dish_id}")
def read_dish(dish_id: DishId, session: SessionDep) -> DishPublic:
    return DishPublic.model_validate(find_dish(session, dish_id, public=True))


@router.post("", status_code=201)
def create_dish(body: DishCreate, staff: StaffUser, session: SessionDep) -> DishStaff:
    return save_dish(session, Dish(**body.model_dump()))


@router.patch("/{dish_id}")
def change_dish(dish_id: DishId, body: DishPatch, staff: StaffUser, session: SessionDep) -> DishStaff:
    dish = find_dish(session, dish_id)
    changes = body.model_dump(exclude_unset=True)
    if any(value is None for value in changes.values()):
        raise HTTPException(422, "Dish fields cannot be null")
    dish.sqlmodel_update(changes)
    return save_dish(session, dish)


@router.put("/{dish_id}/photo", status_code=204)
def upload_photo(dish_id: DishId, photo: Annotated[UploadFile, File()], staff: StaffUser, session: SessionDep):
    find_dish(session, dish_id)
    data = photo.file.read(PHOTO_LIMIT + 1)
    if len(data) > PHOTO_LIMIT:
        raise HTTPException(413, "Photo must be 2 MiB or smaller")
    try:
        with Image.open(BytesIO(data), formats=list(PHOTO_TYPES)) as image:
            if image.width * image.height > 16_000_000:
                raise ValueError("Image dimensions are too large")
            image.load()
            media_type = PHOTO_TYPES[image.format]
    except (UnidentifiedImageError, OSError, ValueError, SyntaxError, Image.DecompressionBombError) as error:
        raise HTTPException(415, "Upload a valid JPEG, PNG, or WebP image") from error
    session.merge(DishPhoto(dish_id=dish_id, media_type=media_type, data=data))
    session.commit()
    return Response(status_code=204)


@router.get("/{dish_id}/photo")
def read_photo(dish_id: DishId, session: SessionDep) -> Response:
    find_dish(session, dish_id, public=True)
    photo = session.get(DishPhoto, dish_id)
    if photo is None:
        raise HTTPException(404, "Photo not found")
    return Response(photo.data, media_type=photo.media_type, headers={"X-Content-Type-Options": "nosniff"})
