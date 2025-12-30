import math
import random

import pandas as pd
import tqdm
from datasets import load_dataset, Dataset
from elasticsearch import Elasticsearch
from sentence_transformers import SentenceTransformer, CrossEncoder, InputExample
from huggingface_hub import login
from sentence_transformers.cross_encoder.evaluation import CECorrelationEvaluator
from torch.utils.data import DataLoader


def fine_tune_cross_encoder():
    train_dataset = load_dataset("huudan123/stage4_gold", split="train")
    validation_dataset = load_dataset("huudan123/stage4_gold", split="validation")
    gold_samples = [
        InputExample(texts=[sentence1, sentence2], label=data["score"])
        for data in train_dataset
        for sentence1, sentence2 in [(data["sentence1"], data["sentence2"]), (data["sentence2"], data["sentence1"])]
    ]
    train_dataloader = DataLoader(gold_samples, shuffle=True, batch_size=16)
    cross_encoder = CrossEncoder("itdainb/PhoRanker", num_labels=1)
    sentence_pairs = []
    for data in validation_dataset:
        sentence_pair = [data["sentence1"], data["sentence2"]]
        sentence_pairs.append(sentence_pair)

    scores = []
    for data in validation_dataset:
        score = data["score"]
        scores.append(score)

    evaluator = CECorrelationEvaluator(
        sentence_pairs=sentence_pairs,
        scores=scores,
        name="sts-dev"
    )

    warmup_steps = math.ceil(len(train_dataloader) * 3 * 0.1)  # 10% dữ liệu train cho warm-up
    output_dir = "./cross_encoder"
    cross_encoder.fit(
        train_dataloader=train_dataloader,
        evaluator=evaluator,
        epochs=3,
        warmup_steps=warmup_steps,
        output_path=output_dir
    )
    cross_encoder.save(output_dir)
    return output_dir


def push_cross_encoder_to_hub(output_dir):
    model_final = SentenceTransformer(output_dir)
    login(token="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")
    model_final.push_to_hub("huudan123/stage4")


def push_cross_encoder_to_hub2(output_dir):
    from transformers import AutoModelForCausalLM, AutoTokenizer
    model = AutoModelForCausalLM.from_pretrained(output_dir)
    tokenizer = AutoTokenizer.from_pretrained(output_dir)
    login(token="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")
    model.push_to_hub("huudan123/stage4_2")
    tokenizer.push_to_hub("huudan123/stage4_2")


def main():
    encoder = fine_tune_cross_encoder()
    push_cross_encoder_to_hub(encoder)


if __name__ == "__main__":
    main()
