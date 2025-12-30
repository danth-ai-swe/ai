from types import SimpleNamespace
import torch
from transformers import GPT2Config, GPT2LMHeadModel

from main_train import add_special_tokens, GPT21024Dataset, generate_sample, generate_beam_sample, sample_seq


from urllib.parse import urlparse, parse_qs
import textwrap
from youtube_transcript_api import YouTubeTranscriptApi
from deep_translator import GoogleTranslator


def translate_text(text):
    wrapped_text = textwrap.wrap(text, 3500)
    tran_text = ""
    for line in wrapped_text:
        translation = GoogleTranslator(source='en', target='vi').translate(line)
        tran_text += translation + " "

    return tran_text


def get_video_id(youtube_url):
    """Extract video ID from YouTube URL."""
    parsed_url = urlparse(youtube_url)
    video_id = parse_qs(parsed_url.query).get("v")
    return video_id[0] if video_id else None


def get_transcript(video_id):
    tran = []
    transcript = YouTubeTranscriptApi.get_transcript(video_id)
    print(transcript)
    tran += [t['text'] for t in transcript if t['text'] != '[music]']
    return ' '.join(tran)


def summarize_youtube_video(youtube_url, lang):
    video_id = get_video_id(youtube_url)
    en_transcript = get_transcript(video_id)
    vi_transcript = translate_text(en_transcript)
    if lang == 'en':
        return en_transcript
    else:
        return vi_transcript


if __name__ == '__main__':
    argsDictTest = {'seed': 42,
                    'num_workers': 4, 'device': torch.device('cuda'), 'num_train_epochs': 1, 'output_dir': 'output',
                    'model_dir': 'weights',
                    'root_dir': 'CNN/gpt2_1024_data', 'ids_file': 'CNN/ids.json'
                    }
    argsTest = SimpleNamespace(**argsDictTest)

    # using the same validation and training data as during training
    tokenizer = add_special_tokens()
    # train_data = GPT21024Dataset(args.root_dir,args.ids_file,mode='train',length=3000)
    # valid_data = GPT21024Dataset(args.root_dir,args.ids_file,mode='valid',length=500)
    test_data = GPT21024Dataset(argsTest.root_dir, argsTest.ids_file, mode='test', length=500)

    model_file = "weights/model_O0_data3000_trained_after_5_epochs_only_sum_loss_ignr_pad.bin"
    config_file = "weights/config_O0_data3000_trained_after_5_epochs_only_sum_loss_ignr_pad.json"

    config = GPT2Config.from_json_file(config_file)
    model = GPT2LMHeadModel(config)
    state_dict = torch.load(model_file)
    model.load_state_dict(state_dict)
    model.eval()
    model.to(argsTest.device)

    generate_sample(test_data, tokenizer, model, num=2, length=100, temperature=1, top_k=10, top_p=0.5,
                    device=argsTest.device)

    generate_beam_sample(test_data, tokenizer, model, num=2, length=100, beam_size=3, device=argsTest.device)

    article = summarize_youtube_video("https://www.youtube.com/watch?v=SCIfWhAheVw",'en')
    article = tokenizer.encode(article)[:900]

    generated_text = sample_seq(model, article, 50, argsTest.device, temperature=1, top_k=10, top_p=0.5)
    generated_text = generated_text[0, len(article):].tolist()
    text = tokenizer.convert_ids_to_tokens(generated_text, skip_special_tokens=True)
    text = tokenizer.convert_tokens_to_string(text)

    print("Article: \n")
    print(tokenizer.decode(article))
    print("------------------------------------------------------------ \n")
    print("Generated Summary: \n")
    print(text)
