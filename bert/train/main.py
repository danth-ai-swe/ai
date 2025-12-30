import wandb
from datasets import load_dataset
from huggingface_hub import login
from sentence_transformers import SentenceTransformer, SentenceTransformerTrainer
from sentence_transformers.evaluation import EmbeddingSimilarityEvaluator
from sentence_transformers.losses import CoSENTLoss, TripletLoss, CachedMultipleNegativesRankingLoss
from sentence_transformers.models import Pooling, Transformer
from sentence_transformers.training_args import BatchSamplers, SentenceTransformerTrainingArguments, \
    MultiDatasetBatchSamplers
from transformers import EarlyStoppingCallback


def evaluate_model(data, model):
    evaluator = EmbeddingSimilarityEvaluator(
        sentences1=list(data['sentence1']),
        sentences2=list(data['sentence2']),
        scores=data['score'],
        name="sts-evaluator"
    )
    score = evaluator(model)
    return evaluator, score


def load_datasets():
    datasets = {}
    for stage in range(1, 4):
        datasets[f'train_stage{stage}'] = load_dataset(f"huudan123/stage{stage}", split="train")
        datasets[f'eval_stage{stage}'] = load_dataset(f"huudan123/stage{stage}", split="validation")
    datasets['test_stage3'] = load_dataset("huudan123/stage3", split="test")
    return datasets


def create_model():
    word_embedding_model = Transformer("vinai/phobert-base-v2", max_seq_length=512)
    pooling_model = Pooling(
        word_embedding_model.get_word_embedding_dimension(),
        pooling_mode_mean_tokens=True,
    )
    return SentenceTransformer(modules=[word_embedding_model, pooling_model])


def create_losses(model):
    return {
        "stage1": TripletLoss(model),
        "stage2": CachedMultipleNegativesRankingLoss(model),
        "stage3": CoSENTLoss(model)
    }


def create_training_args():
    return SentenceTransformerTrainingArguments(
        output_dir="./output",
        overwrite_output_dir=True,
        num_train_epochs=5,  # Giảm từ 10 xuống 5
        per_device_train_batch_size=32,  # Tăng từ 16 lên 32
        per_device_eval_batch_size=32,  # Tăng từ 16 lên 32
        learning_rate=2e-5,  # Giữ nguyên
        fp16=True,
        lr_scheduler_type="linear",  # Thay đổi từ "cosine_with_restarts" sang "linear"
        warmup_ratio=0.1,  # Giữ nguyên
        gradient_accumulation_steps=2,  # Giảm từ 5 xuống 2
        gradient_checkpointing=True,
        logging_dir="./logs",
        logging_steps=100,  # Giảm từ 500 xuống 100
        save_strategy="steps",  # Thay đổi từ "epoch" sang "steps"
        save_steps=1000,  # Thêm mới
        evaluation_strategy="steps",  # Thay đổi từ "epoch" sang "steps"
        eval_steps=1000,  # Thêm mới
        save_total_limit=3,  # Tăng từ 1 lên 3
        load_best_model_at_end=True,
        metric_for_best_model="eval_loss",
        greater_is_better=False,  # Thay đổi từ True sang False
        push_to_hub=False,
        report_to="wandb",
        run_name="vietnamese-sbert-v1",
        batch_sampler=BatchSamplers.NO_DUPLICATES,
        multi_dataset_batch_sampler=MultiDatasetBatchSamplers.PROPORTIONAL,
    )


def main():
    wandb.login(key="d0bd8feffb75d506a2ae9f9daf23a193494b7053")
    wandb.init(project="train_1_2_3")

    datasets = load_datasets()
    model = create_model()

    dev_evaluator, init_score = evaluate_model(data=datasets['eval_stage3'], model=model)
    wandb.log({"init_score": init_score})

    losses = create_losses(model)
    args = create_training_args()

    trainer = SentenceTransformerTrainer(
        args=args,
        model=model,
        train_dataset={f"stage{i}": datasets[f'train_stage{i}'] for i in range(1, 4)},
        eval_dataset={f"stage{i}": datasets[f'eval_stage{i}'] for i in range(1, 4)},
        loss=losses,
        evaluator=dev_evaluator,
        callbacks=[EarlyStoppingCallback(early_stopping_patience=4)]
    )

    trainer.train()
    wandb.finish()

    final_dir = "./final_output"
    model.save(final_dir)
    model_final = SentenceTransformer(final_dir)
    _, final_score = evaluate_model(data=datasets['test_stage3'], model=model_final)
    wandb.log({"final_score": final_score})

    login(token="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")
    model_final.push_to_hub("huudan123/stage_1_2_3")


if __name__ == "__main__":
    main()
