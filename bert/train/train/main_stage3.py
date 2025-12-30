import wandb
from datasets import load_dataset
from huggingface_hub import login
from sentence_transformers import SentenceTransformer, SentenceTransformerTrainer
from sentence_transformers.evaluation import EmbeddingSimilarityEvaluator
from sentence_transformers.losses import CosineSimilarityLoss
from sentence_transformers.training_args import SentenceTransformerTrainingArguments
from transformers import EarlyStoppingCallback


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
with wandb.init(project="model_stage3"):
    model = SentenceTransformer("huudan123/model_stage2")

    train_stage3 = load_dataset("huudan123/stage3", split="train")
    eval_stage3 = load_dataset("huudan123/stage3", split="validation")
    test_stage3 = load_dataset("huudan123/stage3", split="test")

    dev_evaluator, initial_score = evaluate_model(data=eval_stage3, model=model)
    wandb.log({"init_score": initial_score})

    args = SentenceTransformerTrainingArguments(
        output_dir="./output",
        overwrite_output_dir=True,
        num_train_epochs=15,
        per_device_train_batch_size=256,
        per_device_eval_batch_size=256,
        learning_rate=5e-5,
        fp16=True,
        warmup_ratio=0.1,
        gradient_checkpointing=True,
        logging_dir="./logs",
        logging_steps=500,
        save_strategy="epoch",
        eval_strategy="epoch",
        save_total_limit=3,
        load_best_model_at_end=True,
        metric_for_best_model="eval_loss",
        greater_is_better=False,
        push_to_hub=False,
        report_to="wandb",
        run_name="train3",
    )

    trainer = SentenceTransformerTrainer(
        args=args,
        model=model,
        train_dataset=train_stage3,
        eval_dataset=eval_stage3,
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

login(token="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")
model_final.push_to_hub("huudan123/model_stage3")
