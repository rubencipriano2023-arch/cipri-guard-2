from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select

from app.api.deps import CurrentUser, DbSession
from app.core.security import create_access_token, hash_password, verify_password
from app.models import Organization, User, UserRole
from app.schemas.auth import RegisterRequest, Token, UserRead
from app.services import audit

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def register(body: RegisterRequest, db: DbSession) -> User:
    """Cria uma organização e o seu owner."""
    email = body.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(status.HTTP_409_CONFLICT, "Já existe uma conta com este email.")

    org = Organization(name=body.organization_name.strip())
    db.add(org)
    db.flush()  # gera o id da organização antes de criar o utilizador

    user = User(
        organization_id=org.id,
        email=email,
        full_name=body.full_name.strip(),
        hashed_password=hash_password(body.password),
        role=UserRole.OWNER,
    )
    db.add(user)
    db.flush()
    audit.record(db, user, "organization.created", "organization", org.id, {"name": org.name})
    db.commit()
    return user


@router.post("/login", response_model=Token)
def login(form: Annotated[OAuth2PasswordRequestForm, Depends()], db: DbSession) -> Token:
    """Login com email (campo `username`) e palavra-passe. Devolve um JWT."""
    user = db.scalar(select(User).where(User.email == form.username.lower()))
    if not verify_password(form.password, user.hashed_password if user else None) or (
        user is not None and not user.is_active
    ):
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "Email ou palavra-passe incorretos.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    assert user is not None
    return Token(access_token=create_access_token(user.id))


@router.get("/me", response_model=UserRead)
def me(user: CurrentUser) -> User:
    return user
