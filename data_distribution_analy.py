import pandas as pd
import os
import glob
import argparse
import json
from collections import defaultdict, Counter

def analyze_jsonl_files(dir_path: str):
    """
    dir_path 내의 모든 .jsonl 파일을 순회하며,
    - 총 레코드 수
    - answer.plan 별 개수 및 비율
    을 출력합니다.
    """
    pattern = os.path.join(dir_path, 'it5*filtered.jsonl')
    file_list = glob.glob(pattern)
    if not file_list:
        print(f"No .jsonl files found in {dir_path!r}")
        return
    print(f"Found {len(file_list)} .jsonl files in {dir_path!r}")
    print(file_list)
    for file_path in sorted(file_list):
        plan_counts = {}
        total_count = 0

        with open(file_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    data = json.loads(line)
                except json.JSONDecodeError:
                    # 잘못된 라인은 건너뜁니다.
                    continue

                total_count += 1
                plan = data.get('answer', {}).get('plan', 'UNKNOWN')
                plan_counts[plan] = plan_counts.get(plan, 0) + 1

        # 결과 출력
        print(f"\n=== File: {os.path.basename(file_path)} ===")
        print(f"Total records: {total_count}")
        print("Plan distribution:")
        for plan, count in sorted(plan_counts.items(), key=lambda x: -x[1]):
            ratio = (count / total_count * 100) if total_count else 0
            print(f"  - {plan}: {count} ({ratio:.2f}%)")



def analyze_tsv_files(dir_path: str):
    """
    dir_path 내의 모든 .tsv 파일을 순회하며,
    - 총 레코드 수
    - answer.plan 별 개수 및 비율
    을 출력합니다.
    """
    pattern = os.path.join(dir_path, '*.tsv')
    file_list = glob.glob(pattern)
    if not file_list:
        print(f"No .tsv files found in {dir_path!r}")
        return

    for file_path in sorted(file_list):
        df = pd.read_csv(file_path, sep='\t', dtype=str)
        total_count = len(df)

        # plan별 집계
        plan_counts = {}
        import ast
        for ans_str in df['answer'].fillna(''):
            try:
                ans_json = ast.literal_eval(ans_str)                
                plan = ans_json.get('plan', 'UNKNOWN')
            except json.JSONDecodeError:
                plan = 'INVALID_JSON'
            plan_counts[plan] = plan_counts.get(plan, 0) + 1

        # 결과 출력
        print(f"\n=== File: {os.path.basename(file_path)} ===")
        print(f"Total records: {total_count}")
        print("Plan distribution:")
        for plan, count in sorted(plan_counts.items(), key=lambda x: -x[1]):
            pct = (count / total_count * 100) if total_count else 0
            print(f"  - {plan}: {count} ({pct:.2f}%)")

def view_data_distribution(file_list):
    # plan_counts[plan][file_path] = count
    plan_counts = defaultdict(Counter)
    # file_totals[file_path] = total_records_in_file
    file_totals = {}

    # First pass: count plans in each file
    for file_path in file_list:
        counter = Counter()
        total = 0

        with open(file_path, 'r', encoding='utf-8') as f:
            for line in f:
                record = json.loads(line)
                plan = record.get('answer', {}).get('plan', 'UNKNOWN')
                counter[plan] += 1
                total += 1

        file_totals[file_path] = total
        for plan, cnt in counter.items():
            plan_counts[plan][file_path] = cnt

    # Second pass: print per-plan, per-file breakdown
    for plan in sorted(plan_counts):
        print(f'Plan: {plan}')
        for file_path in file_list:
            cnt = plan_counts[plan].get(file_path, 0)
            total = file_totals[file_path]
            pct = (cnt / total * 100) if total else 0
            print(f"  {file_path}: {cnt}개, {pct:.2f}%")
        print()

def view_data_distribution_nr(file_list):
    # plan_counts[plan_key][file_path] = count
    plan_counts = defaultdict(Counter)
    # file_totals[file_path] = total_records_in_file
    file_totals = {}

    # First pass: count per file, separating out *_NR
    for file_path in file_list:
        counter = Counter()
        total = 0

        with open(file_path, 'r', encoding='utf-8') as f:
            for line in f:
                record = json.loads(line)
                plan = record.get('answer', {}).get('plan', 'UNKNOWN')
                uidx = record.get('unique_idx', '')
                key = f"{plan}_NR" if uidx.endswith('_NR') else plan
                counter[key] += 1
                total += 1

        file_totals[file_path] = total
        for plan_key, cnt in counter.items():
            plan_counts[plan_key][file_path] = cnt

    # Determine base plan names (without the "_NR" suffix)
    base_plans = set()
    for key in plan_counts:
        if key.endswith('_NR'):
            base_plans.add(key[:-3])
        else:
            base_plans.add(key)

    # Second pass: print in order Plan -> Plan_NR for each base plan
    for base in sorted(base_plans):
        for variant in (base, f"{base}_NR"):
            if variant in plan_counts:
                print(f'Plan: {variant}')
                for file_path in file_list:
                    cnt = plan_counts[variant].get(file_path, 0)
                    total = file_totals[file_path]
                    pct = (cnt / total * 100) if total else 0
                    print(f"  {file_path}: {cnt}개, {pct:.2f}%")
                print()

def view_data_distribution_by_turn(file_path):
    """
    한 개의 JSONL 파일에 대해, plan 별로 turn_idx 별 기록 수와 비율을 출력합니다.
    """
    # plan_turn_counts[plan][turn_idx] = count
    plan_turn_counts = defaultdict(Counter)
    # plan_totals[plan] = total_records_for_plan
    plan_totals = Counter()

    # 파일 읽어들여 카운트
    with open(file_path, 'r', encoding='utf-8') as f:
        for line in f:
            record = json.loads(line)
            plan = record.get('answer', {}).get('plan', 'UNKNOWN')
            turn_idx = record.get('turn_idx', 'UNKNOWN')
            plan_turn_counts[plan][turn_idx] += 1
            plan_totals[plan] += 1

    # 결과 출력
    for plan in sorted(plan_turn_counts):
        total = plan_totals[plan]
        print(f'Plan: {plan} (총 {total}건)')
        # 숫자 형태의 turn_idx가 있을 경우 정렬되도록 처리
        for turn in sorted(plan_turn_counts[plan], key=lambda x: int(x) if str(x).isdigit() else x):
            cnt = plan_turn_counts[plan][turn]
            pct = (cnt / total * 100) if total else 0
            print(f"  Turn {turn}: {cnt}개, {pct:.2f}%")
        print()

if __name__ == '__main__':    
    #analyze_jsonl_files(args.dir)
    #analyze_tsv_files(args.dir)
    # Replace this list with your JSONL filenames

    dir_list = ['datasets', 'gemini_datagen', 'gpt41_datagen', 'integrated_datasets']
    target_file = ['it2_s1_filtered.jsonl', 'it3_s1_filtered.jsonl', 'it4_s1_filtered.jsonl', 'it5_s1_filtered.jsonl']    
    file_list = [os.path.join(dir, file) for dir in dir_list[:1] for file in target_file]    
    view_data_distribution_by_turn(file_list[0])
    #view_data_distribution(file_list)
    #view_data_distribution_nr(file_list)

