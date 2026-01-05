import json
from openai import OpenAI
from generator_ai import OpenAiGenerateResponse, GoogleGenerateResponse
from prompts import ZERO_SHOT_HISTORY_INFERENCE_GENERATION_PROMPT

import os
import re
from filter import JsonExtractor#, SimilarityFilter, DataFilter
import requests

def clean_json_output(output):
    match = re.search(r'\{.*\}', output, re.DOTALL)
    if match:
        json_str = match.group(0)
        return json.loads(json_str)
    raise ValueError("Valid JSON not found")
    
model = ['o3-mini', 'gem-f', 'gem-f-l', 'g1b', 'g4b', 'g12b']
candidates_num = 10
phase = 1 
#model_name = model[1]
model_name = 'g12b'
path_base = f'evaluation/p{phase}_base_n{candidates_num}.txt'
path_ours = f'evaluation/p{phase}_ours_n{candidates_num}.txt'

# JSON 파일에서 리스트를 로드하여 출력
with open(path_base, "r", encoding="utf-8") as file:
    prompts_info_base = json.load(file)
with open(path_ours, "r", encoding="utf-8") as file:
    prompts_info_ours = json.load(file)

o_path_base = f'evaluation/result/baseline-result-p{phase}-{model_name}-{candidates_num}.txt'
o_path_ours = f'evaluation/result/ours-result-p{phase}-{model_name}-{candidates_num}.txt'
#o_path_base = f'tmp.txt'
# o_path_ours = f'tmp.txt'
output_file_base = open(o_path_base, "w")
output_file_ours = open(o_path_ours, "w")

client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY", None), base_url="https://api.openai.com/v1")
generate_response = OpenAiGenerateResponse(client=client, model="o3-mini", system_prompt="")
if model_name == 'gem-f':
    gemini_generate_response = GoogleGenerateResponse(model_name="gemini-2.0-flash")
elif model_name == 'gem-f-l':
    gemini_generate_response = GoogleGenerateResponse(model_name="gemini-2.0-flash-lite")
filters = [JsonExtractor()]

tgi_url = "http://localhost:3000/generate"
tgi_data = {
    "inputs": "",
    "parameters": {
        "max_new_tokens": 200,
        "temperature": 0.1,
        "do_sample": True
    }
}

def inference(prompts_info, output_file):
    print(f'evaluation start: {output_file}')
    response_datasets = []
    for i, data in enumerate(prompts_info):        
        prompt = data["prompt"]
        gt = data["gt"]    
        try:        
            if model_name == 'o3-mini':
                response = generate_response([prompt])                            
            elif model_name == 'gem-f' or model_name == 'gem-f-l':
                response = gemini_generate_response.generate_responses([prompt])
            else: # tgi open model inference
                tgi_data["inputs"] = prompt + "\nNow, please generate a response to the query below. The generated data must include both the query and the correct answer key which include tool and parameters inside."
                tgi_res = requests.post(tgi_url, json=tgi_data)                        
                tgi_res = tgi_res.json()                
                response = [{}]        
                response[0]["text"] = tgi_res['generated_text']                    
            
            for filter_idx, filter in enumerate(filters):
                responses = filter.filter(response)
                
            filtered = True            
            for idx, res in enumerate(responses):                             
                filtered = False
                if idx != 0:
                    raise ValueError("multiple generation")             
                response_datasets.append(res)
                gt["generated"] = res
                gt["results"] = {
                    "tool": gt["answer"]["name"] == res["answer"]["tool"],
                    "arguments": gt["answer"]["arguments"] == res["answer"]["parameters"]
                }
                print(gt["results"])                
            if filtered:                
                print(response[0]["text"])
                raise ValueError("filtered")             
            output_file.write(json.dumps(gt, ensure_ascii=False)+"\n")
            output_file.flush()    
                
        
            print(f"--- Prompt {i+1} / {len(prompts_info)}, len(datasets): {len(response_datasets)} ---")    
            
        except Exception as e:
            print(f'error: {e}, index: {i}')
            gt["generated"] = {"query": f"err: {e}", "answer": {"tool": "err", "parameters": "err"}}
            gt["results"] = {"tool": False, "arguments": False}
            output_file.write(json.dumps(gt, ensure_ascii=False)+"\n")
            output_file.flush()  

inference(prompts_info_base, output_file_base)
#inference(prompts_info_ours, output_file_ours)

# t0.1 - 148/150 base
# t0.1 - 127/150 ours