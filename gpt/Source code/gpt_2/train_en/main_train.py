import time
from types import SimpleNamespace

from transformers import GPT2LMHeadModel,GPT2Config
from huggingface_hub import login

# https://drive.google.com/uc?export=download&id=1HTe7H7XqaE0MaO8mOckXQyTIkvU9DT2z
from urllib.request import urlopen
from zipfile import ZipFile

import os
import json
from torch.utils.data import Dataset
import random
from tqdm import tqdm, trange
from datetime import datetime
import numpy as np
from transformers import AdamW, GPT2Tokenizer, get_linear_schedule_with_warmup
from torch.utils.tensorboard import SummaryWriter
from torch.nn import CrossEntropyLoss
import torch.nn.functional as F
from torch.utils.data import DataLoader, RandomSampler, SequentialSampler
import torch
import wandb


def add_special_tokens():
    """ Returns GPT2 tokenizer after adding separator and padding tokens """
    tokenizer = GPT2Tokenizer.from_pretrained('gpt2')
    special_tokens = {'pad_token': '<|pad|>', 'sep_token': '<|sep|>'}
    tokenizer.add_special_tokens(special_tokens)
    return tokenizer


def set_seed(args):
    random.seed(args.seed)
    np.random.seed(args.seed)
    torch.manual_seed(args.seed)
    if args.n_gpu > 0:
        torch.cuda.manual_seed_all(args.seed)


def top_k_top_p_filtering(logits, top_k=0, top_p=0.0, filter_value=-float('Inf')):
    """ Filter a distribution of logits using top-k and/or nucleus (top-p) filtering
        Args:
            logits: logits distribution shape (vocabulary size)
            top_k > 0: keep only top k tokens with highest probability (top-k filtering).
            top_p > 0.0: keep the top tokens with cumulative probability >= top_p (nucleus filtering).
                Nucleus filtering is described in Holtzman et al. (http://arxiv.org/abs/1904.09751)
        From: https://gist.github.com/thomwolf/1a5a29f6962089e871b94cbd09daf317
    """
    assert logits.dim() == 1  # batch size 1 for now - could be updated for more but the code would be less clear
    top_k = min(top_k, logits.size(-1))  # Safety check
    if top_k > 0:
        # Remove all tokens with a probability less than the last token of the top-k
        indices_to_remove = logits < torch.topk(logits, top_k)[0][..., -1, None]
        logits[indices_to_remove] = filter_value

    if top_p > 0.0:
        sorted_logits, sorted_indices = torch.sort(logits, descending=True)
        cumulative_probs = torch.cumsum(F.softmax(sorted_logits, dim=-1), dim=-1)

        # Remove tokens with cumulative probability above the threshold
        sorted_indices_to_remove = cumulative_probs > top_p
        # Shift the indices to the right to keep also the first token above the threshold
        sorted_indices_to_remove[..., 1:] = sorted_indices_to_remove[..., :-1].clone()
        sorted_indices_to_remove[..., 0] = 0

        indices_to_remove = sorted_indices[sorted_indices_to_remove]
        logits[indices_to_remove] = filter_value
    return logits


def sample_seq(model, context, length, device, temperature=1, top_k=0, top_p=0.0):
    """ Generates a sequence of tokens 
        Args:
            model: gpt/gpt2 model
            context: tokenized text using gpt/gpt2 tokenizer
            length: length of generated sequence.
            device: torch.device object.
            temperature >0: used to control the randomness of predictions by scaling the logits before applying softmax.
            top_k > 0: keep only top k tokens with highest probability (top-k filtering).
            top_p > 0.0: keep the top tokens with cumulative probability >= top_p (nucleus filtering).
    """

    context = torch.tensor(context, dtype=torch.long, device=device)
    context = context.unsqueeze(0)
    generated = context
    with torch.no_grad():
        for _ in trange(length):
            inputs = {'input_ids': generated}
            outputs = model(
                **inputs)  # Note: we could also use 'past' with GPT-2/Transfo-XL/XLNet (cached hidden-states)
            next_token_logits = outputs[0][0, -1, :] / temperature
            filtered_logits = top_k_top_p_filtering(next_token_logits, top_k=top_k, top_p=top_p)
            next_token = torch.multinomial(F.softmax(filtered_logits, dim=-1), num_samples=1)
            generated = torch.cat((generated, next_token.unsqueeze(0)), dim=1)
    return generated


