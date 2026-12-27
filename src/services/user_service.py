
from passlib.context import CryptContext
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.user import User
from src.schemas.user import UserCreate


password_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto",
)


def hash_password(password: str) -> str:
    return password_context.hash(password)


def verify_password(
    plain_password: str,
    hashed_password: str,
) -> bool:
    return password_context.verify(
        plain_password,
        hashed_password,
    )


async def create_user(
    db: AsyncSession,
    tenant_id: int,
    user_data: UserCreate,
) -> User:
    # Check email only within the selected tenant
    result = await db.execute(
        select(User).where(
            User.tenant_id == tenant_id,
            User.email == str(user_data.email),
        )
    )

    existing_user = result.scalar_one_or_none()

    if existing_user:
        raise ValueError("Email already exists in this tenant")

    user = User(
        tenant_id=tenant_id,
        email=str(user_data.email),
        full_name=user_data.full_name,
        hashed_password=hash_password(user_data.password),
    )

    db.add(user)
    await db.commit()
    await db.refresh(user)

    return user


async def get_user_by_email(
    db: AsyncSession,
    tenant_id: int,
    email: str,
) -> User | None:
    result = await db.execute(
        select(User).where(
            User.tenant_id == tenant_id,
            User.email == email,
        )
    )

    return result.scalar_one_or_none()


async def get_user_by_id(
    db: AsyncSession,
    tenant_id: int,
    user_id: int,
) -> User | None:
    result = await db.execute(
        select(User).where(
            User.id == user_id,
            User.tenant_id == tenant_id,
        )
    )

    return result.scalar_one_or_none()
