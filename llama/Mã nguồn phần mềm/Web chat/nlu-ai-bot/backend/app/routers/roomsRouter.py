from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.crud import roomCrud
from app.schemas import roomSchema
from typing import List
from app.database.databaseConnection import getDb

router = APIRouter()

@router.post("/", response_model=roomSchema.Room)
def createRoom(room: roomSchema.RoomCreate, db: Session = Depends(getDb)):
    return roomCrud.createRoom(db=db, room=room)

@router.get("/", response_model=list[roomSchema.Room])
def readRooms(db: Session = Depends(getDb)):
    return roomCrud.getRooms(db=db)

@router.get("/{roomId}", response_model=roomSchema.Room)
def readRoom(roomId: int, db: Session = Depends(getDb)):
    dbRoom = roomCrud.getRoom(db=db, roomId=roomId)
    if dbRoom is None:
        raise HTTPException(status_code=404, detail="Room not found")
    return dbRoom

@router.get("/user/{userId}", response_model=list[roomSchema.Room])
def readRoomsByUser(userId: int, db: Session = Depends(getDb)):
    rooms = roomCrud.getRoomsByUserId(db=db, userId=userId)
    if not rooms:
        raise HTTPException(status_code=404, detail="No rooms found for the given user")
    return rooms

@router.put("/{roomId}", response_model=roomSchema.Room)
def updateRoom(roomId: int, room: roomSchema.RoomUpdate, db: Session = Depends(getDb)):
    dbRoom = roomCrud.updateRoom(db=db, roomId=roomId, room=room)
    if dbRoom is None:
        raise HTTPException(status_code=404, detail="Room not found")
    return dbRoom

@router.delete("/{roomId}", response_model=roomSchema.Room)
def deleteRoom(roomId: int, db: Session = Depends(getDb)):
    dbRoom = roomCrud.deleteRoom(db=db, roomId=roomId)
    if dbRoom is None:
        raise HTTPException(status_code=404, detail="Room not found")
    return dbRoom