def beam_search(model, context, length, beam_size, device, temperature=1):
    """ Generate sequence using beam search https://machinelearningmastery.com/beam-search-decoder-natural-language-processing/
        Args:
            model: gpt/gpt2 model
            context: tokenized text using gpt/gpt2 tokenizer
            length: length of generated sequence.
            beam_size: >=1 and <= total_no_of_tokens
            device: torch.device object.
            temperature >0: used to control the randomness of predictions by scaling the logits before applying softmax.
    """
    context = torch.tensor(context, dtype=torch.long, device=device)
    context = context.unsqueeze(0)
    with torch.no_grad():
        inputs = {'input_ids': context}
        outputs = model(**inputs)
        next_token_logits = outputs[0][0, -1, :] / temperature
        next_token_probs = F.softmax(next_token_logits)
        scores, indices = torch.topk(next_token_probs, beam_size)
        indices = indices.tolist()
        sequences = [[c] for c in indices]
        for _ in trange(length - 1):
            logits = torch.zeros(beam_size * len(next_token_logits))
            for j in range(len(sequences)):
                new_generated = torch.cat((context, torch.tensor([sequences[j]], dtype=torch.long, device=device)),
                                          dim=1)
                inputs = {'input_ids': new_generated}
                outputs = model(**inputs)
                next_token_logits = outputs[0][0, -1, :] / temperature
                next_token_probs = F.softmax(next_token_logits)
                start, stop = j * len(next_token_logits), (j + 1) * len(next_token_logits)
                logits[start:stop] = scores[j] * next_token_probs
            scores, new_logits_indices = torch.topk(logits, beam_size)
            logits = (new_logits_indices % 50259).tolist()
            for j in range(len(sequences)):
                sequences[j] = sequences[j] + [logits[j]]
    return scores, sequences


def generate_beam_sample(data, tokenizer, model, num=1, length=100, beam_size=3, device=torch.device('cuda')):
    """ Generate summaries for "num" number of articles using beam search.
        Args:
            data = GPT21024Dataset object
            tokenizer = gpt/gpt2 tokenizer
            num = number of articles for which summaries has to be generated
    """
    for i in range(num):
        sample = data[i]
        idx = sample['sum_idx']
        context = sample['article'][:idx].tolist()
        summary = sample['article'][idx + 1:][:100].tolist()
        scores, sequences = beam_search(model, context, length, beam_size, device)
        print('new_article', end='\n\n')
        print(tokenizer.decode(context[:-1]), end='\n\n')
        print('actual_summary', end='\n\n')
        print(tokenizer.decode(summary), end='\n\n')
        for i in range(len(sequences)):
            text = tokenizer.convert_ids_to_tokens(sequences[i], skip_special_tokens=True)
            text = tokenizer.convert_tokens_to_string(text)
            print("generated_summary-{} and Score is {}.".format(i + 1, scores[i]), end='\n\n')
            print(text, end='\n\n')


def generate_sample(data, tokenizer, model, num=1, eval_step=False, length=100, temperature=1, top_k=10, top_p=0.5,
                    device=torch.device('cuda')):
    """ Generate summaries for "num" number of articles.
        Args:
            data = GPT21024Dataset object
            tokenizer = gpt/gpt2 tokenizer
            model = gpt/gpt2 model
            num = number of articles for which summaries has to be generated
            eval_step = can be True/False, checks generating during evaluation or not
    """
    for i in range(num):
        sample = data[i]
        idx = sample['sum_idx']
        context = sample['article'][:idx].tolist()
        summary = sample['article'][idx + 1:][:100].tolist()
        generated_text = sample_seq(model, context, length, device, temperature, top_k, top_p)
        generated_text = generated_text[0, len(context):].tolist()
        text = tokenizer.convert_ids_to_tokens(generated_text, skip_special_tokens=True)
        text = tokenizer.convert_tokens_to_string(text)
        if eval_step == False:
            print('new_article', end='\n\n')
            print(tokenizer.decode(context), end='\n\n')
            print("generated_summary", end='\n\n')
            print(text, end='\n\n')
            print('actual_summary', end='\n\n')
            print(tokenizer.decode(summary), end='\n\n')
        else:
            print(tokenizer.decode(context), end='\n\n')
            print("generated_summary", end='\n\n')


