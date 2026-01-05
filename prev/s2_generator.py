from openai import OpenAI
import pdb
from typing import List, Dict, Tuple, Optional, Union, Callable, Generator, Iterable
from abc import ABC, abstractmethod
import os
from utils import OpenAiGenerateResponse, GoogleGenerateResponse
import json
from utils import JsonExtractor, SimilarityFilter, DataFilter
from prompts import RESPONSE_GENERATION_PROMPT
import argparse
from utils.frequently_used_tools import get_model_name

parser = argparse.ArgumentParser(description="data integration")
parser.add_argument('--api', type=str, default="apis/api_v3.0.1.jsonl", help='사용자 이름')
parser.add_argument('--s', type=str, required=True, help='start_file')
parser.add_argument('--o', type=str, required=True, help='out_file')
parser.add_argument('--model', type=str, default='o3', help='out_file')
args = parser.parse_args()
filters = [JsonExtractor()]

api_file = args.api
generated_path = args.s # 'datagen/it1_s1_gemini.jsonl'
OUTPUT_FILE = args.o # "datagen/it1_s2_gemini.jsonl"
output_file = open(OUTPUT_FILE, "w")

model_name, generate_response = get_model_name(args.model)
    
# 파일을 한 줄씩 읽어 JSON 객체로 변환하는 함수
def read_jsonl(file_path):
    data = []
    with open(file_path, 'r', encoding='utf-8') as f:
        for line in f:
            if line.strip():
                data.append(json.loads(line))
    return data

# 주어진 리스트를 n개씩 나누는 제너레이터 함수
def chunks(lst, n):
    """리스트 lst를 n개씩 나눠 반환"""
    for i in range(0, len(lst), n):
        yield lst[i:i + n]

# 1. 두 파일 읽기
simple_api_data = read_jsonl(api_file)
#step1_generated = read_jsonl(step1_generated_path)
generated = read_jsonl(generated_path)

# 2. simple_api의 각 항목에 대해 prompt 생성
prompt_template = RESPONSE_GENERATION_PROMPT

# 생성된 프롬프트들을 저장할 리스트
# 여기에 해당하는것들은 생성된 결과를 한번 더 리뷰 하는 LLM을 태울까 / 더 좋은 모델을 쓸까 고민 필요
#debugging_plans = ["ACTION_VIEW_CALL_LOG", "ACTION_VIEW_RECENT_APPS", "ACTION_VIEW_PLAYLIST", "ACTION_VIEW_WEB_HISTORY", "ACTION_VIEW_SENT_MESSAGES", "ACTION_VIEW_SENT_EMAILS", "ACTION_VIEW_EVENT", "ACTION_VIEW_CONTACT"]
debug = True
prompts = [] # (prompt, idx)
# simple_api 파일의 각 항목마다 처리
for simple_item in simple_api_data:
    # simple_api에서 description과 name 값 추출
    #description = simple_item.get('description', '')
    simple_name = simple_item.get("plan")        
    simple_item.pop("next_turn_plans", None)    
    
    # instructions 파일에서 answers[0]["plan"]이 simple_api의 name과 일치하는 데이터 필터링
    filtered_datas = []
    for gen in generated:            
        answer = gen.get('answer', {})        
        # if debugging and answer["plan"] not in debugging_plans:
        #     continue
            
        if 'conversation_history' in gen:
            conv_history = [f"{turn}" for idx, turn in enumerate(gen.get('conversation_history'))]
            
            if answer and "plan" in answer:
                if answer["plan"] == simple_name:                    
                    filtered_datas.append({
                        'conversation_history': conv_history,
                        'query': gen.get('rewrited_query', ''),
                        'answer': gen.get('answer', {})
                    })
        else:
            conv_history = []
            if answer and "plan" in answer:
                if answer["plan"] == simple_name:
                    # query와 answers만 선택하여 저장
                    filtered_datas.append({
                        'conversation_history': conv_history,
                        'query': gen.get('query', ''),
                        'answer': gen.get('answer', {})
                    })
    
    # 필터링된 데이터가 없으면 건너뜀
    if not filtered_datas:
        continue

    # 20개씩 그룹으로 나누어 prompt 생성 (데이터가 20개 미만이면 한 번 생성)
    #for group in chunks(filtered_datas, 20):              
    for group in chunks(filtered_datas, 10):        
        # JSON 형식으로 보기 좋게 포매팅 (ensure_ascii=False로 유니코드 유지)        
        dataset_str = json.dumps(group, indent=2, ensure_ascii=False)
        prompt_text = prompt_template.format(            
            tool=simple_item,
            dataset=dataset_str
        )        
        prompts.append(prompt_text)            

        #break # 우선 한 셋만

if debug:
    print(len(prompts))
    print(prompts[-1])
    #pdb.set_trace()

# 결과 확인 (예: 첫 몇 개의 prompt 출력)
response_datasets = []
for i, prompt in enumerate(prompts):    
    try:        
        response = generate_response("", [prompt])    

        for filter_idx, filter in enumerate(filters):
            responses = filter.filter(response)
            
        for idx, res in enumerate(responses):
            response_datasets.append(res)        
            try:
                if res['conversation_history']:                    
                    print(res['conversation_history'][0])
                print(res['query'], '->', res['device_response'], idx)
                print('-' * 50)
                print()
            except Exception as e:
                print(f"error: {e}, {res}, {idx}")
            output_file.write(json.dumps(res, ensure_ascii=False)+"\n")
            output_file.flush()        

        print(res['answer']["plan"])    
    except Exception as e:        
        print(f'exception: {e}, {res.keys()}', i)            
    print(f"--- Prompt {i+1} / {len(prompts)}, len(datasets): {len(response_datasets)} ---")        

output_file.close()