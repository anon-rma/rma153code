from utils.frequently_used_tools import read_jsonl, save_jsonl
from collections import defaultdict

def filter_by_plan_limit(datas, limit_per_plan=40):
    plan_counter = defaultdict(int)
    new_datas = []

    for data in datas:
        plan = data.get("answer", {}).get("plan")
        if plan and plan_counter[plan] < limit_per_plan:
            new_datas.append(data)
            plan_counter[plan] += 1

    return new_datas

datas = read_jsonl("gpt41_datagen/it1_s1_o.jsonl")
new_datas = filter_by_plan_limit(datas)
save_jsonl("gpt41_datagen/it1_s1.jsonl", new_datas)