# dataset
class GPT21024Dataset(Dataset):

    def __init__(self, root_dir, ids_file, mode='train', length=None):
        self.root_dir = root_dir
        self.tokenizer = add_special_tokens()

        # with open(ids_file,'r') as f:
        # if mode=='train':
        #     self.idxs = np.array(json.load(f)['train_ids'])
        # elif mode=='valid':
        #     self.idxs = np.array(json.load(f)['valid_ids'])
        # elif mode=='test':
        #     self.idxs = np.array(json.load(f)['test_ids'])

        # self.idxs = self.idxs -min(self.idxs)

        self.idxs = os.listdir(root_dir)
        self.mode = mode
        if len == None:
            self.len = len(self.idxs)
        else:
            self.len = length

    def __len__(self):
        return self.len

    def __getitem__(self, idx):

        if self.mode == 'valid':
            idx = self.idxs[-idx]
        elif self.mode == 'test':
            idx = self.idxs[-idx - self.len]  # assuming valid and test set of same sizes
        else:
            idx = self.idxs[idx]
        # file_name = os.path.join(self.root_dir,str(idx)+".json")
        file_name = os.path.join(self.root_dir, str(idx))
        with open(file_name, 'r') as f:
            data = json.load(f)
        text = self.tokenizer.encode(self.tokenizer.pad_token) * 1024
        content = data['article'] + self.tokenizer.encode(self.tokenizer.sep_token) + data['abstract']
        text[:len(content)] = content
        text = torch.tensor(text)
        sample = {'article': text, 'sum_idx': len(data['article'])}
        return sample


def calculate_accuracy(logits, labels, ignore_index):
    """Calculates accuracy by comparing logits and labels.
    Args:
        logits: Model output logits
        labels: True labels
        ignore_index: Token to ignore in accuracy calculation
    Returns:
        Accuracy as a float
    """
    preds = torch.argmax(logits, dim=-1)
    valid_preds = preds[labels != ignore_index]
    valid_labels = labels[labels != ignore_index]
    correct = (valid_preds == valid_labels).sum().item()
    total = valid_labels.size(0)
    accuracy = correct / total if total > 0 else 0
    return accuracy


