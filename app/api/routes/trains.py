from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app.api.dependencies import require_admin
from app.db.session import get_session
from app.models.train import Train
from app.models.user import User
from app.schemas.train import TrainCreate, TrainRead, TrainUpdate


router = APIRouter(
    prefix="/trains",
    tags=["Trains"],
)


# CREATE TRAIN — ADMIN ONLY
@router.post(
    "/",
    response_model=TrainRead,
    status_code=status.HTTP_201_CREATED,
)
def create_train(
    train_data: TrainCreate,
    session: Session = Depends(get_session),
    _: User = Depends(require_admin),
):
    train_number = train_data.train_number

    existing_train = session.exec(
        select(Train).where(Train.train_number == train_number)
    ).first()

    if existing_train:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Train number already exists",
        )

    train = Train(
        train_number=train_number,
        name=train_data.name,
        train_type=train_data.train_type,
    )

    session.add(train)

    try:
        session.commit()
        session.refresh(train)
    except IntegrityError:
        session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Train number already exists",
        )

    return train


# LIST ACTIVE TRAINS — PUBLIC
@router.get(
    "/",
    response_model=list[TrainRead],
)
def get_trains(
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    session: Session = Depends(get_session),
):
    statement = (
        select(Train)
        .where(Train.is_active.is_(True))
        .order_by(Train.train_number)
        .offset(offset)
        .limit(limit)
    )

    return session.exec(statement).all()


# GET ONE TRAIN — PUBLIC
@router.get(
    "/{train_id}",
    response_model=TrainRead,
)
def get_train(
    train_id: int,
    session: Session = Depends(get_session),
):
    train = session.get(Train, train_id)

    if train is None or not train.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Train not found",
        )

    return train


# UPDATE TRAIN — ADMIN ONLY
@router.patch(
    "/{train_id}",
    response_model=TrainRead,
)
def update_train(
    train_id: int,
    train_data: TrainUpdate,
    session: Session = Depends(get_session),
    _: User = Depends(require_admin),
):
    train = session.get(Train, train_id)

    if train is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Train not found",
        )

    update_data = train_data.model_dump(
    exclude_unset=True,
    exclude_none=True,
)

    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No update data provided",
        )

    if (
        "train_number" in update_data
        and update_data["train_number"] != train.train_number
    ):
        existing_train = session.exec(
            select(Train).where(
                Train.train_number == update_data["train_number"]
            )
        ).first()

        if existing_train:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Train number already exists",
            )

    for field, value in update_data.items():
        setattr(train, field, value)

    try:
        session.add(train)
        session.commit()
        session.refresh(train)
    except IntegrityError:
        session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Train number already exists",
        )

    return train


# DEACTIVATE TRAIN — ADMIN ONLY
@router.patch(
    "/{train_id}/deactivate",
    response_model=TrainRead,
)
def deactivate_train(
    train_id: int,
    session: Session = Depends(get_session),
    _: User = Depends(require_admin),
):
    train = session.get(Train, train_id)

    if train is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Train not found",
        )

    if not train.is_active:
        return train

    train.is_active = False

    session.add(train)
    session.commit()
    session.refresh(train)

    return train