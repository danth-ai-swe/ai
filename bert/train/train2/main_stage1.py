import wandb
from datasets import load_dataset
from huggingface_hub import login
from sentence_transformers import SentenceTransformer, SentenceTransformerTrainer, SimilarityFunction
from sentence_transformers.evaluation import EmbeddingSimilarityEvaluator
from sentence_transformers.losses import TripletLoss
from sentence_transformers.models import Pooling, Transformer
from sentence_transformers.training_args import SentenceTransformerTrainingArguments
from transformers import EarlyStoppingCallback


def evaluate_model(data, model):
    evaluator = EmbeddingSimilarityEvaluator(
        sentences1=list(data['sentence1']),
        sentences2=list(data['sentence2']),
        scores=data['score'],
        main_similarity=SimilarityFunction.COSINE,
        name="sts-evaluator",
        batch_size=128,  # Increased batch size for evaluation
        show_progress_bar=True,
    )
    score = evaluator(model)
    return evaluator, score


wandb.login(key="d0bd8feffb75d506a2ae9f9daf23a193494b7053")
with wandb.init(project="model_stage1_latest", config={"dataset_size": 127000}):
    word_embedding_model = Transformer("vinai/phobert-base-v2", max_seq_length=256)  # Reduced max_seq_length
    pooling_model = Pooling(
        word_embedding_model.get_word_embedding_dimension(),
        pooling_mode_mean_tokens=True,
    )
    model = SentenceTransformer(modules=[word_embedding_model, pooling_model])

    train_stage1 = load_dataset("huudan123/stage1", split="train")
    eval_stage1 = load_dataset("huudan123/stage1", split="validation")
    test_stage3 = load_dataset("huudan123/stage3", split="test")
    eval_stage3 = load_dataset("huudan123/stage3", split="validation")

    loss_stage1 = TripletLoss(model)

    dev_evaluator, initial_score = evaluate_model(data=eval_stage3, model=model)
    wandb.log({"init_score": initial_score})

    args = SentenceTransformerTrainingArguments(
        output_dir="./output",
        overwrite_output_dir=True,
        num_train_epochs=10,  # Reduced epochs
        per_device_train_batch_size=64,  # Adjusted batch size
        per_device_eval_batch_size=128,
        learning_rate=2e-5,  # Adjusted learning rate
        fp16=True,
        warmup_ratio=0.1,
        gradient_checkpointing=True,
        logging_dir="./logs",
        logging_steps=250,  # More frequent logging
        save_strategy="epoch",
        eval_strategy="steps",  # Evaluate more frequently
        eval_steps=1000,  # Evaluate every 1000 steps
        save_total_limit=3,
        load_best_model_at_end=True,
        metric_for_best_model="eval_sts-evaluator_spearman_cosine",  # Changed metric
        greater_is_better=True,
        push_to_hub=False,
        report_to="wandb",
        run_name="train1_optimized",
        weight_decay=0.01,  # Added L2 regularization
    )

    trainer = SentenceTransformerTrainer(
        args=args,
        model=model,
        train_dataset=train_stage1,
        eval_dataset=eval_stage1,
        loss=loss_stage1,
        evaluator=dev_evaluator,
        callbacks=[EarlyStoppingCallback(early_stopping_patience=3)]  # Reduced patience
    )

    trainer.train()

    final_dir = "./final_output"
    model.save(final_dir)
    model_final = SentenceTransformer(final_dir)

    _, final_score = evaluate_model(data=test_stage3, model=model_final)
    wandb.log({"final_score": final_score})

login(token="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")
model_final.push_to_hub("huudan123/model_stage1_latest")
