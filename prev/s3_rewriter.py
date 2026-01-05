import pdb
import json
from utils import JsonExtractor, SimilarityFilter, DataFilter
from openai import OpenAI
from utils import OpenAiGenerateResponse, GoogleGenerateResponse
from prompts import FEW_SHOTS_REWRITE_PROMPT
from tqdm import tqdm
from utils.frequently_used_tools import get_model_name, get_arg_parse, read_jsonl, save_jsonl
from datasets import load_dataset
from functools import partial
import os
import re
import argparse

args = get_arg_parse()
target_file = args.s # "gemini_datagen/it1_s3_idxed_dedup.jsonl"
api_file = args.api #"apis/api_v3.0.1.jsonl"
OUTPUT_FILE = args.o # "datagen/it1_s3_gemini.jsonl"
output_file = open(OUTPUT_FILE, "w")
filters = [JsonExtractor()]
model_name, generate_response = get_model_name(args.model)
prompt_template = FEW_SHOTS_REWRITE_PROMPT
target_datas = []

with open(target_file, "r", encoding="utf-8") as f:
    for line in f:
        line = line.strip()
        if line:
            target_datas.append(json.loads(line))

# 2. p2.jsonl 파일의 각 항목을 key가 name인 딕셔너리에 저장합니다.
api_dict = {}
with open(api_file, "r", encoding="utf-8") as f:
    for line in f:
        line = line.strip()
        if line:
            entry = json.loads(line)
            api_dict[entry["plan"]] = entry

def extract_json_from_markdown(text):
    """
    마크다운 블록(```json ... ```) 또는 그냥 {...} 블록에서 JSON만 추출하고 dict로 반환
    """
    try:
        # 1. ```json ... ``` 또는 ``` ... ``` 블록 제거
        code_block_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
        if code_block_match:
            json_str = code_block_match.group(1)
        else:
            # 2. fallback: 가장 바깥의 중괄호 블록을 추출
            json_match = re.search(r"\{.*\}", text, re.DOTALL)
            json_str = json_match.group() if json_match else None

        if not json_str:
            raise ValueError("JSON 블록을 찾을 수 없습니다.")

        return json.loads(json_str)

    except Exception as e:
        print("JSON 추출/파싱 실패:", e)
        return None

def chunks(lst, n):
    """리스트 lst를 n개씩 나눠 반환"""
    for i in range(0, len(lst), n):
        yield lst[i:i + n]

def get_examples(datas):        
    new_datas = []
    for data in datas:
        data = {
            "conversation_history": data["conversation_history"],
            "query": data["query"],
            "rewrited_query": data["rewrited_query"]
        }

        new_datas.append(data)
    
    return new_datas

rewrited_examples = read_jsonl("examples.jsonl") # "datagen/it1_s3_gemini.jsonl"    
rewrited_examples = get_examples(rewrited_examples)

def preprocess_example_it(example, prompt_template, rewrited_examples):            
    f_ex = ""
    for data in rewrited_examples:                                
        f_ex += json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    
    cv = example["conversation_history"].copy()
    cv.append(f"turn {len(cv)+1}: {example['query']} -> {example['device_response']}")

    data = {"conversation_history": cv, "query": example["next_turn_query"]}
    prompt = prompt_template.format(
        data=json.dumps(data, ensure_ascii=False, indent=2),
        examples=f_ex,
    )
    
    return {
        "strprompt": prompt,                                      
        "data": example
    }

all_results = []
ds = load_dataset('json', data_files={'train':[target_file]})['train']     
proc = ds.map(
    partial(preprocess_example_it, prompt_template=prompt_template, rewrited_examples=rewrited_examples)
)

# 평가
file_results = []
for ex in tqdm(proc, desc=f"Processing {os.path.basename(target_file)}"):
    prompt = ex["strprompt"]                          
    try:        
        raw = generate_response("", [prompt])                
        raw = raw[0]["text"]
        raw = extract_json_from_markdown(raw)
        raw = raw["rewrited_query"]

        new_data = ex["data"].copy()            
        new_data["rewrited_query"] = raw     
        output_file.write(json.dumps(new_data, ensure_ascii=False)+"\n")
        output_file.flush()                    
    except Exception as e:                
        print(f"Error: {e}")                

output_file.close()