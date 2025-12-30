import pandas as pd
from datasets import load_dataset, Dataset


def format_dataset(data):
    list_data = {}

    def add_to_samples(sent1, sent2, label, list_data):
        if sent1 is None or sent2 is None or label is None:
            return
        if sent1 not in list_data:
            list_data[sent1] = {"contradiction": set(), "entailment": set(), "neutral": set()}
        list_data[sent1][label].add(sent2)

    for row in data:
        sent1 = row["premise"]
        sent2 = row["hypothesis"]
        label = row["label"]
        add_to_samples(sent1, sent2, label, list_data)
        add_to_samples(sent2, sent1, label, list_data)

    anchors, positives, negatives = [], [], []

    for sent1, others in list_data.items():
        if len(others["entailment"]) > 0 and len(others["contradiction"]) > 0:
            anchor = sent1
            for posi in others["entailment"]:
                for nega in others["contradiction"]:
                    anchors.append(anchor)
                    positives.append(posi)
                    negatives.append(nega)
        if len(others["neutral"]) > 0 and len(others["contradiction"]) > 0:
            anchor = sent1
            for posi in others["neutral"]:
                for nega in others["contradiction"]:
                    anchors.append(anchor)
                    positives.append(posi)
                    negatives.append(nega)

    return Dataset.from_dict({
        "anchor": anchors,
        "positive": positives,
        "negative": negatives
    })


# Load datasets
train_dataset = load_dataset("huudan123/stage22", split="train")
eval_dataset = load_dataset("huudan123/stage22", split="validation")

# Format datasets
train_dataset = format_dataset(train_dataset)
eval_dataset = format_dataset(eval_dataset)

# Convert Datasets to Pandas DataFrames
train_df = pd.DataFrame(train_dataset)
eval_df = pd.DataFrame(eval_dataset)

# Save DataFrames to CSV files
train_df.to_csv('train_dataset.csv', index=False)
eval_df.to_csv('eval_dataset.csv', index=False)

print(f"Train dataset size: {len(train_df)}")
print(f"Evaluation dataset size: {len(eval_df)}")
print("Data has been saved to CSV files.")
