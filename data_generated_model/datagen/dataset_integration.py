import json
import pdb

file_paths = ['it2_s1.jsonl', 'it2_s2.jsonl', 'it2_s3.jsonl', 'it2_s4.jsonl']
o_file_paths = ['None', 'it2_s2_idx.jsonl', 'it2_s3_idx.jsonl', 'd_it3_s1.jsonl']

# query, rewrited_query 중복이 없는지 확인
# step1.jsonl 파일을 읽어 query를 key로, unique_idx를 value로 하는 매핑(dict) 생성

def differentiate_gen_data(plan1, plan2):
    for key in plan1:
        if plan1[key] != plan2[key]:
            print(f"Mismatch in {key}: {plan1[key]} vs {plan2[key]}")

def s2_integrate(start_file, end_file, output_file):    
    query_to_unique = {}
    start_total_cnt = start_suc_cnt = 0
    end_total_cnt = end_suc_cnt = 0
    start_plans = {}
    end_plans = {}
    with open(start_file, 'r', encoding='utf-8') as f:
        for line in f:
            if line.strip():
                data = json.loads(line)
                
                plan = data["answer"]["name"]                
                start_plans[plan] = start_plans.get(plan, 0) + 1
                start_total_cnt += 1
                if 'rewrited_query' in data: # multi-turn                    
                    conv_history = [conv for conv in data.get('conversation_history')]
                    conv = "-".join(conv_history)                
                    query = data.get('rewrited_query')
                else: # single-turn                
                    conv = ''
                    query = data.get('query')
                    
                key = conv + query
                unique_idx = data.get('unique_idx')
                if key is not None and unique_idx is not None:
                    query_to_unique[key] = data
                    start_suc_cnt += 1
                else:
                    print(f"Missing query or unique_idx in line: {data}")
                    query_to_unique['NA'] = data

    with open(end_file, 'r', encoding='utf-8') as f_in, open(output_file, 'w', encoding='utf-8') as f_out:
        for line in f_in:
            if line.strip():
                data = json.loads(line)
                end_total_cnt += 1
                plan = data["answer"]["name"]
                end_plans[plan] = end_plans.get(plan, 0) + 1                
                ch = data.get('conversation_history')
                if len(ch) > 0:                
                    conv_history = [conv for conv in data.get('conversation_history')]
                    conv = "-".join(conv_history)                                    
                else: # single-turn
                    conv = ''
                query = data.get('query')
                
                key = conv + query
                if key in query_to_unique:
                    matched_data = query_to_unique[key]
                    data['unique_idx'] = matched_data['unique_idx']
                    if 'conversation_history' in matched_data:
                        data['conversation_history'] = matched_data['conversation_history']
                    else:
                        data['conversation_history'] = []
                    f_out.write(json.dumps(data, ensure_ascii=False) + "\n")
                    end_suc_cnt += 1
                else:
                    continue
                    #print(f'{key} not matched, query: {query}')
                    #key 없다는건 LLM Generation 과정에서 뺴먹었을지도
    
    #print(f"Total lines in {start_file}: {start_total_cnt}, Successful lines: {start_suc_cnt}")
    #print(f"Total lines in {end_file}: {end_total_cnt}, Successful lines: {end_suc_cnt}")
    #print(f"Start plans: {start_plans}")
    print(f"End plans: {end_plans}")                
    print(f"Len plans: {len(end_plans)}")
    #differentiate_gen_data(start_plans, end_plans)    

def s3_integrate(start_file, end_file, output_file):    
    # step1.jsonl 파일을 읽어 query를 key로, unique_idx를 value로 하는 매핑(dict) 생성    
    query_to_unique = {}

    start_total_cnt = start_suc_cnt = 0
    end_total_cnt = end_suc_cnt = 0
    start_plans = {}
    end_plans = {}

    with open(start_file, 'r', encoding='utf-8') as f:
        for line in f:
            if line.strip():
                data = json.loads(line)            
                query = data.get('query')                
                conv_history = [conv for conv in data.get('conversation_history')]
                conv = "-".join(conv_history)                
                key = conv + query
                unique_idx = data.get('unique_idx')
                if key is not None and unique_idx is not None:
                    query_to_unique[key] = data
                    start_suc_cnt += 1
                start_total_cnt += 1

    # step2.jsonl 파일을 읽어 query에 해당하는 unique_idx를 추가한 후 결과 저장
    with open(end_file, 'r', encoding='utf-8') as f_in, open(output_file, 'w', encoding='utf-8') as f_out:
        for line in f_in:
            if line.strip():
                data = json.loads(line)            
                end_total_cnt += 1
                query = data.get('query')
                conv_history = [conv for conv in data.get('conversation_history')]
                conv = "-".join(conv_history)                                
                next_plan = data.get('next_turn_function_name')
                next_turn_query = data.get('next_turn_query')
                if next_turn_query == '': # next_turn_query가 생성되지 않은 예시는 버림
                    #print("skipped")
                    continue
                if next_plan is None:
                    #print("next_turn None skipped") # 후처리 코드 수정 필요
                    continue

                key = conv + query                                                    
                # query가 일치하는 경우 unique_idx 추가            
                if key in query_to_unique:                
                    data['unique_idx'] = query_to_unique[key]["unique_idx"] + '-' + next_plan
                else:                
                    #data['unique_idx'] = 'NA'
                    #print(f'{key} not matched')                
                    continue

                end_plans[next_plan] = end_plans.get(next_plan, 0) + 1
                f_out.write(json.dumps(data, ensure_ascii=False) + "\n")
                end_suc_cnt += 1
            
    #print(f"Total lines in {start_file}: {start_total_cnt}, Successful lines: {start_suc_cnt}")
    #print(f"Total lines in {end_file}: {end_total_cnt}, Successful lines: {end_suc_cnt}")
    #print(f"Start plans: {start_plans}")
    print(f"End plans: {end_plans}")                    
    print(f"Len plans: {len(end_plans)}")
    #pdb.set_trace()    


