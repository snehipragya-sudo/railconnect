from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app.api.dependencies import require_admin
from app.db.session import get_session
from app.models.train import Train
from app.models.user import User
from app.schemas.train import TrainCreate, TrainRead


router = APIRouter(
    prefix="/trains",
    tags=["Trains"],
)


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