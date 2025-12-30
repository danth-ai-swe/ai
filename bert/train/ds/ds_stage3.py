import pandas as pd
from datasets import load_dataset, Dataset


def load_datasets():
    train_dataset = load_dataset("huudan123/stage3", split="train")
    eval_dataset = load_dataset("huudan123/stage3", split="validation")
    test_dataset = load_dataset("huudan123/stage3", split="test")
    return train_dataset, eval_dataset, test_dataset


def prepare_gold_samples(dataset):
    sentence1_list = []
    sentence2_list = []
    scores = []

    for data in dataset:
        sentence1 = data["sentence1"]
        sentence2 = data["sentence2"]
        score = data["score"]

        # Lưu các cặp câu và điểm số vào các danh sách tương ứng
        sentence1_list.append(sentence1)
        sentence2_list.append(sentence2)
        scores.append(score)

        # Thêm cặp câu đảo ngược
        sentence1_list.append(sentence2)
        sentence2_list.append(sentence1)
        scores.append(score)

    # Tạo đối tượng Dataset từ các danh sách
    gold_samples_dataset = Dataset.from_dict({
        "sentence1": sentence1_list,
        "sentence2": sentence2_list,
        "score": scores
    })

    return gold_samples_dataset


def save_to_csv(dataset, filename):
    df = pd.DataFrame(dataset)
    df.to_csv(filename, index=False)


if __name__ == "__main__":
    train_dataset, eval_dataset, test_dataset = load_datasets()

    # Prepare gold samples for each dataset
    train_gold_samples = prepare_gold_samples(train_dataset)
    eval_gold_samples = prepare_gold_samples(eval_dataset)
    test_gold_samples = prepare_gold_samples(test_dataset)

    # Save datasets to CSV files
    save_to_csv(train_gold_samples, "train_gold_samples.csv")
    save_to_csv(eval_gold_samples, "eval_gold_samples.csv")
    save_to_csv(test_gold_samples, "test_gold_samples.csv")
