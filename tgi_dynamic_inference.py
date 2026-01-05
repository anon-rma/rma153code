import json
from openai import OpenAI
from generator_ai import OpenAiGenerateResponse, GoogleGenerateResponse
from prompts import ZERO_SHOT_HISTORY_INFERENCE_GENERATION_PROMPT
from train.gemma_prompts import SFT_REWRITE_INFERENCE_GEMMA
from train.llama_prompts import ZERO_REWRITE_INFERENCE_LLAMA, ZERO_HISTORY_INFERENCE_LLAMA
from datasets import load_dataset

import os
import re
from filter import JsonExtractor#, SimilarityFilter, DataFilter
import requests
import ast

def clean_json_output(output):
    match = re.search(r'\{.*\}', output, re.DOTALL)
    if match:
        json_str = match.group(0)
        return json.loads(json_str)
    raise ValueError("Valid JSON not found")

def read_apis(api_file):
    api_dict = {}
    with open(api_file, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                api_data = json.loads(line)
                api_data.pop("examples", None)
                api_data.pop("returns", None)
                api_data.pop("next_turn_plans", None)
                api_dict[api_data["plan"]] = api_data
    
    return api_dict

def read_simple_apis(api_file):
    with open(api_file, "r", encoding="utf-8") as f:
        api_data = json.load(f)
    return api_data

filters = [JsonExtractor()]    

apis = read_apis("apis/api_v3.0.1.jsonl")
#apis = read_simple_apis("apis/simple_api.json")

data_files = {'train': ['datasets/nonNR_train_it2.tsv', 'datasets/nonNR_train_it3.tsv', 'datasets/NR_train_it2.tsv', 'datasets/NR_train_it2.tsv']}  # 학습 데이터 파일 경로
raw_datasets = load_dataset('csv', data_files=data_files, delimiter='\t')
prompt_template = ZERO_REWRITE_INFERENCE_LLAMA

def preprocess_example(example):    
    api_str = ""    
    candidates = ast.literal_eval(example['candidates'])
    for plan in candidates:
        # apis 사전에서 해당 plan에 대응하는 데이터를 복사하여 문자열로 변환합니다.
        api_data = apis[plan].copy()
        # api_str += f"{plan}: {api_data}\n"
        api_str += json.dumps(api_data, indent=2, ensure_ascii=False) + "\n"
        
    prompt = prompt_template.format(
        tools=api_str,
        data=example["rewrited_query"],
        answer=example["answer"]
    )        
    
    return {        
        "strprompt": prompt,        
        "stranswer": json.dumps(example["answer"], indent=2, ensure_ascii=False)
                      if isinstance(example["answer"], dict) else example["answer"],
    }

processed_train = raw_datasets["train"].map(
    preprocess_example,    
)

pdb.set_trace()

# text-generation-launcher --port 3000 --dtype float16 --cuda-graphs 1 --max-batch-size 1 --model-id /root/.cache/huggingface/hub/models--meta-llama--Llama-3.2-3B-Instruct/snapshots/0cb88a4f764b7a12671c53f0838cd831a0843b95/