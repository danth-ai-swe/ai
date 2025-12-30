from datasets import load_dataset, concatenate_datasets
from sentence_transformers import SentenceTransformer, SentenceTransformerTrainer
from sentence_transformers.evaluation import EmbeddingSimilarityEvaluator
from sentence_transformers.losses import CosineSimilarityLoss
from sentence_transformers.training_args import SentenceTransformerTrainingArguments
from transformers import EarlyStoppingCallback
import wandb
from huggingface_hub import login


def evaluate_model(data, model):
    evaluator = EmbeddingSimilarityEvaluator(
        sentences1=list(data['sentence1']),
        sentences2=list(data['sentence2']),
        scores=data['score'],
        name="sts-evaluator",
        show_progress_bar=True,
        batch_size=64
    )
    score = evaluator(model)
    return evaluator, score


wandb.login(key="d0bd8feffb75d506a2ae9f9daf23a193494b7053")
with wandb.init(project="final_model_main"):
    model = SentenceTransformer("huudan123/model_stage3_silver")

    eval_stage3 = load_dataset("huudan123/stage3", split="validation")
    train_stage3 = load_dataset("huudan123/stage3", split="train")
    test_stage3 = load_dataset("huudan123/stage3", split="test")

    train_stage4 = load_dataset("huudan123/stage4_silver", split="train")
    eval_stage4 = load_dataset("huudan123/stage4_silver", split="validation")

    combined_dataset = concatenate_datasets([train_stage3, train_stage4])
    combined_dataset2 = concatenate_datasets([eval_stage3, eval_stage4])

    # Trộn dữ liệu
    train_stage_main = combined_dataset.shuffle(seed=42)
    evalstage_main = combined_dataset2.shuffle(seed=42)

    dev_evaluator, initial_score = evaluate_model(data=eval_stage3, model=model)
    wandb.log({"init_score": initial_score})

    args = SentenceTransformerTrainingArguments(
        output_dir="./output",
        overwrite_output_dir=True,
        num_train_epochs=30,
        per_device_train_batch_size=128,
        per_device_eval_batch_size=128,
        learning_rate=2e-5,
        fp16=True,
        warmup_ratio=0.1,
        gradient_checkpointing=True,
        logging_dir="./logs",
        logging_steps=500,
        save_strategy="epoch",
        eval_strategy="epoch",
        save_total_limit=3,
        load_best_model_at_end=True,
        metric_for_best_model="eval_sts-evaluator_spearman_cosine",
        greater_is_better=True,
        push_to_hub=False,
        report_to="wandb",
        run_name="train_main",
    )

    trainer = SentenceTransformerTrainer(
        args=args,
        model=model,
        train_dataset=train_stage_main,
        eval_dataset=evalstage_main,
        loss=CosineSimilarityLoss(model),
        evaluator=dev_evaluator,
        callbacks=[EarlyStoppingCallback(early_stopping_patience=4)]
    )

    trainer.train()

    final_dir = "./final_output"
    model.save(final_dir)
    model_final = SentenceTransformer(final_dir)

    _, final_score = evaluate_model(data=test_stage3, model=model_final)
    wandb.log({"final_score": final_score})

model_final = SentenceTransformer(final_dir)
login(token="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")
model_final.push_to_hub("huudan123/final_model_main")
