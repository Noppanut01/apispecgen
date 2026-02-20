from fastapi import FastAPI, APIRouter
from pydantic import BaseModel


app = FastAPI()
router = APIRouter(prefix="/api")


class UserCreate(BaseModel):
    name: str
    email: str
    age: int


class UserResponse(BaseModel):
    id: int
    name: str
    email: str


@app.get("/", tags=["root"])
async def root():
    """Root endpoint"""
    return {"message": "Hello"}


@app.get("/users/{user_id}", response_model=UserResponse, tags=["users"])
async def get_user(user_id: int):
    """Get a user by ID"""
    pass


@app.post("/users", response_model=UserResponse, status_code=201, tags=["users"])
async def create_user(user: UserCreate):
    """Create a new user"""
    pass


@router.get("/items/{item_id}")
async def get_item(item_id: int, q: str):
    """Get an item with optional query"""
    pass
