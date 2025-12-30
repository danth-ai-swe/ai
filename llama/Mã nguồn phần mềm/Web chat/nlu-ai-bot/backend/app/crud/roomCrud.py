from sqlalchemy.orm import Session
from sqlalchemy import desc
from app.models import roomModel
from app.schemas import roomSchema

def createRoom(db: Session, room: roomSchema.RoomCreate):
    dbRoom = roomModel.Room(idUser=room.id_user, title=room.title)
    db.add(dbRoom)
    db.commit()
    db.refresh(dbRoom)
    return dbRoom

def getRooms(db: Session):
    return db.query(roomModel.Room).order_by(roomModel.Room.id).all()

def getRoom(db: Session, roomId: int):
    return db.query(roomModel.Room).filter(roomModel.Room.id == roomId).first()

def getRoomsByUserId(db: Session, userId: int):
    return db.query(roomModel.Room).filter(roomModel.Room.id_user == userId).order_by(desc(roomModel.Room.update_at)).all()

def updateRoom(db: Session, roomId: int, room: roomSchema.RoomUpdate):
    dbRoom = db.query(roomModel.Room).filter(roomModel.Room.id == roomId).first()
    if dbRoom:
        dbRoom.id_user = room.id_user
        db.commit()
        db.refresh(dbRoom)
    return dbRoom

def deleteRoom(db: Session, roomId: int):
    dbRoom = db.query(roomModel.Room).filter(roomModel.Room.id == roomId).first()
    if dbRoom:
        db.delete(dbRoom)
        db.commit()
    return dbRoom