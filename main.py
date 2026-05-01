from typing import Annotated, List

from fastapi import FastAPI, Depends, HTTPException, status
from sqlalchemy.orm import Session

from schemas import schemas
from models import models
import auth
from database import engine, get_db

models.Base.metadata.create_all(bind=engine) # create tables

app = FastAPI()

@app.get('/', response_model=List[schemas.UserResponse], status_code=status.HTTP_200_OK)
async def read_all(db: Annotated[Session, Depends(get_db)]):
    return db.query(models.User).all()

@app.post('/register', response_model=schemas.UserResponse, status_code=201)
async def regiser_user(user: schemas.UserCreate, db: Annotated[Session, Depends(get_db)]):
    # check if username already exists
    existing_user = db.query(models.User).filter(models.User.username == user.username).first()
    if existing_user:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Username already registered')
    
    # check if email already exist
    existing_user = db.query(models.User).filter(models.User.email == user.email).first()
    if existing_user:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Email already registered')

    hashed_pw = auth.hash_password(user.password)
    
    new_user = models.User(
        username=user.username,
        email=user.email,
        hashed_password = hashed_pw
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user