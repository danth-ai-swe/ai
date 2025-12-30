import wandb
from datasets import load_dataset, concatenate_datasets
from huggingface_hub import login
from sentence_transformers import SentenceTransformer, SentenceTransformerTrainer
from sentence_transformers.evaluation import EmbeddingSimilarityEvaluator
from sentence_transformers.losses import CosineSimilarityLoss
from sentence_transformers.training_args import SentenceTransformerTrainingArguments
from transformers import EarlyStoppingCallback
from torch.optim import AdamW
from torch.optim.lr_scheduler import StepLR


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
with wandb.init(project="model_stage4"):
    model = SentenceTransformer("huudan123/model_stage3")

    eval_stage3 = load_dataset("huudan123/stage3", split="validation")
    test_stage3 = load_dataset("huudan123/stage3", split="test")

    train_ds_stage4 = load_dataset("huudan123/stage4_silver_new", split="train")
    eval_ds_stage4 = load_dataset("huudan123/stage4_silver_new", split="validation")

    # Gradual fine-tuning: Mix a small portion of Silver data with Gold data
    train_ds_gold = load_dataset("huudan123/stage3", split="train")
    train_ds_mixed = concatenate_datasets([train_ds_gold, train_ds_stage4.select(range(len(train_ds_gold)))])

    dev_evaluator, initial_score = evaluate_model(data=eval_stage3, model=model)
    wandb.log({"init_score": initial_score})

    args = SentenceTransformerTrainingArguments(
        output_dir="./output",
        overwrite_output_dir=True,
        num_train_epochs=30,
        per_device_train_batch_size=256,
        per_device_eval_batch_size=256,
        learning_rate=2e-6,  # Reduced learning rate for fine-tuning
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
        run_name="train4",
        # Add L2 regularization
        weight_decay=0.01,
    )

    # Custom optimizer with lower learning rate
    optimizer = AdamW(model.parameters(), lr=2e-6, weight_decay=0.01)

    # Learning rate scheduler
    scheduler = StepLR(optimizer, step_size=5, gamma=0.9)

    trainer = SentenceTransformerTrainer(
        args=args,
        model=model,
        train_dataset=train_ds_mixed,  # Use mixed dataset
        eval_dataset=eval_ds_stage4,
        loss=CosineSimilarityLoss(model),
        evaluator=dev_evaluator,
        optimizer=optimizer,
        lr_scheduler=scheduler,
        callbacks=[EarlyStoppingCallback(early_stopping_patience=10)]
    )

    trainer.train()

    final_dir = "./final_output"
    model.save(final_dir)
    model_final = SentenceTransformer(final_dir)

    _, final_score = evaluate_model(data=test_stage3, model=model_final)
    wandb.log({"final_score": final_score})

login(token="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")
model_final.push_to_hub("huudan123/model_stage4")
