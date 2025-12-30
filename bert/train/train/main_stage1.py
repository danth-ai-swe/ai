import wandb
from datasets import load_dataset, Dataset
from huggingface_hub import login
from sentence_transformers import SentenceTransformer, SentenceTransformerTrainer, SimilarityFunction
from sentence_transformers.evaluation import EmbeddingSimilarityEvaluator
from sentence_transformers.losses import TripletLoss
from sentence_transformers.models import Pooling, Transformer
from sentence_transformers.training_args import BatchSamplers, SentenceTransformerTrainingArguments, \
    MultiDatasetBatchSamplers
from transformers import EarlyStoppingCallback


def evaluate_model(data, model):
    sentences1 = data['sentence1']
    sentences2 = data['sentence2']
    scores = data['score']

    evaluator = EmbeddingSimilarityEvaluator(
        sentences1=list(sentences1),
        sentences2=list(sentences2),
        scores=scores,
        main_similarity=SimilarityFunction.COSINE,
        name=f"sts-evaluator",
        batch_size=64,
        show_progress_bar=True,

    )
    score = evaluator(model)
    return evaluator, score


wandb.login(key="d0bd8feffb75d506a2ae9f9daf23a193494b7053")
wandb.init(project="model_stage1")
word_embedding_model = Transformer("vinai/phobert-base-v2", max_seq_length=512)
pooling_model = Pooling(
    word_embedding_model.get_word_embedding_dimension(),
    pooling_mode_mean_tokens=True,
)
model = SentenceTransformer(modules=[word_embedding_model, pooling_model])

train_stage1 = load_dataset("huudan123/stage1", split="train")
eval_stage1 = load_dataset("huudan123/stage1", split="validation")

loss_stage1 = TripletLoss(model)

test_stage3 = load_dataset("huudan123/stage3", split="test")
eval_stage3 = load_dataset("huudan123/stage3", split="validation")
dev_evaluator, score = evaluate_model(data=eval_stage3, model=model)
wandb.log({f"init_score": score})

output_dir = "./output"
log_dir = "./logs"
args = SentenceTransformerTrainingArguments(
    output_dir="./output",
    overwrite_output_dir=True,
    num_train_epochs=15,
    per_device_train_batch_size=128,
    per_device_eval_batch_size=128,
    learning_rate=5e-5,
    fp16=True,
    warmup_ratio=0.1,
    gradient_checkpointing=True,
    logging_dir="./logs",
    logging_steps=500,
    save_strategy="epoch",
    eval_strategy="epoch",
    save_total_limit=2,
    load_best_model_at_end=True,
    metric_for_best_model="eval_loss",
    greater_is_better=False,
    push_to_hub=False,
    report_to="wandb",
    run_name="train1",
)

trainer = SentenceTransformerTrainer(
    args=args,
    model=model,
    train_dataset=train_stage1,
    eval_dataset=eval_stage1,
    loss=loss_stage1,
    evaluator=dev_evaluator,
    callbacks=[EarlyStoppingCallback(early_stopping_patience=4)]
)
trainer.train()
wandb.finish()
final_dir = "./final_output"
model.save(final_dir)
model_final = SentenceTransformer(final_dir)
_, score = evaluate_model(data=test_stage3, model=model_final)
wandb.log({f"final_score": score})
login(token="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")
model_final.push_to_hub("huudan123/model_stage1")
