import wandb
from datasets import load_dataset, Dataset
from huggingface_hub import login
from sentence_transformers import SentenceTransformer, SentenceTransformerTrainer, SimilarityFunction
from sentence_transformers.evaluation import EmbeddingSimilarityEvaluator
from sentence_transformers.losses import TripletLoss, \
    MultipleNegativesRankingLoss
from sentence_transformers.models import Pooling, Transformer
from sentence_transformers.training_args import BatchSamplers, SentenceTransformerTrainingArguments, \
    MultiDatasetBatchSamplers
from transformers import EarlyStoppingCallback


def create_datasets(train_triplets, eval_triplets):
    def create_dict_from_triplets(triplets):
        return {
            "anchor": [t[0] for t in triplets],
            "positive": [t[1] for t in triplets],
            "negative": [t[2] for t in triplets]
        }

    train_dataset = Dataset.from_dict(create_dict_from_triplets(train_triplets))
    eval_dataset = Dataset.from_dict(create_dict_from_triplets(eval_triplets))
    return train_dataset, eval_dataset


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
    )
    score = evaluator(model)
    return evaluator, score


wandb.login(key="d0bd8feffb75d506a2ae9f9daf23a193494b7053")
wandb.init(project="train1")
# 1. Load a model to finetune
word_embedding_model = Transformer("vinai/phobert-base-v2", max_seq_length=512)
pooling_model = Pooling(
    word_embedding_model.get_word_embedding_dimension(),
    pooling_mode_mean_tokens=True,
)
model = SentenceTransformer(modules=[word_embedding_model, pooling_model])
# 2. Load several Datasets to train with

train_stag1 = load_dataset("huudan123/stage1", split="train")
eval_stage1 = load_dataset("huudan123/stage1", split="validation")

# stage 2

train_stage2 = load_dataset("huudan123/stage2", split="train")
eval_stage2 = load_dataset("huudan123/stage2", split="validation")

# We can combine all datasets into a dictionary with dataset names to datasets
train_dataset = {
    "stage1": train_stag1,
    "stage2": train_stage2,
}

# We can use a dictionary for the evaluation dataset too, but we don't have to. We could also just use
# no evaluation dataset, or one dataset.
eval_dataset = {
    "stage1": eval_stage1,
    "stage2": eval_stage2,
}

# 4. Load several loss functions to train with
# (anchor, positive), (anchor, positive, negative)
loss_stage2 = MultipleNegativesRankingLoss(model)
# (sentence_A, sentence_B) + score
loss_stage1 = TripletLoss(model)

# Create a mapping with dataset names to loss functions, so the trainer knows which loss to apply where.
# Note that you can also just use one loss if all of your training/evaluation datasets use the same loss
losses = {
    "stage1": loss_stage1,
    "stage2": loss_stage2,
}
test_stage3 = load_dataset("huudan123/stage3", split="test")
eval_stage3 = load_dataset("huudan123/stage3", split="validation")
# ////////////////////////////////////////////////////////////////////////////////
dev_evaluator, score = evaluate_model(data=eval_stage3, model=model)
wandb.log({f"init_score": score})

output_dir = "./output"
log_dir = "./logs"
args = SentenceTransformerTrainingArguments(
    output_dir=output_dir,
    overwrite_output_dir=True,
    num_train_epochs=10,
    per_device_train_batch_size=16,
    per_device_eval_batch_size=16,
    learning_rate=2e-5,
    fp16=True,
    bf16=False,
    lr_scheduler_type="cosine_with_restarts",
    warmup_ratio=0.1,
    gradient_accumulation_steps=5,
    gradient_checkpointing=True,
    logging_dir=log_dir,
    logging_steps=500,
    save_strategy="steps",
    save_steps=1000,
    evaluation_strategy="steps",
    eval_steps=1000,
    save_total_limit=1,
    load_best_model_at_end=True,
    metric_for_best_model="eval_loss",
    greater_is_better=True,
    push_to_hub=False,
    report_to="wandb",
    run_name="nli-v2",
    batch_sampler=BatchSamplers.NO_DUPLICATES,
    multi_dataset_batch_sampler=MultiDatasetBatchSamplers.PROPORTIONAL,
)

# 5. Define a simple trainer, although it's recommended to use one with args & evaluators
trainer = SentenceTransformerTrainer(
    args=args,
    model=model,
    train_dataset=train_dataset,
    eval_dataset=eval_dataset,
    loss=losses,
    evaluator=dev_evaluator,
    callbacks=[EarlyStoppingCallback(early_stopping_patience=5)]
)
trainer.train()
wandb.finish()
final_dir = "./final_output"
model.save(final_dir)
model_final = SentenceTransformer(final_dir)
_, score = evaluate_model(data=test_stage3, model=model_final)
wandb.log({f"final_score": score})
login(token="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")
model_final.push_to_hub("huudan123/stage1_2")
