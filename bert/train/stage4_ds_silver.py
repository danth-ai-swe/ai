import random

import pandas as pd
import tqdm
from datasets import load_dataset, Dataset
from elasticsearch import Elasticsearch, helpers
from sentence_transformers import CrossEncoder, InputExample


def label_silver_dataset(top_k):
    print("1. Khởi tạo Elasticsearch")
    es = Elasticsearch(hosts=["https://p2mnkumc3n:vr30rly3io@st-hcmuaf-edu-988838086.us-east-1.bonsaisearch.net:443"])

    print("2. Tải dataset và khởi tạo CrossEncoder")
    cross_encoder = CrossEncoder("huudan123/stage4_cross_v1")
    train_dataset = load_dataset("huudan123/stage4_gold", split="train")
    gold_samples = [
                       InputExample(texts=[data["sentence1"], data["sentence2"]], label=data["score"])
                       for data in train_dataset
                   ] + [
                       InputExample(texts=[data["sentence2"], data["sentence1"]], label=data["score"])
                       for data in train_dataset
                   ]

    print("3. Thu thập các câu duy nhất")
    unique_sentences = set()
    for sample in gold_samples:
        unique_sentences.update(sample.texts)

    print("4. Tạo ánh xạ từ câu đến chỉ mục")
    sent2idx = {sentence: str(idx) for idx, sentence in enumerate(unique_sentences)}

    print("5. Tìm các cặp câu trùng lặp trong gold_samples")
    duplicates = set((sent2idx[data.texts[0]], sent2idx[data.texts[1]]) for data in gold_samples)

    print("6. Cấu hình và đánh chỉ mục Elasticsearch")
    es.indices.create(index="stsb", ignore=[400])
    bulk_data = []
    for sent, idx in sent2idx.items():
        bulk_data.append({
            "_index": "stsb",
            "_id": idx,
            "_source": {"sent": sent}
        })

    # Sử dụng Bulk API để gửi dữ liệu
    helpers.bulk(es, bulk_data)

    print("7. Tạo silver data")
    silver_data = []
    progress = tqdm.tqdm(unit="docs", total=len(sent2idx))

    for sent, idx in sent2idx.items():
        # Tìm kiếm top-k câu tương tự
        res = es.search(index="stsb", body={"query": {"match": {"sent": sent}}}, size=top_k)
        progress.update(1)

        for hit in res["hits"]["hits"]:
            if idx != hit["_id"] and (idx, hit["_id"]) not in set(duplicates):
                silver_data.append((sent, hit["_source"]["sent"]))
                duplicates.add((idx, hit["_id"]))

    progress.reset()
    progress.close()
    random.shuffle(silver_data)

    print("8. Dự đoán điểm tương đồng cho silver data")
    formatted_data = [[data[0], data[1]] for data in silver_data]
    silver_scores = cross_encoder.predict(formatted_data)

    print("9. Tạo Dataset và lưu vào CSV")
    silver_samples = Dataset.from_dict({
        "sentence1": [data[0] for data in silver_data],
        "sentence2": [data[1] for data in silver_data],
        "score": silver_scores,
    })

    df = pd.DataFrame(silver_samples)
    df.to_csv('silver_dataset.csv', index=False)


def main():
    print("Chạy hàm label_silver_dataset")
    label_silver_dataset(top_k=10)


if __name__ == "__main__":
    main()
