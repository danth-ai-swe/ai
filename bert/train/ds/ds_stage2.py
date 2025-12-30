import pandas as pd
import random
from datasets import load_dataset, Dataset


# Hàm định dạng dataset
def format_dataset(data):
    list_data = {}
    label2string = {0: "entailment", 1: "neutral", 2: "contradiction"}
    for row in data:
        sent1 = row["premise"]
        sent2 = row["hypothesis"]
        add_to_samples(sent1, sent2, label2string[row["label"]], list_data)
        add_to_samples(sent2, sent1, label2string[row["label"]], list_data)

    anchors = []
    positives = []
    negatives = []

    for sent1, others in list_data.items():
        if len(others["entailment"]) > 0 and len(others["contradiction"]) > 0:
            anchor = sent1
            positive = random.choice(list(others["entailment"]))
            negative = random.choice(list(others["contradiction"]))

            anchors.append(anchor)
            positives.append(positive)
            negatives.append(negative)

            anchors.append(positive)
            positives.append(anchor)
            negatives.append(negative)

    data_dict = {
        "anchor": anchors,
        "positive": positives,
        "negative": negatives
    }
    return Dataset.from_dict(data_dict)


# Hàm thêm các mẫu vào list_data
def add_to_samples(sent1, sent2, label, list_data):
    if sent1 is None or sent2 is None or label is None:
        return
    if sent1 not in list_data:
        list_data[sent1] = {"contradiction": set(), "entailment": set(), "neutral": set()}
    list_data[sent1][label].add(sent2)


# Tải dataset
train_dataset = load_dataset("huudan123/stage22", split="train")
eval_dataset = load_dataset("huudan123/stage22", split="validation")

# Định dạng dataset
train_dataset = format_dataset(train_dataset)
eval_dataset = format_dataset(eval_dataset)

# Chuyển đổi Dataset sang Pandas DataFrame
train_df = pd.DataFrame(train_dataset)
eval_df = pd.DataFrame(eval_dataset)

# Lưu DataFrame thành file CSV
train_df.to_csv('train_dataset.csv', index=False)
eval_df.to_csv('eval_dataset.csv', index=False)
print(len(train_df), len(eval_df))
print("Dữ liệu đã được lưu vào các file CSV.")

import pandas as pd
from sklearn.model_selection import train_test_split

# Bước 1: Đọc các file CSV vào các DataFrame
df1 = pd.read_csv("./train_dataset.csv")
df2 = pd.read_csv("./eval_dataset.csv")

# Bước 2: Gộp các DataFrame lại với nhau
df = pd.concat([df1, df2], ignore_index=True)

# Bước 3: Chia dữ liệu thành tập train và test với tỷ lệ 8:2
train_df, test_df = train_test_split(df, test_size=0.2, random_state=42)

# Bước 4: Lưu các tập train và test ra thành 2 file CSV
train_df.to_csv('train.csv', index=False)
test_df.to_csv('validation.csv', index=False)

# Kiểm tra kết quả
print("Train set size:", len(train_df))
print("Test set size:", len(test_df))
print("Train set saved to 'train.csv'")
print("Test set saved to 'test.csv'")
