
import getpass

from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app.core.security import hash_password
from app.db.engine import engine
from app.models.user import User, UserRole
from app.schemas.user import UserCreate


def create_admin():
    print("\n=== RailConnect Admin Setup ===\n")

    full_name = input("Enter admin name: ").strip()
    email = input("Enter admin email: ").strip().lower()

    password = getpass.getpass("Enter admin password: ")
    confirm_password = getpass.getpass("Confirm admin password: ")

    if password != confirm_password:
        print("Error: Passwords do not match.")
        return

    try:
        admin_data = UserCreate(
            full_name=full_name,
            email=email,
            password=password,
        )
    except ValidationError as error:
        for issue in error.errors():
            print(f"Error: {issue['msg']}")
        return

    with Session(engine) as session:
        existing_user = session.exec(
            select(User).where(User.email == str(admin_data.email).lower())
        ).first()

        if existing_user:
            print("Error: This email is already registered.")
            return

        admin = User(
            full_name=admin_data.full_name,
            email=str(admin_data.email).lower(),
            hashed_password=hash_password(admin_data.password),
            role=UserRole.ADMIN,
        )

        session.add(admin)

        try:
            session.commit()
        except IntegrityError:
            session.rollback()
            print("Error: Account could not be created. Email may already exist.")
            return

        print(f"\nAdmin account created successfully for {admin.email}!")


if __name__ == "__main__":
    create_admin()
