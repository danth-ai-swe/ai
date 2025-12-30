from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.crud import chatCrud
from app.schemas import chatSchema
from typing import List
from app.database.databaseConnection import getDb

router = APIRouter()

@router.post("/", response_model=chatSchema.Chat)
def createChat(chat: chatSchema.ChatCreate, db: Session = Depends(getDb)):
    return chatCrud.createChat(db=db, chat=chat)

@router.get("/", response_model=list[chatSchema.Chat])
def readChats(db: Session = Depends(getDb)):
    return chatCrud.getChats(db=db)

@router.get("/{chatId}", response_model=chatSchema.Chat)
def readChat(chatId: int, db: Session = Depends(getDb)):
    dbChat = chatCrud.getChat(db=db, chatId=chatId)
    if dbChat is None:
        raise HTTPException(statusCode=404, detail="Chat not found")
    return dbChat

@router.get("/room/{idRoom}", response_model=List[chatSchema.Chat])
def readChatsByRoom(idRoom: int, db: Session = Depends(getDb)):
    return chatCrud.getChatsByRoom(db=db, idRoom=idRoom)

@router.put("/{chatId}", response_model=chatSchema.Chat)
def updateChat(chatId: int, chat: chatSchema.ChatUpdate, db: Session = Depends(getDb)):
    dbChat = chatCrud.updateChat(db=db, chatId=chatId, chat=chat)
    if dbChat is None:
        raise HTTPException(status_code=404, detail="Chat not found")
    return dbChat

@router.delete("/{chatId}", response_model=chatSchema.Chat)
def deleteChat(chatId: int, db: Session = Depends(getDb)):
    dbChat = chatCrud.deleteChat(db=db, chatId=chatId)
    if dbChat is None:
        raise HTTPException(status_code=404, detail="Chat not found")
    return dbChat