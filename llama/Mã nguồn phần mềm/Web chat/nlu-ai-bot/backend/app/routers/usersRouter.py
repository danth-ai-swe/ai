from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.crud import UserCrud
from app.schemas import userSchema
from app.database.databaseConnection import getDb
from typing import List

router = APIRouter()

@router.post("/", response_model=userSchema.User)
def createUser(user: userSchema.UserCreate, db: Session = Depends(getDb)):
    return UserCrud.createUser(db=db, user=user)

@router.get("/", response_model=list[userSchema.User])
def readUsers(skip: int = 0, limit: int = 100, db: Session = Depends(getDb)):
    return UserCrud.getUsers(db=db, skip=skip, limit=limit)

@router.get("/{userId}", response_model=userSchema.User)
def readUser(userId: int, db: Session = Depends(getDb)):
    dbUser = UserCrud.getUser(db=db, userId=userId)
    if dbUser is None:
        raise HTTPException(status_code=404, detail="User not found")
    return dbUser

@router.put("/{userId}", response_model=userSchema.User)
def updateUser(userId: int, user: userSchema.UserUpdate, db: Session = Depends(getDb)):
    dbUser = UserCrud.updateUser(db=db, userId=userId, user=user)
    if dbUser is None:
        raise HTTPException(status_code=404, detail="User not found")
    return dbUser

@router.delete("/{userId}", response_model=userSchema.User)
def deleteUser(userId: int, db: Session = Depends(getDb)):
    dbUser = UserCrud.deleteUser(db=db, userId=userId)
    if dbUser is None:
        raise HTTPException(status_code=404, detail="User not found")
    return dbUser