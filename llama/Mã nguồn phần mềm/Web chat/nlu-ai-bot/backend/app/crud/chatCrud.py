from sqlalchemy.orm import Session
from app.models import roomModel
from app.schemas import chatSchema
from sqlalchemy.orm import joinedload
from sqlalchemy.sql import func

from app.models import chatModel

def createChat(db: Session, chat: chatSchema.ChatCreate):
    dbChat = chatModel.Chat(message=chat.message, idRoom=chat.id_room, idUser=chat.id_user)
    db.add(dbChat)

    room = db.query(roomModel.Room).filter(roomModel.Room.id == chat.id_room).first()
    if room:
        room.update_at = func.now()

    db.commit()
    db.refresh(dbChat)
    return dbChat

def getChats(db: Session):
    print(chatModel.Chat)
    return db.query(chatModel.Chat).order_by(chatModel.Chat.id).all()

def getChat(db: Session, chatId: int):
    return db.query(chatModel.Chat).filter(chatModel.Chat.id == chatId).first()

def getChatsByRoom(db: Session, idRoom: int):
    return db.query(chatModel.Chat).options(joinedload(chatModel.Chat.user)).filter(chatModel.Chat.id_room == idRoom).order_by(chatModel.Chat.id).all()

def updateChat(db: Session, chatId: int, chat: chatSchema.ChatUpdate):
    dbChat = db.query(chatModel.Chat).filter(chatModel.Chat.id == chatId).first()
    if dbChat:
        dbChat.message = chat.message
        db.commit()
        db.refresh(dbChat)
    return dbChat

def deleteChat(db: Session, chatId: int):
    dbChat = db.query(chatModel.Chat).filter(chatModel.Chat.id == chatId).first()
    if dbChat:
        db.delete(dbChat)
        db.commit()
    return dbChat