import pdb
import os
import json

apis = []
with open("../apis/api_v3.0.1.jsonl", "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                data = json.loads(line)
                apis.append(data["name"])

def s3_analy():    
    file_name = 'it1_s3_o3_debug.jsonl'

    len_gen_data_t = {}
    len_gen_data_f = {}
    s3_apis = set()
    with open(file_name, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                data = json.loads(line)                
                s3_apis.add(data['next_turn_function_name'])
                key = data['prev_plan'] + ' - ' + data["next_turn_function_name"]
                if data["rewrited_query"] == "":                                
                    len_gen_data_f[key] = len_gen_data_f.get(key, 0) + 1
                else:
                    len_gen_data_t[key] = len_gen_data_t.get(key, 0) + 1                    
    #print(len_gen_data_t)
    #print(len_gen_data_f)
    sorted_keys = sorted(
    len_gen_data_f.keys(),
    key=lambda k: (len_gen_data_f[k] / len_gen_data_t[k]) if (k in len_gen_data_t and len_gen_data_t[k] != 0) else float("-inf"),
    reverse=True
    )

    for key in sorted_keys:
        if key in len_gen_data_t and len_gen_data_t[key] != 0:
            print(f"{key}, {len_gen_data_t[key]}, {len_gen_data_f[key]}, {round(len_gen_data_f[key] / (len_gen_data_t[key] + len_gen_data_f[key]) * 100, 2)}")
        else:
            print(f"not in the {key}, {0}, {len_gen_data_f[key]}")

    for api in apis:
        if api not in s3_apis:
            print(f"{api} is not included")

    # ACTION_VIEW_CONTACT - dial 100%
    # ACTION_EDIT_CONTACT - search_location, 3, 7, 70.0
    # ACTION_EDIT_CONTACT - ACTION_NAVIGATE_TO_LOCATION, 3, 7, 70.0
    # ACTION_INSERT_CONTACT - search_location, 3, 7, 70.0
    # ACTION_EDIT_CONTACT - dial, 4, 6, 60.0
    # get_contact_info - send_email, 4, 6, 60.0
    # get_contact_info - search_location, 4, 6, 60.0
    # get_contact_info - ACTION_NAVIGATE_TO_LOCATION, 4, 6, 60.0
    # ACTION_INSERT_CONTACT - send_email, 5, 5, 50.0
    # get_contact_info - dial, 5, 5, 50.0
    # ACTION_INSERT_CONTACT - dial, 6, 4, 40.0
    # ACTION_INSERT_EVENT - search_location, 6, 4, 40.0
    # ACTION_INSERT_EVENT - ACTION_NAVIGATE_TO_LOCATION, 6, 4, 40.0
    # get_contact_info - send_message, 7, 3, 30.0

def s4_analy():    
    file_name = 'it1_s3_o3_idx.jsonl'
    target_file = 'it1_s4_o3.jsonl'
    query_dict = {}
    plan_cnt_dict = {}
    plan_dict = {}
    s4_apis = set()
    with open(file_name, "r", encoding="utf-8") as f:
        for line in f:
            try:
                line = line.strip()
                if line:
                    data = json.loads(line)                
                    plan = data['next_turn_function_name']
                    plan_dict[plan] = plan_dict.get(plan, 0) + 1
                    plan_cnt_dict[plan] = plan_cnt_dict.get(plan, 0) + 1
                    if data["rewrited_query"] in query_dict:                    
                        if query_dict[data['rewrited_query']] != plan:
                            raise ValueError(f"s3 Conflicting: {data['rewrited_query']} - {query_dict[data['rewrited_query']]} vs {plan}")
                    else:
                        query_dict[data['rewrited_query']] = plan                        
            except Exception as e:                
                print(e)                
    
    s4_plan_cnt_dict = {}
    s4_plan_fail_cnt_dict = {}    
    with open(target_file, "r", encoding="utf-8") as f:
        for line in f:
            try:
                line = line.strip()
                if line:
                    data = json.loads(line)
                    plan = data["answer"]["name"]
                    s4_apis.add(plan)
                    query = data["query"]
                    if plan == 'N/A':
                        o_plan = query_dict[query]
                        s4_plan_fail_cnt_dict[o_plan] = s4_plan_fail_cnt_dict.get(o_plan, 0) + 1
                        s4_plan_cnt_dict[o_plan] = s4_plan_cnt_dict.get(o_plan, 0) + 1
                    else:                        
                        s4_plan_cnt_dict[plan] = s4_plan_cnt_dict.get(plan, 0) + 1
            except Exception as e:
                print(e)

    #print(s4_plan_cnt_dict)
    #print(s4_plan_fail_cnt_dict)

    sorted_keys = sorted(
    s4_plan_fail_cnt_dict.keys(),
    key=lambda k: round(s4_plan_fail_cnt_dict[k] / plan_cnt_dict[k], 2) * 100 if k in plan_cnt_dict else float("-inf"),
    reverse=True
    )

    for key in sorted_keys:
        if key in plan_cnt_dict:
            percentage = round(s4_plan_fail_cnt_dict[key] / plan_cnt_dict[key], 2) * 100
            print(f"{key}: {plan_cnt_dict[key]}, {s4_plan_fail_cnt_dict[key]}, {percentage}%")
        else:
            print('not in', key, 0, s4_plan_fail_cnt_dict[key])
    # ACTION_INSERT_EVENT: 54, 50, 93.0%
    # ACTION_VIEW_PLAYLIST: 55, 29, 53.0%
    # search_location: 46, 14, 30.0%
    # ACTION_EDIT_CONTACT: 40, 10, 25.0%
    # ACTION_INSERT_CONTACT: 109, 20, 18.0%

    for api in apis:
        if api not in s4_apis:
            print(f"{api} is not included")
s3_analy()
#s4_analy()