from sqlalchemy.orm import Session
from app.models import userModel
from app.schemas import userSchema
from sqlalchemy.orm import Session
import bcrypt

def createUser(db: Session, user: userSchema.UserCreate):
    hashedPassword = bcrypt.hashpw(user.password.encode('utf-8'), bcrypt.gensalt())
    dbUser = userModel.User(username=user.username, password=hashedPassword, role=user.role)
    db.add(dbUser)
    db.commit()
    db.refresh(dbUser)
    return dbUser

def getUsers(db: Session, skip: int = 0, limit: int = 100):
    return db.query(userModel.User).offset(skip).limit(limit).all()

def getUser(db: Session, userId: int):
    return db.query(userModel.User).filter(userModel.User.id == userId).first()

def updateUser(db: Session, userId: int, user: userSchema.UserUpdate):
    dbUser = db.query(userModel.User).filter(userModel.User.id == userId).first()
    if dbUser:
        hashedPassword = bcrypt.hashpw(user.password.encode('utf-8'), bcrypt.gensalt())

        dbUser.username = user.username
        dbUser.password = hashedPassword
        dbUser.role = user.role
        db.commit()
        db.refresh(dbUser)
    return dbUser

def deleteUser(db: Session, userId: int):
    dbUser = db.query(userModel.User).filter(userModel.User.id == userId).first()
    if dbUser:
        db.delete(dbUser)
        db.commit()
    return dbUser