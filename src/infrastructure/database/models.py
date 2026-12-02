from uuid import uuid4

from sqlalchemy import JSON, Column, DateTime, Integer, String
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass

class TaskModel(Base):
    __tablename__="tasks"
    id= Column( PGUUID,primary_key=True,default=uuid4)
    title= Column(String,nullable=False)
    status= Column(String,nullable=False)
    user_id= Column(PGUUID,index=True)
    retry_count= Column(Integer,default=0)
    created_at= Column(DateTime(timezone=True))
    payload=Column(JSON)
    idempotency_key=Column(String,nullable=True,unique=True)
    started_at= Column(DateTime(timezone=True),nullable=True)
    request_id=Column(String,nullable=True)

class UserModel(Base):
    __tablename__ = "users"
    id = Column(PGUUID, primary_key=True, default=uuid4)
    email = Column(String, nullable=False, unique=True)
    hashed_password = Column(String, nullable=False)
    
    
    