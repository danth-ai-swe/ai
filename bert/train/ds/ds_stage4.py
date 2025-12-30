import pandas as pd
from sklearn.model_selection import train_test_split

# Bước 1: Đọc các file CSV vào các DataFrame
df = pd.read_csv(r"E:\silver_dataset_newww")

# Bước 2: Làm tròn điểm số về 2 chữ số sau dấu phẩy
df['score'] = df['score'].round(2)

# Bước 3: Chia dữ liệu thành tập train và test với tỷ lệ 8:2
train_df, test_df = train_test_split(df, test_size=0.2, random_state=42)

# Bước 4: Lưu các tập train và test ra thành 2 file CSV
train_df.to_csv('train.csv', index=False)
test_df.to_csv('validation.csv', index=False)

# Kiểm tra kết quả
print("Train set size:", len(train_df))
print("Test set size:", len(test_df))
