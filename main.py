from typing import Annotated, List

from fastapi import FastAPI, Depends, HTTPException, status
from sqlalchemy.orm import Session
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm

from schemas import schemas
from models import models
import auth
from database import engine, get_db

models.Base.metadata.create_all(bind=engine) # create tables

app = FastAPI()

oauth2_scheme = OAuth2PasswordBearer(tokenUrl='login')

# get current user from token
def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    credentials_exception = HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Could not validate credentials', headers={'WWW-Authenticate': 'Bearer'})
    payload = auth.decode_access_token(token)
    if payload is None:
        raise credentials_exception
    username = payload.get('sub')
    if username is None:
        raise credentials_exception
    user = db.query(models.User).filter(models.User.username == username).first()
    if user is None:
        raise credentials_exception
    return user

@app.get('/', response_model=List[schemas.UserResponse], status_code=status.HTTP_200_OK)
async def read_all(db: Annotated[Session, Depends(get_db)]):
    return db.query(models.User).all()

# GET /me
@app.get('/me')
def get_me(current_user = Depends(get_current_user)):
    return current_user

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

# POST /login
@app.post('/login', response_model=schemas.Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.username == form_data.username).first()
    
    if not user or not auth.verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Incorrect username or password', headers={'WWW-Authenticate': 'Bearer'})
    access_token = auth.create_access_token(data={'sub': user.username})
    return {'access_token': access_token, 'token_type': 'bearer'}