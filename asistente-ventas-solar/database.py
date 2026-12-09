"""Memoria del bot: usuarios (leads) y mensajes en SQLite (o Postgres con DATABASE_URL)."""
import os
from datetime import UTC, datetime

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text, create_engine
from sqlalchemy.orm import Session, declarative_base, sessionmaker

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./chat_crm.db")
ETAPAS = ("onboarding", "qualifying", "closed")

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {},
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    phone = Column(String, unique=True, index=True)
    name = Column(String, nullable=True)
    email = Column(String, nullable=True)
    stage = Column(String, default="onboarding")


class Message(Base):
    __tablename__ = "messages"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    role = Column(String)
    content = Column(Text)
    timestamp = Column(DateTime, default=lambda: datetime.now(UTC))


def init_db() -> None:
    Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_or_create_user(db: Session, phone: str) -> tuple[User, bool]:
    user = db.query(User).filter(User.phone == phone).first()
    if user:
        return user, False
    user = User(phone=phone)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user, True


def save_message(db: Session, user_id: int, role: str, content: str) -> None:
    db.add(Message(user_id=user_id, role=role, content=content))
    db.commit()


def get_chat_history(db: Session, user_id: int, limit: int = 10) -> list[dict]:
    """Últimos `limit` mensajes en orden cronológico (viejo -> nuevo)."""
    mensajes = (
        db.query(Message).filter(Message.user_id == user_id)
        .order_by(Message.id.desc()).limit(limit).all()
    )
    return [{"role": m.role, "content": m.content} for m in reversed(mensajes)]
