# from utils.frequently_used_tools import read_jsonl, save_jsonl
# from collections import defaultdict
# import json
# import pandas as pd
# import random


# datas = read_jsonl("gemini_datagen/it5_s1_filtered.jsonl")

# rows = []
# random.shuffle(datas)
# for data in datas[:10]:
#     rows.append({
#         "conversation_history": json.dumps(data.get("conversation_history", []), ensure_ascii=False),
#         "query":                  data.get("query", ""),
#         "rewrited_query":         data.get("rewrited_query", ""),
#     })

# # 3. DataFrame 생성
# df = pd.DataFrame(rows)

# # 4. TSV 포맷으로 저장
# df.to_csv("logs/rewrite_t5.tsv", sep="\t", index=False)    

from utils.frequently_used_tools import read_jsonl, save_jsonl
from collections import defaultdict

def filter_datas(datas, max_per_plan=30):
    """
    Filters the input list of data dictionaries so that for each unique answer.plan,
    at most `max_per_plan` entries are included in the returned list.

    Args:
        datas (list[dict]): List of data items, each containing an 'answer' key with a 'plan'.
        max_per_plan (int): Maximum number of items to include per unique plan.

    Returns:
        list[dict]: Filtered list of data items.
    """
    counts = defaultdict(int)
    new_datas = []

    for item in datas:
        plan = item.get('answer', {}).get('plan')
        if plan is None:
            # Skip items without a plan
            continue
        if counts[plan] < max_per_plan:
            new_datas.append(item)
            counts[plan] += 1

    return new_datas

datas = read_jsonl("datasets/gem_it5_nonnr_filtered.jsonl")
new_datas = filter_datas(datas, max_per_plan=30)
save_jsonl("datasets/gem_it5_filtered.jsonl", new_datas)
