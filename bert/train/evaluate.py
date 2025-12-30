import os
import shutil
import pandas as pd
from datasets import load_dataset
from sentence_transformers import SentenceTransformer
from sentence_transformers.similarity_functions import SimilarityFunction
from sentence_transformers.evaluation import EmbeddingSimilarityEvaluator

MODEL_NAMES = [
    'intfloat/multilingual-e5-base',
    'nampham1106/bkcare-embedding',
    "dangvantuan/vietnamese-embedding",
    "VoVanPhuc/sup-SimCSE-VietNamese-phobert-base",
    "keepitreal/vietnamese-sbert",
    "bkai-foundation-models/vietnamese-bi-encoder",
    "hiieu/halong_embedding",
    'huudan123/final-model-v1',
    "huudan123/model_stage4_latest",
]
DATASETS = ['STS-B', 'STS12', 'STS13', 'STS14', 'STS15', 'STS16', 'STS-Sickr']
OUTPUT_PATH = 'STS_output/'


def recreate_directory(path):
    if os.path.exists(path):
        shutil.rmtree(path)
    os.mkdir(path)


def evaluate_model_on_dataset(model_name, dataset_name, sentences1, sentences2, scores):
    print(f"Evaluating for dataset: {dataset_name} using model {model_name}")
    model = SentenceTransformer(model_name)
    evaluator = EmbeddingSimilarityEvaluator(
        sentences1=sentences1,
        sentences2=sentences2,
        scores=scores,
        main_similarity=SimilarityFunction.COSINE,
        name="sts-test",
    )
    output_dir = os.path.join(OUTPUT_PATH, dataset_name, model_name.split("/")[1])
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)  # Creates the directory if it doesn't exist
    evaluator(model, output_path=output_dir)


def extract_scores(dataset_name, model_name):
    model_path = os.path.join(OUTPUT_PATH, dataset_name, model_name.split("/")[1])
    csv_path = os.path.join(model_path, 'similarity_evaluation_sts-test_results.csv')
    if os.path.exists(csv_path):
        data = pd.read_csv(csv_path)
        cosine_pearson = data['cosine_pearson'].values[0]
        cosine_spearman = data['cosine_spearman'].values[0]
        return round(100 * cosine_pearson, 2), round(100 * cosine_spearman, 2)
    return None, None


def main():
    recreate_directory(OUTPUT_PATH)

    pearson_scores = {model: [] for model in MODEL_NAMES}
    spearman_scores = {model: [] for model in MODEL_NAMES}

    for dataset_name in DATASETS:
        os.mkdir(os.path.join(OUTPUT_PATH, dataset_name))
        sts_test = load_dataset("anti-ai/ViSTS", dataset_name)["test"]
        sentences1 = sts_test['sentence1']
        sentences2 = sts_test['sentence2']
        scores = [score / 5 for score in sts_test['score']]

        for model_name in MODEL_NAMES:
            evaluate_model_on_dataset(model_name, dataset_name, sentences1, sentences2, scores)
            pearson, spearman = extract_scores(dataset_name, model_name)
            pearson_scores[model_name].append(pearson)
            spearman_scores[model_name].append(spearman)

    df_pearson = pd.DataFrame(pearson_scores, index=DATASETS)
    df_spearman = pd.DataFrame(spearman_scores, index=DATASETS)
    df_pearson.loc['Mean'] = df_pearson.mean()
    df_spearman.loc['Mean'] = df_spearman.mean()

    df_pearson_transposed = df_pearson.T
    df_spearman_transposed = df_spearman.T

    print("Pearson Scores:\n", df_pearson_transposed)
    print("Spearman Scores:\n", df_spearman_transposed)


import numpy as np


def load_and_print_mean_scores(output_path=OUTPUT_PATH):
    datasets = ['STS-B', 'STS12', 'STS13', 'STS14', 'STS15', 'STS16', 'STS-Sickr']

    pearson_scores = {model: [] for model in MODEL_NAMES}
    spearman_scores = {model: [] for model in MODEL_NAMES}

    for dataset_name in datasets:
        for model_name in MODEL_NAMES:
            model_path = os.path.join(output_path, dataset_name, model_name.split("/")[1])
            csv_path = os.path.join(model_path, 'similarity_evaluation_sts-test_results.csv')
            print(csv_path)
            if os.path.exists(csv_path):
                try:
                    data = pd.read_csv(csv_path)
                    if data.empty:
                        raise ValueError("CSV file is empty.")
                    cosine_pearson = data['cosine_pearson'].values[0]
                    cosine_spearman = data['cosine_spearman'].values[0]
                    pearson_scores[model_name].append(round(100 * cosine_pearson, 2))
                    spearman_scores[model_name].append(round(100 * cosine_spearman, 2))
                except (pd.errors.EmptyDataError, ValueError) as e:
                    print(f"Error reading {csv_path}: {e}")
                    pearson_scores[model_name].append(np.nan)
                    spearman_scores[model_name].append(np.nan)
            else:
                # Add NaN for missing files to maintain length consistency
                pearson_scores[model_name].append(np.nan)
                spearman_scores[model_name].append(np.nan)

    df_pearson = pd.DataFrame(pearson_scores, index=datasets)
    df_spearman = pd.DataFrame(spearman_scores, index=datasets)

    df_pearson.loc['Mean'] = df_pearson.mean()
    df_spearman.loc['Mean'] = df_spearman.mean()
    df_pearson_transposed = df_pearson.T
    df_spearman_transposed = df_spearman.T

    # Adjust display options for better visibility
    pd.set_option('display.max_columns', None)
    pd.set_option('display.max_rows', None)
    pd.set_option('display.width', 1000)

    print("Pearson Scores (Mean):\n", df_pearson_transposed.to_markdown())
    print("Spearman Scores (Mean):\n", df_spearman_transposed.to_markdown())

    df_pearson_transposed.to_csv("pearson_scores.csv")
    df_spearman_transposed.to_csv("spearman_scores.csv")


def rename_all_subfolders(parent_directory, old_folder_name, new_folder_name):
    for root, dirs, files in os.walk(parent_directory):
        for dir_name in dirs:
            if dir_name == old_folder_name:
                old_folder_path = os.path.join(root, dir_name)
                new_folder_path = os.path.join(root, new_folder_name)

                os.rename(old_folder_path, new_folder_path)
                print(f"Đã đổi tên {old_folder_path} thành {new_folder_path}")


if __name__ == "__main__":
    load_and_print_mean_scores()
