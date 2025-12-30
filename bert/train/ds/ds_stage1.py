import pandas as pd
from datasets import load_dataset


def load_and_clean_data(dataset_name, split):
    dataset = load_dataset(dataset_name, split=split)

    def clean_triplet(anchor, positive, negative):
        if anchor is None or positive is None or negative is None:
            return None
        return (anchor, positive, negative)

    triplets = [clean_triplet(a, p, n) for a, p, n in zip(dataset['anchor'], dataset['positive'], dataset['negative'])]
    cleaned_triplets = [t for t in triplets if t is not None]

    # Chuyển đổi thành DataFrame của pandas
    df = pd.DataFrame(cleaned_triplets, columns=['anchor', 'positive', 'negative'])

    # Lưu vào file CSV
    df.to_csv('cleaned_triplets.csv', index=False)

    return df


# Gọi hàm và lưu dữ liệu vào CSV
dataset_name = "huudan123/stage1"  # Thay thế bằng tên dataset của bạn
split = 'train'  # Hoặc 'validation', 'test' tùy thuộc vào dataset
load_and_clean_data(dataset_name, split)