def train(args, model, tokenizer, train_dataset, valid_dataset, ignore_index):
    """ Trains GPT2 model and logs necessary details.
        Args:
            args: dict that contains all the necessary information passed by user while training
            model: finetuned gpt/gpt2 model
            tokenizer: GPT/GPT2 tokenizer
            train_dataset: GPT21024Dataset object for training data
            ignore_index: token not considered in loss calculation
    """
    writer = SummaryWriter('./logs')
    wandb.login(key="a976eebf1b97b8442cdaab15b16bd6d58f49ecec")
    wandb.init(project=args.project_name, config=args)
    train_sampler = RandomSampler(train_dataset)
    train_dl = DataLoader(train_dataset, sampler=train_sampler, batch_size=args.batch_size,
                          num_workers=args.num_workers)
    loss_fct = CrossEntropyLoss(ignore_index=ignore_index)  # ignores padding token for loss calculation
    optimizer = AdamW(model.parameters(), lr=args.lr)
    scheduler = scheduler = get_linear_schedule_with_warmup(optimizer, num_warmup_steps=args.num_warmup_steps,
                                                            num_training_steps=args.num_training_steps)
    # WarmupLinearSchedule(optimizer,100,80000)
    tr_accuracy, logging_accuracy = 0.0, 0.0
    global_step = 0
    tr_loss, logging_loss = 0.0, 0.0
    model.zero_grad()
    train_iterator = trange(int(args.num_train_epochs), desc="Epoch")
    set_seed(args)
    for _ in train_iterator:
        epoch_iterator = tqdm(train_dl, desc="Training")
        for step, batch in enumerate(epoch_iterator):
            inputs, labels = torch.tensor(batch['article']), torch.tensor(batch['article'])
            inputs = inputs.to(args.device)
            labels = labels.to(args.device)
            model.train()
            logits = model(inputs)[0]
            idx = batch['sum_idx'].item()  # index of separator token
            # only consider loss on reference summary just like seq2seq models
            shift_logits = logits[..., idx:-1, :].contiguous()
            shift_labels = labels[..., idx + 1:].contiguous()
            accuracy = calculate_accuracy(shift_logits, shift_labels, ignore_index)
            loss = loss_fct(shift_logits.view(-1, shift_logits.size(-1)), shift_labels.view(-1))
            loss = loss / args.gradient_accumulation_steps
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), args.max_grad_norm)
            tr_loss += loss.item()
            tr_accuracy += accuracy
            if (step + 1) % args.gradient_accumulation_steps == 0:
                optimizer.step()
                scheduler.step()  # Update learning rate schedule
                model.zero_grad()
                global_step += 1
                writer.add_scalar('lr', scheduler.get_lr()[0], global_step)
                # writer.add_scalar('loss', (tr_loss - logging_loss)/args.gradient_accumulation_steps, global_step)
                avg_loss = (tr_loss - logging_loss) / args.gradient_accumulation_steps
                avg_accuracy = (tr_accuracy - logging_accuracy) / args.gradient_accumulation_steps
                writer.add_scalar('loss', (tr_loss - logging_loss) / args.gradient_accumulation_steps, global_step)
                writer.add_scalar('accuracy', (tr_accuracy - logging_accuracy) / args.gradient_accumulation_steps,
                                  global_step)
                wandb.log({"train_loss": avg_loss, "train_accuracy": avg_accuracy,
                           "learning_rate": scheduler.get_last_lr()[0]}, step=global_step)
                logging_accuracy = tr_accuracy
                logging_loss = tr_loss
                print("loss:", loss.item(), end='\n\n')
                if (step + 1) / args.gradient_accumulation_steps == 1.0:
                    print('After 1st update: ', end='\n\n')
                    generate_sample(valid_dataset, tokenizer, model, num=2, eval_step=False, device=args.device)

            if (step + 1) % (10 * args.gradient_accumulation_steps) == 0:
                results = evaluate(args, model, valid_dataset, ignore_index, global_step)
                wandb.log(results, step=global_step)
                for key, value in results.items():
                    writer.add_scalar('eval_{}'.format(key), value, global_step)
                print('After', global_step + 1, 'updates: ', end='\n\n')
                generate_sample(valid_dataset, tokenizer, model, num=2, eval_step=True, device=args.device)
                output_dir = os.path.join(args.output_dir, f"checkpoint-{global_step}")
                if not os.path.exists(output_dir):
                    os.makedirs(output_dir)
                model.save_pretrained(output_dir)
                tokenizer.save_pretrained(output_dir)
                wandb.save(os.path.join(output_dir, "*"))


def evaluate(args, model, eval_dataset, ignore_index, global_step=None):
    """ Returns perplexity score on validation dataset.
        Args:
            args: dict that contains all the necessary information passed by user while training
            model: finetuned gpt/gpt2 model
            eval_dataset: GPT21024Dataset object for validation data
            global_step: no. of times gradients have backpropagated
            ignore_index: token not considered in loss calculation
    """
    if not os.path.exists(args.output_dir):
        os.mkdir(args.output_dir)
    eval_output_dir = args.output_dir

    eval_sampler = SequentialSampler(eval_dataset)
    eval_dataloader = DataLoader(eval_dataset, sampler=eval_sampler, batch_size=args.batch_size)
    loss_fct = CrossEntropyLoss(ignore_index=ignore_index)  # ignores padding token for loss calculation

    eval_loss = 0.0
    eval_accuracy = 0.0
    nb_eval_steps = 0
    model.eval()

    for batch in tqdm(eval_dataloader, desc="Evaluating"):
        inputs, labels = torch.tensor(batch['article']).to(args.device), torch.tensor(batch['article']).to(args.device)

        with torch.no_grad():
            logits = model(inputs)[0]
            idx = batch['sum_idx'].item()  # index of separator token
            # only consider loss on reference summary just like seq2seq models
            shift_logits = logits[..., idx:-1, :].contiguous()
            shift_labels = labels[..., idx + 1:].contiguous()
            accuracy = calculate_accuracy(shift_logits, shift_labels, ignore_index)
            lm_loss = loss_fct(shift_logits.view(-1, shift_logits.size(-1)), shift_labels.view(-1))
            eval_loss += lm_loss.mean().item()
            eval_accuracy += accuracy
        nb_eval_steps += 1

    eval_loss = eval_loss / nb_eval_steps
    eval_accuracy = eval_accuracy / nb_eval_steps
    perplexity = torch.exp(torch.tensor(eval_loss))

    result = {
        "eval_loss": eval_loss,
        "eval_accuracy": eval_accuracy,
        "perplexity": perplexity
    }
    print("perplexity:", perplexity.item())

    if global_step:
        output_eval_file = os.path.join(eval_output_dir, "eval_results.txt")
        with open(output_eval_file, "a") as f:
            for key in sorted(result.keys()):
                f.write('\n\n')
                f.write("time = %s, %s = %s, step = %s\n" % (
                    datetime.now().strftime("%d/%m/%Y %H:%M:%S"), key, str(result[key]), str(global_step)))
    return result


