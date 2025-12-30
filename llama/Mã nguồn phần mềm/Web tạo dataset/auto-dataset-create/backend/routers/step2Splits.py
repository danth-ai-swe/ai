from fastapi import APIRouter, File, UploadFile
from fastapi.responses import JSONResponse
import openpyxl
from nltk.tokenize import sent_tokenize
from pyvi import ViTokenizer
import os
import re
import nltk

# Tải bộ tokenizer punkt
nltk.download('punkt')

router = APIRouter(
    prefix="/split",
    tags=["Split"],
    responses={404: {"description": "Not found"}},
)

temporary_directory = os.path.join(os.getcwd(), "tmp")

# Tạo thư mục tmp nếu chưa tồn tại
if not os.path.exists(temporary_directory):
    os.makedirs(temporary_directory)

def replace_underscores(text):
    return text.replace('_', ' ')

def clean_text(text):
    # Xóa các tiêu đề (ví dụ 1., a), b), ...)
    text = re.sub(r'^\d+\.\s*|\b\w\)\s*', '', text, flags=re.MULTILINE)

    # Xóa các dòng chỉ chứa khoảng trắng hoặc hoàn toàn trống
    text = re.sub(r'^\s*\n', '', text, flags=re.MULTILINE)

    # Xóa các dòng trống giữa các đoạn văn
    text = re.sub(r'\n\s*\n', '\n', text, flags=re.MULTILINE)

    return text

def split_into_sentences(text):
    sentences = []
    for sentence in sent_tokenize(text):
        words = ViTokenizer.tokenize(sentence)
        fixed_sentence = replace_underscores(words)
        
        # Xóa dấu chấm "." ở cuối câu nếu có
        if fixed_sentence.endswith('.'):
            fixed_sentence = fixed_sentence[:-1].strip()
        
        if any(word.isalpha() for word in fixed_sentence.split()):
            sentences.append(fixed_sentence.strip())
    return sentences

def write_to_excel(sentences, output_filename):
    workbook = openpyxl.Workbook()
    sheet = workbook.active

    for i, sentence in enumerate(sentences, start=1):
        sheet.cell(row=i, column=1, value=sentence)

    workbook.save(output_filename)
    workbook.close()  # Đảm bảo workbook được đóng sau khi lưu

@router.post("/")
async def process_text_file(file: UploadFile = File(...)):
    output_file = os.path.join(temporary_directory, "step2Splits.xlsx")
    
    # Đọc nội dung file và chuyển đổi thành chuỗi văn bản
    file_content = await file.read()
    text_content = file_content.decode("utf-8")  # Giả định file là UTF-8, điều chỉnh nếu cần
    
    # Làm sạch văn bản
    cleaned_text = clean_text(text_content)
    
    # Chia văn bản thành các câu
    sentences = split_into_sentences(cleaned_text)
    
    # Ghi kết quả vào file Excel
    write_to_excel(sentences, output_file)
    
    # Kiểm tra xem file đã tồn tại và được lưu thành công chưa
    if os.path.exists(output_file):
        return JSONResponse({"download_url": "/download/?file_name=step2Splits.xlsx"})
    else:
        return JSONResponse({"error": "File not saved"}, status_code=500)
