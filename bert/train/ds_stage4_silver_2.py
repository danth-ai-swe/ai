import pandas as pd
from sklearn.model_selection import train_test_split


def clean_dataset(df):
    # Tạo một bản sao của DataFrame để tránh thay đổi dữ liệu gốc
    cleaned_df = df.copy()

    # Duyệt qua từng dòng của DataFrame
    for index, row in cleaned_df.iterrows():
        # Nếu câu 1 và câu 2 giống nhau
        if row['sentence1'] == row['sentence2']:
            cleaned_df.at[index, 'score'] = 1
        else:
            # Tìm chỉ số của câu đảo ngược
            reversed_index = cleaned_df[
                (cleaned_df['sentence1'] == row['sentence2']) & (cleaned_df['sentence2'] == row['sentence1'])].index

            if not reversed_index.empty:
                # Đảm bảo rằng điểm số giữa hai dòng đảo ngược là giống nhau
                reversed_index = reversed_index[0]  # Chọn chỉ số đầu tiên
                cleaned_df.at[index, 'score'] = cleaned_df.at[reversed_index, 'score']

    return cleaned_df


if __name__ == '__main__':
    # Đọc dữ liệu từ file CSV
    df = pd.read_csv("./cleaned_silver_dataset.csv")
    # làm tròn score về thành 2 chữ số sau dấu phẩy
    df['score'] = df['score'].round(2)
    train_df, test_df = train_test_split(df, test_size=0.2, random_state=42)
    
    train_df.to_csv('train.csv', index=False)
    test_df.to_csv('validation.csv', index=False)
