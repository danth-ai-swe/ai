import openpyxl
import json
from fastapi import APIRouter, File, UploadFile, Form
from fastapi.responses import FileResponse
import os
from io import BytesIO

router = APIRouter(
    prefix="/format",
    tags=["Format"],
    responses={404: {"description": "Not found"}},
)



temporary_directory = os.path.join(os.getcwd(), "tmp")

# Tạo thư mục tmp nếu chưa tồn tại
if not os.path.exists(temporary_directory):
    os.makedirs(temporary_directory)

def read_excel_to_jsonl(file_content, output_file, text1,text2):
    wb = openpyxl.load_workbook(file_content)
    ws = wb.active

    data = []
    for row in ws.iter_rows(min_row=2, values_only=True):
        question, answer = row[0], row[1]
        json_obj = {
            "question": question,
            "answer": answer,
            "text": f"""{text1} {question} {text2} {answer}""".strip()
        }
        data.append(json_obj)

    with open(output_file, 'w', encoding='utf-8') as f:
        for item in data:
            json.dump(item, f, ensure_ascii=False)
            f.write('\n')

@router.post("/")
async def process_file(file: UploadFile = File(...), text1: str = Form(...),text2: str = Form(...) ):
    text1 = text1.replace("\r\n", "\n")
    text2 = text2.replace("\r\n", "\n")
    # Đặt đường dẫn output file vào thư mục tmp
    output_file = os.path.join(temporary_directory, "dataset.jsonl")
    
    # Đọc file trực tiếp từ nội dung tải lên mà không lưu nó vào đĩa
    file_content = BytesIO(await file.read())
    
    # Gọi hàm xử lý
    read_excel_to_jsonl(file_content, output_file, text1,text2)
    
    return {"download_url": "/download/?file_name=dataset.jsonl"}