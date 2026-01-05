import json
import glob
from typing import List
from collections import Counter

def merge_jsonl(file_list: List[str], output_path: str) -> None:
    seen_keys = set()
    merged_records = []
    total_count = 0
    duplicate_count = 0

    for file_path in file_list:
        with open(file_path, 'r', encoding='utf-8') as f:
            for line in f:
                total_count += 1
                data = json.loads(line)

                # 1) turn_idx 추가
                turn_idx = len(data.get('conversation_history', [])) + 1
                data['turn_idx'] = turn_idx

                # 2) 중복 판단용 키 생성
                key = (
                    data.get('query', '') + '|' +
                    data.get('rewrited_query', '') + '|' +
                    json.dumps(data.get('answer', {}), ensure_ascii=False, sort_keys=True)
                )

                # 3) 중복 제거
                if key in seen_keys:
                    duplicate_count += 1
                    continue

                seen_keys.add(key)
                merged_records.append(data)

    unique_count = len(merged_records)

    # 통계 출력
    print(f"Total records processed: {total_count}")
    print(f"Duplicates removed:    {duplicate_count}")
    print(f"Unique records to write: {unique_count}\n")

    # --- 추가: 턴별 분포 계산 및 출력 ---
    turn_counter = Counter(rec['turn_idx'] for rec in merged_records)
    print("Turn Index Distribution:")
    for turn_idx in sorted(turn_counter):
        cnt = turn_counter[turn_idx]
        pct = cnt / unique_count * 100 if unique_count else 0
        print(f"  Turn {turn_idx:2d}: {cnt} records, {pct:5.2f}%")
    print()

    # 통합 파일로 저장
    with open(output_path, 'w', encoding='utf-8') as out_f:
        for record in merged_records:
            out_f.write(json.dumps(record, ensure_ascii=False) + '\n')

if __name__ == '__main__':
    # glob 으로 파일 리스트 생성 예시
    file_list = glob.glob('*.jsonl')
    print(file_list)
    merge_jsonl(file_list, 'merged_output.jsonl')
