
from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select

from app.api.dependencies import get_current_user, require_admin
from app.db.session import get_session
from app.models.coach import CoachType
from app.models.fare_rule import FareRule
from app.schemas.fare_rule import (
    FareRuleCreate,
    FareRuleRead,
    FareRuleUpdate,
)

router = APIRouter(
    prefix="/fare-rules",
    tags=["Fare Rules"],
)


@router.post(
    "/",
    response_model=FareRuleRead,
    status_code=status.HTTP_201_CREATED,
)
def create_fare_rule(
    payload: FareRuleCreate,
    session: Session = Depends(get_session),
    admin=Depends(require_admin),
):
    existing_rule = session.exec(
        select(FareRule).where(FareRule.coach_type == payload.coach_type)
    ).first()

    if existing_rule:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A fare rule already exists for this coach type",
        )

    fare_rule = FareRule(**payload.model_dump())

    session.add(fare_rule)
    session.commit()
    session.refresh(fare_rule)

    return fare_rule


@router.get("/", response_model=list[FareRuleRead])
def list_fare_rules(
    session: Session = Depends(get_session),
):
    return session.exec(
        select(FareRule).order_by(FareRule.coach_type)
    ).all()


@router.get("/{fare_rule_id}", response_model=FareRuleRead)
def get_fare_rule(
    fare_rule_id: int,
    session: Session = Depends(get_session),
):
    fare_rule = session.get(FareRule, fare_rule_id)

    if fare_rule is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Fare rule not found",
        )

    return fare_rule


@router.patch("/{fare_rule_id}", response_model=FareRuleRead)
def update_fare_rule(
    fare_rule_id: int,
    payload: FareRuleUpdate,
    session: Session = Depends(get_session),
    admin=Depends(require_admin),
):
    fare_rule = session.get(FareRule, fare_rule_id)

    if fare_rule is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Fare rule not found",
        )

    updates = payload.model_dump(exclude_unset=True)

    if not updates:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="At least one field must be provided",
        )

    for field, value in updates.items():
        setattr(fare_rule, field, value)

    session.add(fare_rule)
    session.commit()
    session.refresh(fare_rule)

    return fare_rule