def format_convert(data, u_key):
    converted_data = {}
    turn_idx = len(data['conversation_history']) + 1
    history = f"turn {turn_idx}: {data['query']} -> {data['device_response']}"
    data['conversation_history'].append(history)
    converted_data["conversation_history"] = data['conversation_history']
    converted_data["query"] = data["next_turn_query"]
    converted_data["rewrited_query"] = data["rewrited_query"]
    converted_data["answer"] = data["answer"]
    converted_data["unique_idx"] = data["unique_idx"] + '-' + u_key
    return converted_data

def s4_integrate(start_file, end_file, output_file):    
    # step1.jsonl 파일을 읽어 query를 key로, unique_idx를 value로 하는 매핑(dict) 생성

    query_to_unique = {}

    start_total_cnt = start_suc_cnt = 0
    end_total_cnt = end_suc_cnt = 0
    start_plans = {}
    end_plans = {}    
    with open(start_file, 'r', encoding='utf-8') as f:
        for line in f:
            if line.strip():
                try:
                    data = json.loads(line)            
                    start_total_cnt += 1
                    query = data.get('query')
                    ans = data.get('answer')                
                    name = ans.get('name')
                    key = f'{query}-{name}'
                    
                    if query is not None and ans is not None:
                        if key in query_to_unique:
                            query_to_unique[key].append(ans)
                        else:
                            query_to_unique[key] = [ans]
                        start_suc_cnt += 1
                    else:
                        raise ValueError("Missing query or answer in line")
                except Exception as e:
                    print(f"Error processing: {e}")

    # step2.jsonl 파일을 읽어 query에 해당하는 unique_idx를 추가한 후 결과 저장        
    with open(end_file, 'r', encoding='utf-8') as f_in, open(output_file, 'w', encoding='utf-8') as f_out:
        for line in f_in:
            if line.strip():
                data = json.loads(line)            
                end_total_cnt += 1
                query = data.get('rewrited_query')            
                next_func = data.get('next_turn_function_name')
                key = f'{query}-{next_func}'
                
                if key in query_to_unique:
                    u_key = str(len(query_to_unique[key]))
                    answer = query_to_unique[key].pop()
                    data['answer'] = answer
                else:                
                    #data['answer'] = 'NA'                    
                    #print(f'{key} not matched')
                    continue
                
                data = format_convert(data, u_key)
                end_plans[next_func] = end_plans.get(next_func, 0) + 1
                f_out.write(json.dumps(data, ensure_ascii=False) + "\n")
                end_suc_cnt += 1

    #print(f"Total lines in {start_file}: {start_total_cnt}, Successful lines: {start_suc_cnt}")
    #print(f"Total lines in {end_file}: {end_total_cnt}, Successful lines: {end_suc_cnt}")
    #print(f"Start plans: {start_plans}")
    print(f"End plans: {end_plans}")                    
    #print(f"Len plans: {len(end_plans)}")
    #pdb.set_trace() 

import argparse
parser = argparse.ArgumentParser(description="data integration")

# 인자 추가 (예: 이름과 나이)
parser.add_argument('--step', type=str, required=True, help='사용자 이름')
parser.add_argument('--s_file', type=str, required=True, help='start_file')
parser.add_argument('--e_file', type=str, required=True, help='end_file')
parser.add_argument('--o_file', type=str, required=True, help='out_file')

# 인자 파싱
args = parser.parse_args()

if args.step == 's2':
    s2_integrate(args.s_file, args.e_file, args.o_file)
elif args.step == 's3':
    s3_integrate(args.s_file, args.e_file, args.o_file)
elif args.step == 's4':
    s4_integrate(args.s_file, args.e_file, args.o_file)

# s2_integrate(file_paths[0], file_paths[1], o_file_paths[1])
# s3_integrate(o_file_paths[1], file_paths[2], o_file_paths[2])
# s4_integrate(file_paths[3], o_file_paths[2], o_file_paths[3])