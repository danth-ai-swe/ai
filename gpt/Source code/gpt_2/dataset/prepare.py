import json
import os
import pickle

from deep_translator import GoogleTranslator

from utils import add_special_tokens

dm_single_close_quote = '\u2019'  # unicode
dm_double_close_quote = '\u201d'
END_TOKENS = ['.', '!', '?', '...', "'", "`", '"',
              dm_single_close_quote, dm_double_close_quote, ")"]


def fix_missing_period(line):
    if "@highlight" in line:
        return line
    if line == "":
        return line
    if line[-1] in END_TOKENS:
        return line
    return line + " ."


def get_art_abs(lines):
    lines = [' '.join(line.strip().split()) for line in lines]
    lines = [fix_missing_period(line) for line in lines]
    article_lines = []
    highlights = []
    next_is_highlight = False
    for idx, line in enumerate(lines):
        if line == "":
            continue
        elif line.startswith("@highlight"):
            next_is_highlight = True
        elif next_is_highlight:
            highlights.append(line)
        else:
            article_lines.append(line)
    return ' '.join(article_lines), ' '.join(highlights)


def write_json(i, article, abstract, type):
    directory = "./CNN/gpt2_1024_data/"
    if type is not None and type == "vi":
        directory = "./CNN_VI/gpt2_1024_data/"
    if not os.path.exists(directory):
        os.makedirs(directory)
    file = directory + str(i) + ".json"
    js_example = {}
    js_example['id'] = i
    js_example['article'] = article
    js_example['abstract'] = abstract
    with open(file, 'w') as f:
        json.dump(js_example, f, ensure_ascii=False)


from html import unescape
import re


def cleaning_input(input_text):
    from html import unescape
    text = str(input_text)
    text = re.sub(r'\n\s*\n', '\n', text)
    text = re.sub(r'[ ]+', ' ', text)
    text = re.sub(r'\.{2,}', '.', text)
    text = re.sub(r',{2,}', ',', text)
    text = re.sub(r'-{2,}', '-', text)
    text = re.sub(r'_{2,}', '_', text)
    text = re.sub(r'!{2,}', '!', text)
    text = re.sub(r'\?{2,}', '?', text)
    text = re.sub(r'(\d)([A-Za-z])', r'\1 \2', text)
    text = re.sub(r'([A-Za-z])(\d)', r'\1 \2', text)
    text = unescape(text)
    text = re.sub(r'[^\w\s\[\]\(\)\$\\.\n\/:#<>{},_"!@\\-\\*=\\]', '', text)
    text = re.sub(r'\s+', ' ', text)
    return text


from retrying import retry
import time


# Hàm để kiểm tra xem có nên thử lại hay không
def should_retry(exception):
    return isinstance(exception, (ConnectionError, TimeoutError))


@retry(retry_on_exception=should_retry, wait_exponential_multiplier=1000, wait_exponential_max=10000,
       stop_max_attempt_number=5)
def translate_text_batch(content):
    return GoogleTranslator(source='en', target='vi').translate_batch(content)


def translate(file_name):
    with open(file_name, 'r', encoding='utf-8') as file:
        content = file.read()
    content = content.split("@highlight")
    content = [cleaning_input(c) for c in content]

    try:
        c_new = translate_text_batch(content)
    except Exception as e:
        print(f"Error: {e}")
        c_new = content
    content_new = "\n\n@highlight\n\n".join(c_new)
    return content_new


def clean(file_name):
    with open(file_name, 'r', encoding='utf-8') as file:
        content = file.read()
    content = content.split("@highlight")
    for i in range(len(content)):
        content[i] = cleaning_input(content[i])
    content_new = "\n\n@highlight\n\n".join(content)
    return content_new


def main(file_names, directory, type):
    tokenizer = add_special_tokens(type)
    print("Execution Started...")
    train_ids = []
    file_id_map = {}
    i = 0
    for file in file_names:
        file = os.path.join(os.getcwd(), directory, file)
        if type is not None and type == "vi":
            s = translate(file)
        else:
            s = clean(file)
        lines = s.split('\n\n')
        article, abstract = get_art_abs(lines)
        article, abstract = tokenizer.encode(article), tokenizer.encode(abstract)
        if len(article) > 0 and len(abstract) > 0 and (len(article) + len(abstract)) <= 1023:
            train_ids.append(i)
            write_json(i, article, abstract, type)
            file_id_map[i] = os.path.basename(file).replace('.story', '')
            i += 1
            print(i)
            if i % 100 == 0:
                print(i, " files written")
    if type is not None and type == "vi":
        os.chdir('./CNN_VI/')
    else:
        os.chdir('./CNN/')
    x, y = int(len(train_ids) * 0.8), int(len(train_ids) * 0.9)
    valid_ids = train_ids[x:y]
    test_ids = train_ids[y:]
    train_ids = train_ids[:x]
    with open("ids.json", 'w') as f:
        js = {}
        js['train_ids'] = train_ids
        js['valid_ids'] = valid_ids
        js['test_ids'] = test_ids
        json.dump(js, f)

    print("saving file_id_map...")
    file_name5 = "file_id_map.pickle"
    with open(file_name5, 'wb') as f:
        pickle.dump(file_id_map, f)
    print("file_id_map saved.")


if __name__ == '__main__':
    start = time.time()
    with open("CNN_file_size.pickle", 'rb') as f:
        file_sizes = pickle.load(f)
    file_names = [file for file, size in file_sizes.items() if size <= 1023][:5000]
    directory = "cnn_stories_tokenized"
    type = "vi"
    main(file_names, directory, type)
    print("total_time_taken: ", (time.time() - start) / 60, " minutes")
