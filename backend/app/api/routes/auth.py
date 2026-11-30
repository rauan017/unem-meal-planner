from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import get_password_hash, verify_password, create_access_token
from app.models.entities import User, UserPreference, UserBudget
from app.schemas.dto import UserRegister, UserLogin, TokenResponse, UserProfileOut

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=UserProfileOut, status_code=status.HTTP_201_CREATED)
def register(payload: UserRegister, db: Session = Depends(get_db)):
    if db.query(User).filter(User.email == payload.email).first():
        raise HTTPException(status_code=400, detail="Email already registered")

    user = User(
        full_name=payload.full_name,
        email=payload.email,
        hashed_password=get_password_hash(payload.password),
        household_size=payload.household_size,
        meals_per_day=payload.meals_per_day,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    db.add(UserPreference(user_id=user.id, dietary_tags=[], allergies=[], preferred_cuisines=[]))
    db.add(UserBudget(user_id=user.id, weekly_limit_kzt=50000.0, spent_kzt=0.0))
    db.commit()

    return user


@router.post("/login", response_model=TokenResponse)
def login(payload: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

    token = create_access_token(data={"sub": user.email})
    return TokenResponse(access_token=token)
