from fastapi import APIRouter, File, UploadFile
from fastapi.responses import FileResponse
import pytesseract
from pdf2image import convert_from_path
import PyPDF2
import re
import shutil
import os
import uuid

router = APIRouter(
    prefix="/scan",
    tags=["Scan"],
    responses={404: {"description": "Not found"}},
)

# Đảm bảo Tesseract có sẵn trong PATH của hệ thống
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'  # Cập nhật đường dẫn cho hệ thống của bạn

temporary_directory = os.path.join(os.getcwd(), "tmp")
os.makedirs(temporary_directory, exist_ok=True)  # Đảm bảo thư mục tmp tồn tại

def clean_text(text):
    return re.sub(r'[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]', '', text)

def is_page_with_image(page):
    text = page.extract_text().strip()
    if not text:  # Nếu trang không có văn bản, khả năng cao trang này chứa hình ảnh
        return True
    return False

@router.post("/")
async def process_pdf_file(file: UploadFile = File(...)):
    # Tạo tên file duy nhất để tránh xung đột
    temp_pdf_path = os.path.join(temporary_directory, f"{uuid.uuid4()}.pdf")
    
    # Lưu file đã tải lên vào thư mục tạm
    with open(temp_pdf_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    try:
        extracted_text = ""
        with open(temp_pdf_path, "rb") as pdf_file:
            pdf_reader = PyPDF2.PdfReader(pdf_file)
            num_pages = len(pdf_reader.pages)

            # Duyệt qua từng trang của PDF
            for page_number in range(num_pages):
                page = pdf_reader.pages[page_number]

                if is_page_with_image(page):  # Sử dụng OCR nếu trang có chứa hình ảnh
                    images = convert_from_path(temp_pdf_path, first_page=page_number + 1, last_page=page_number + 1)
                    for image in images:
                        page_text = pytesseract.image_to_string(image, lang='vie')
                        cleaned_text = clean_text(page_text)
                        extracted_text += cleaned_text + "\n\n"
                else:  # Sử dụng PyPDF2 để trích xuất văn bản cho các trang thông thường
                    page_text = page.extract_text()
                    cleaned_text = clean_text(page_text)
                    extracted_text += cleaned_text + "\n\n"

        output_file = os.path.join(temporary_directory, "step1Scans.txt")
        with open(output_file, 'w', encoding='utf-8') as text_file:
            text_file.write(extracted_text)
        
        return {"download_url": "/download/?file_name=step1Scans.txt"}
    finally:
        # Dọn dẹp file PDF tạm thời
        if os.path.exists(temp_pdf_path):
            os.remove(temp_pdf_path)
