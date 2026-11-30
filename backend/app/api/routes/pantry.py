from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.api.deps import get_current_user
from app.models.entities import User, Product, UserProduct
from app.schemas.dto import ProductOut, PantryItemCreate, PantryItemUpdate, PantryItemOut

router = APIRouter(tags=["Products & Pantry Inventory"])


@router.get("/products", response_model=List[ProductOut])
def list_catalog_products(db: Session = Depends(get_db)):
    return db.query(Product).order_by(Product.code).all()


@router.get("/pantry", response_model=List[PantryItemOut])
def get_user_pantry(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.query(UserProduct).filter(UserProduct.user_id == current_user.id).all()


@router.post("/pantry", response_model=PantryItemOut, status_code=status.HTTP_201_CREATED)
def add_pantry_item(
    payload: PantryItemCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    product = db.query(Product).filter(Product.id == payload.product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found in catalog")

    existing = (
        db.query(UserProduct)
        .filter(UserProduct.user_id == current_user.id, UserProduct.product_id == payload.product_id)
        .first()
    )
    if existing:
        existing.quantity = round(existing.quantity + payload.quantity, 3)
        db.commit()
        db.refresh(existing)
        return existing

    item = UserProduct(user_id=current_user.id, product_id=payload.product_id, quantity=payload.quantity)
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.patch("/pantry/{item_id}", response_model=PantryItemOut)
def update_pantry_item(
    item_id: int,
    payload: PantryItemUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    item = (
        db.query(UserProduct)
        .filter(UserProduct.id == item_id, UserProduct.user_id == current_user.id)
        .first()
    )
    if not item:
        raise HTTPException(status_code=404, detail="Pantry item not found")
    item.quantity = payload.quantity
    db.commit()
    db.refresh(item)
    return item


@router.delete("/pantry/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_pantry_item(
    item_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    item = (
        db.query(UserProduct)
        .filter(UserProduct.id == item_id, UserProduct.user_id == current_user.id)
        .first()
    )
    if not item:
        raise HTTPException(status_code=404, detail="Pantry item not found")
    db.delete(item)
    db.commit()
