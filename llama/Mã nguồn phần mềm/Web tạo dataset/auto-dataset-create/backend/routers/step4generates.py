from fastapi import APIRouter, Depends, HTTPException,APIRouter, File, UploadFile, Form
import pandas as pd
from fastapi.responses import FileResponse
from transformers import pipeline, MT5ForConditionalGeneration, AutoTokenizer
import warnings
import os
import torch

router = APIRouter(
    prefix="/generate",
    tags=["Generate"],
    responses={404: {"description": "Not found"}},
)
warnings.filterwarnings("ignore", message=r".*clean_up_tokenization_spaces.*", category=FutureWarning)
# Tải mô hình và tokenizer cho sinh câu hỏi
model_name = "nluai/question-generation-vietnamese-v2"
model = MT5ForConditionalGeneration.from_pretrained(model_name)
tokenizer = AutoTokenizer.from_pretrained(model_name)

# Kiểm tra xem có GPU không
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
model.to(device)  # Di chuyển mô hình tới thiết bị

temporary_directory = os.path.join(os.getcwd(), "tmp")

# Endpoint cho sinh câu hỏi
@router.post("/")
async def generate_questions(
    file: UploadFile = File(...),
    num_beams: int = Form(...),
    temperature: float = Form(...),
    top_p: float = Form(...)
):
    # Đọc file được tải lên
    df = pd.read_excel(file.file, header=None, names=["Context"])
    
    question_answer_list = []

    for _, row in df.iterrows():
        context = row['Context']

        # Mã hóa context
        encoding = tokenizer.encode_plus(context, return_tensors="pt", max_length=1024, truncation=True)
        input_ids, attention_masks = encoding["input_ids"].to(device), encoding["attention_mask"].to(device)

        # Sinh câu hỏi bằng cách sử dụng beam search
        output = model.generate(
          input_ids=input_ids,
          attention_mask=attention_masks,
          max_length=1024,
          num_beams=10,
          do_sample=True,
          num_return_sequences=num_beams, 
          early_stopping=True,
          temperature=temperature,
          top_k=50,
          top_p=top_p,
          length_penalty=1,
          no_repeat_ngram_size=2
)
        
        questions = tokenizer.batch_decode(output, skip_special_tokens=True, clean_up_tokenization_spaces=True)



        # Thêm vào danh sách
        for question in questions:
            question_answer_list.append((question, context))

    # Tạo một DataFrame từ danh sách
    df_output = pd.DataFrame(question_answer_list, columns=["Question", "Answer"])

    # Tạo đường dẫn lưu file tạm thời
    temp_file_path = os.path.join(temporary_directory, "step4Generates.xlsx")
    df_output.to_excel(temp_file_path, index=False)

    return {"download_url": "/download/?file_name=step4Generates.xlsx"}
