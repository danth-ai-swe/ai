from fastapi import APIRouter, File, UploadFile, Form
from fastapi.responses import JSONResponse
from transformers import pipeline
import pandas as pd
import os
import torch
import re

router = APIRouter(
    prefix="/correct",
    tags=["Correct"],
    responses={404: {"description": "Not found"}},
)
temporary_directory = os.path.join(os.getcwd(), "tmp")

# Thiết lập thiết bị là GPU nếu có sẵn, nếu không thì sử dụng CPU
device = 0 if torch.cuda.is_available() else -1

# Khởi tạo pipeline cho việc sửa lỗi chính tả
corrector = pipeline("text2text-generation", model="nluai/correction-spelling-vi", device=device)

# Hàm sửa lỗi chính tả cho các đoạn văn bản
def correct_texts(texts, max_length):
    predictions = corrector(texts, max_length=max_length)
    corrected_texts = [pred['generated_text'] for pred in predictions]
    return corrected_texts

# Hàm xử lý cột đầu tiên để chuẩn hóa dấu câu và khoảng trắng
def process_first_column(value):
    # Loại bỏ khoảng trống trước các dấu phẩy, dấu chấm, dấu chấm phẩy, và dấu hai chấm
    value = re.sub(r'\s+([,.;:])', r'\1', value)
    # Thêm khoảng trống sau các dấu câu nếu không có khoảng trống và không phải cuối câu
    value = re.sub(r'([,.;:])(?!\s|$)', r'\1 ', value)
    # Loại bỏ khoảng trống sau dấu mở ngoặc đơn
    value = re.sub(r'\(\s+', r'(', value)
    # Loại bỏ khoảng trống trước dấu đóng ngoặc đơn
    value = re.sub(r'\s+\)', r')', value)
    # Loại bỏ khoảng trống trước và sau dấu phẩy nếu trước và sau nó là số
    value = re.sub(r'(?<=\d)\s*,\s*(?=\d)', ',', value)
    return value

@router.post("/")
async def correct_text(
    file: UploadFile = File(...),
    max_length: int = Form(512)
):
    # Đọc trực tiếp tệp Excel được tải lên
    data = pd.read_excel(file.file, header=None)
    texts = data.iloc[:, 0].tolist()

    # Sửa lỗi chính tả cho các đoạn văn bản
    corrected_texts = correct_texts(texts, max_length)

    # Xử lý các đoạn văn bản đã sửa lỗi để chuẩn hóa dấu câu và khoảng trắng
    processed_texts = [process_first_column(text) for text in corrected_texts]

    # Tạo DataFrame từ kết quả đã xử lý
    corrected_data = pd.DataFrame(processed_texts)

    # Định nghĩa đường dẫn tệp đầu ra
    output_file_path = os.path.join(temporary_directory, "step3Corrects.xlsx")
    corrected_data.to_excel(output_file_path, index=False, header=False)

    # Trả về liên kết tải về tệp
    return JSONResponse({"download_url": "/download/?file_name=step3Corrects.xlsx"})