def load_ds_file():
    # Check if the directory exists
    if not os.path.exists('/tmp'):
        # If not, create it
        os.makedirs('/tmp')
    zipurl = 'https://drive.google.com/uc?export=download&id=1HTe7H7XqaE0MaO8mOckXQyTIkvU9DT2z'
    # Download the file from the URL
    zipresp = urlopen(zipurl)
    # Create a new file on the hard drive
    tempzip = open("/tmp/tempfile.zip", "wb")
    # Write the contents of the downloaded file into the new file
    tempzip.write(zipresp.read())
    # Close the newly-created file
    tempzip.close()
    # Re-open the newly-created file with ZipFile()
    zf = ZipFile("/tmp/tempfile.zip")
    # Extract its contents into <extraction_path>
    # note that extractall will automatically create the path
    zf.extractall(path='/')
    # close the ZipFile instance
    zf.close()
    return True


if __name__ == '__main__':
    a = load_ds_file()
    # train
    if a:
        argsDict = {'lr': 5e-5, 'seed': 42, 'n_gpu': 1, 'gradient_accumulation_steps': 32, 'batch_size': 1,
                    'num_workers': 4, 'device': torch.device('cuda'), 'num_train_epochs': 5, 'output_dir': 'output',
                    'model_dir': 'weights', 'fp16': True, 'fp16_opt_level': 'O0', 'max_grad_norm': 1.0,
                    'root_dir': 'CNN/gpt2_1024_data', 'ids_file': 'CNN/ids.json', 'project_name': 'GPT2en_CNNen_3k',
                    'num_warmup_steps': 100, 'num_training_steps': 80000
                    }
        args = SimpleNamespace(**argsDict)

        train_data = GPT21024Dataset('CNN/gpt2_1024_data', 'CNN/ids.json', mode='train',
                                     length=3000)  # training on only 3000 datasets
        valid_data = GPT21024Dataset('CNN/gpt2_1024_data', 'CNN/ids.json', mode='valid',
                                     length=500)  # validation on only 500 datasets
        tokenizer = add_special_tokens()
        ignore_idx = tokenizer.pad_token_id
        model = GPT2LMHeadModel.from_pretrained('gpt2')
        model.resize_token_embeddings(len(tokenizer))
        model.to(args.device)

        start = time.time()
        train(args, model, tokenizer, train_data, valid_data, ignore_idx)
        print('total time: ', (time.time() - start) / 60, " minutes", end='\n\n')
        if not os.path.exists(args.model_dir):
            os.makedirs(args.model_dir)
        print('Saving trained model...')
        model_file = os.path.join(args.model_dir,
                                  'model_{}_data{}_trained_after_{}_epochs_only_sum_loss_ignr_pad.bin'.format(args.fp16_opt_level, 3000,
                                                                                        args.num_train_epochs))
        config_file = os.path.join(args.model_dir,
                                   'config_{}_data{}_trained_after_{}_epochs_only_sum_loss_ignr_pad.json'.format(args.fp16_opt_level, 3000,
                                                                                          args.num_train_epochs))
        torch.save(model.state_dict(), model_file)
        model.config.to_json_file(config_file)
        login(token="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")
        config = GPT2Config.from_json_file(config_file)
        model = GPT2LMHeadModel(config)
        state_dict = torch.load(model_file)
        model.load_state_dict(state_dict)
        model.push_to_hub(args.project_name)