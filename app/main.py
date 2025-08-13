from fastapi import FastAPI, Request, Form, Response, Cookie, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from typing import TypedDict
import logging
from itsdangerous import URLSafeSerializer, BadSignature
import secrets
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import JWTError, jwt
from datetime import datetime, timedelta, UTC

app = FastAPI()

templates = Jinja2Templates(directory="app/templates")

class UserDB(TypedDict):
    ...

SECRET_KEY = "change-this-secret-key"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 1  # 1 minute for demo
REFRESH_TOKEN_EXPIRE_DAYS = 7
CSRF_SERIALIZER = URLSafeSerializer(SECRET_KEY, salt="csrf-token")

# Store plain (unhashed) passwords
users: UserDB = {
    "admin": "admin",
    "fuzz": "fuzz",
}

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

def create_access_token(data: dict, expires_delta: timedelta | None = None):
    to_encode = data.copy()
    expire = datetime.now(UTC) + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def create_refresh_token(data: dict):
    expire = datetime.now(UTC) + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    to_encode = data.copy()
    to_encode.update({"exp": expire, "type": "refresh"})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def get_current_username(token: str = Depends(oauth2_scheme)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None or username not in users:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    return username

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:6969"],  # Only allow requests from this origin
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

@app.get("/", response_class=HTMLResponse, name="index")
def read_root(request: Request, username: str = Depends(get_current_username)):
    return templates.TemplateResponse(request, "index.html", {"username": username})


@app.get("/form", response_class=HTMLResponse, name="show_form")
def show_form(request: Request, username: str = Depends(get_current_username)):
    raw_token = secrets.token_urlsafe(32)
    csrf_token = CSRF_SERIALIZER.dumps(raw_token)
    response = templates.TemplateResponse(request, "form.html", {"csrf_token": csrf_token, "username": username})
    response.set_cookie("csrf_token", raw_token, httponly=True, samesite="strict")
    return response

@app.post("/submit", name="submit_data")
def submit_data(
    data: str = Form(...),
    csrf_token: str = Form(...),
    csrf_cookie: str = Cookie(None, alias="csrf_token"),
    username: str = Depends(get_current_username),
):
    try:
        raw_token = CSRF_SERIALIZER.loads(csrf_token)
    except BadSignature:
        return Response(content="Invalid CSRF token", status_code=400)
    if not csrf_cookie or csrf_cookie != raw_token:
        return Response(content="CSRF token mismatch", status_code=400)
    logging.info(f"User {username} submitted data: {data}")
    return {"message": f"Data received: {data}"}

@app.post("/token", name="login")
def login(form_data: OAuth2PasswordRequestForm = Depends()):
    username = form_data.username
    password = form_data.password
    user_password = users.get(username)
    if not user_password or user_password != password:
        raise HTTPException(status_code=400, detail="Incorrect username or password")
    access_token = create_access_token({"sub": username})
    refresh_token = create_refresh_token({"sub": username})
    return {"access_token": access_token, "refresh_token": refresh_token, "token_type": "bearer"}

@app.post("/refresh", name="refresh_token")
def refresh_token(refresh_token: str = Form(...)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate refresh token",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(refresh_token, SECRET_KEY, algorithms=[ALGORITHM])
        if payload.get("type") != "refresh":
            raise credentials_exception
        username: str = payload.get("sub")
        if username is None or username not in users:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    access_token = create_access_token({"sub": username})
    return {"access_token": access_token, "token_type": "bearer"}

@app.get("/login", response_class=HTMLResponse, name="login_page")
def login_page(request: Request):
    return templates.TemplateResponse(request, "login.html", {})
