from fastapi import APIRouter, File
from fastapi.responses import FileResponse
from transformers import pipeline
import os


router = APIRouter(
    prefix="/download",
    tags=["Download"],
    responses={404: {"description": "Not found"}},
)

# Khởi tạo đối tượng Processor

temporary_directory = os.path.join(os.getcwd(), "tmp")
    
# Endpoint cho tải file
@router.get("/")
async def download_file(file_name: str):
    file_path = os.path.join(temporary_directory, file_name)
    return FileResponse(file_path, filename=file_name)