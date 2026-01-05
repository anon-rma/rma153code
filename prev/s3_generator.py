import pdb
import json
from utils import JsonExtractor, SimilarityFilter, DataFilter
from openai import OpenAI
from utils import OpenAiGenerateResponse, GoogleGenerateResponse
from prompts import DIFFICULT_MULTI_TURN_GENERATION_PROMPT, REWRITE_FILTER_PROMPT
from utils.frequently_used_tools import get_model_name, get_arg_parse
import os
import argparse

args = get_arg_parse()

target_file = args.s #"datagen/it1_s2_gemini.jsonl"
api_file = args.api #"apis/api_v3.0.1.jsonl"
OUTPUT_FILE = args.o # "datagen/it1_s3_gemini.jsonl"
output_file = open(OUTPUT_FILE, "w")
filters = [JsonExtractor()]

model_name, generate_response = get_model_name(args.model)

prompt_template = DIFFICULT_MULTI_TURN_GENERATION_PROMPT
filter_prompt = REWRITE_FILTER_PROMPT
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

# 3. device_response.jsonl의 각 항목을 순회합니다.

def chunks(lst, n):
    """리스트 lst를 n개씩 나눠 반환"""
    for i in range(0, len(lst), n):
        yield lst[i:i + n]

prompts = []
for api_key in api_dict:
    api_item = api_dict[api_key]
    func_name = api_item.get("plan")        
    next_turn_plans = api_item.get("next_turn_plans", None)

    filtered_datas = []    
    for idx, response in enumerate(target_datas):    
        try:
            answer_name = response["answer"]["plan"] #iter2        
        except:
            print(response)
            continue # issue
        if answer_name == func_name:         
            if 'device_response' not in response:
                print('skipped', response.keys())                                
                break
            filtered_datas.append({
                "conversation_history": response["conversation_history"],
                "query": response["query"],                    
                "device_response": response["device_response"]
            })
    if not filtered_datas:
        continue

    next_turn_filter = {}
    for group in chunks(filtered_datas, 10):             
        next_turn_plans = api_item.get("next_turn_plans", [])
        for nt in next_turn_plans:
            next_func_name = nt.get("plan")            
                
            # 3-1-1. 각 next_turn_function의 plan으로 api_dict에서 데이터를 가져옵니다.
            if next_func_name in api_dict:
                func_data = api_dict[next_func_name].copy()  # 원본 딕셔너리 보존을 위해 복사
                # next_turn_function의 reason 값을 추가합니다.
                func_data["reason"] = nt.get("reason")                                
                
                next_turn_example = nt.get("example")                
                next_turn_example.pop("next_turn_plan", None)                
                next_turn_example['next_turn_plan'] = next_func_name
                next_turn_example = json.dumps(next_turn_example, indent=2, ensure_ascii=False)
                func_data.pop("next_turn_plans", None)                
                next_turn_description = json.dumps(func_data, indent=2, ensure_ascii=False)

                for g in group:
                    g["next_turn_plan"] = next_func_name
                
                response_str = json.dumps(group, indent=2, ensure_ascii=False)

                prompt_text = prompt_template.format(            
                    previous_turn_data=response_str,
                    description=next_turn_description,
                    example = next_turn_example
                )                            
                
                prompts.append(prompt_text)
            else:
                raise Exception(f"{next_func_name}: Error")
        #break # 우선 한 셋만                     

debug = True
if debug:
    print(len(prompts))
    print(prompts[0])
    #pdb.set_trace()

response_datasets = []
for i, prompt in enumerate(prompts):
    try:        
        response = generate_response("", [prompt])        
        for filter_idx, filter in enumerate(filters):
            responses = filter.filter(response)
            
        for idx, res in enumerate(responses):
            try:
                if res['conversation_history']:                
                    print(res['conversation_history'][0])
                print(f"{res['query']} -> {res['device_response']}")
                print(res['next_turn_query'])
                print(res['rewrited_query'], '\n')                                    
                print('-' * 30)
                print()
                                         
                response_datasets.append(res)
                output_file.write(json.dumps(res, ensure_ascii=False)+"\n")
                output_file.flush()                    
            except Exception as e:
                print(f'error: {e}')        
            
    
        print(f"--- Prompt {i+1} / {len(prompts)}, len(datasets): {len(response_datasets)} ---")    
    except Exception as e:
        print(f'error: {e}', i)            
output_file.close()