from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app.api.dependencies import get_current_user
from app.core.config import settings
from app.core.security import hash_password, verify_password
from app.core.tokens import (
    create_access_token,
    create_password_reset_token,
    get_token_jti,
    get_token_expiry,
    hash_password_reset_token,
)
from app.db.session import get_session
from app.models.password_reset_token import PasswordResetToken
from app.models.revoked_token import RevokedToken
from app.models.user import User
from app.schemas.user import (
    UserCreate,
    UserLogin,
    UserRead,
    Token,
    ForgotPasswordRequest,
    ResetPasswordRequest,
)

router = APIRouter(
    prefix="/users",
    tags=["Users"],
)
security = HTTPBearer(auto_error=False)

@router.post(
    "/register",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
)
def register_user(
    user_data: UserCreate,
    session: Session = Depends(get_session),
):
    email = str(user_data.email).lower()

    existing_user = session.exec(
        select(User).where(User.email == email)
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email is already registered",
        )

    user = User(
        full_name=user_data.full_name,
        email=email,
        hashed_password=hash_password(user_data.password),
    )

    session.add(user)

    try:
        session.commit()
        session.refresh(user)
    except IntegrityError:
        session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email is already registered",
        )

    return user


@router.post(
    "/login",
    response_model=Token,
    status_code=status.HTTP_200_OK,
)
def login_user(
    user_data: UserLogin,
    session: Session = Depends(get_session),
):
    email = str(user_data.email).lower()

    user = session.exec(
        select(User).where(User.email == email)
    ).first()

    if not user or not verify_password(
        user_data.password,
        user.hashed_password,
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is inactive",
        )

    access_token = create_access_token(user.id, user.token_version)

    return Token(
        access_token=access_token,
        token_type="bearer",
    )

@router.get(
    "/me",
    response_model=UserRead,
)
def get_my_profile(
    current_user: User = Depends(get_current_user),
):
    return current_user
@router.post(
    "/logout",
    status_code=status.HTTP_200_OK,
)
def logout_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )

    token = credentials.credentials

    jti = get_token_jti(token)
    expiry = get_token_expiry(token)

    existing_token = session.exec(
        select(RevokedToken).where(RevokedToken.jti == jti)
    ).first()

    if existing_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has already been revoked",
        )

    revoked_token = RevokedToken(
        jti=jti,
        expires_at=expiry,
    )

    session.add(revoked_token)
    session.commit()

    return {"message": "Successfully logged out"}

@router.post("/forgot-password", status_code=status.HTTP_200_OK)
def forgot_password(
    request: ForgotPasswordRequest,
    session: Session = Depends(get_session),
):
    generic_response = {
        "message": "If the account exists, a password reset link has been generated."
    }

    email = str(request.email).lower()

    user = session.exec(
        select(User).where(User.email == email)
    ).first()

    if not user or not user.is_active:
        return generic_response

    now = datetime.now(timezone.utc)

    old_tokens = session.exec(
        select(PasswordResetToken).where(
            PasswordResetToken.user_id == user.id,
            PasswordResetToken.used_at.is_(None),
        )
    ).all()

    for old_token in old_tokens:
        old_token.used_at = now

    raw_token = create_password_reset_token()

    reset_token = PasswordResetToken(
        user_id=user.id,
        token_hash=hash_password_reset_token(raw_token),
        expires_at=now + timedelta(minutes=15),
    )

    session.add(reset_token)
    session.commit()

    if settings.DEBUG:
        generic_response["debug_reset_token"] = raw_token

    return generic_response
@router.post("/reset-password", status_code=status.HTTP_200_OK)
def reset_password(
    request: ResetPasswordRequest,
    session: Session = Depends(get_session),
):
    token_hash = hash_password_reset_token(request.token)

    reset_token = session.exec(
        select(PasswordResetToken).where(
            PasswordResetToken.token_hash == token_hash
        )
    ).first()

    if not reset_token or reset_token.used_at is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired reset token",
        )

    now = datetime.now(timezone.utc)
    expiry = reset_token.expires_at

    # SQLite may return timezone-naive datetimes.
    if expiry.tzinfo is None:
        expiry = expiry.replace(tzinfo=timezone.utc)

    if expiry <= now:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired reset token",
        )

    user = session.get(User, reset_token.user_id)

    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired reset token",
        )

    user.hashed_password = hash_password(request.new_password)
    user.token_version += 1
    reset_token.used_at = now
    other_tokens = session.exec(
        select(PasswordResetToken).where(
            PasswordResetToken.user_id == user.id,
            PasswordResetToken.used_at.is_(None),
            PasswordResetToken.id != reset_token.id,
        )
    ).all()

    for other_token in other_tokens:
        other_token.used_at = now

    session.add(user)
    session.add(reset_token)
    session.commit()

    return {"message": "Password reset successfully"}