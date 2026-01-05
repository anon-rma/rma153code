import os
import glob
import json
import ast
import pandas as pd

def compute_plan_percentages_from_tsv(tsv_folder: str) -> pd.DataFrame:
    plan_file_counts = {}   # { plan: { filename: count, ... }, ... }
    file_totals = {}        # { filename: total_rows, ... }

    pattern = os.path.join(tsv_folder, '*.tsv')
    for path in glob.glob(pattern):
        fname = os.path.basename(path)
        # TSV 읽기
        df = pd.read_csv(path, sep='\t', dtype=str)
        # answer 컬럼 파싱해서 plan 추출
        plans = (
            df['answer']
            .dropna()
            .apply(lambda s: ast.literal_eval(s).get('plan'))
            .dropna()
        )
        total = len(df)  # 파일의 전체 레코드 수
        file_totals[fname] = total

        # plan별 카운트
        for plan, cnt in plans.value_counts().items():
            plan_file_counts.setdefault(plan, {})[fname] = cnt

    # 건수 DataFrame (행=plan, 열=filename)
    df_counts = (
        pd.DataFrame.from_dict(plan_file_counts, orient='index')
          .fillna(0)
          .astype(int)
    )

    # 퍼센티지 계산
    totals = pd.Series(file_totals)
    df_pct = df_counts.div(totals, axis=1) * 100
    df_pct = df_pct.round(2)

    # TOTAL_RECORDS 행 추가
    df_pct.loc['TOTAL_RECORDS'] = totals

    return df_pct

def compute_plan_percentages(jsonl_folder: str):
    # plan 별, 파일별 건수 저장용 dicts
    plan_file_counts = {}
    file_totals = {}

    # datasets/ 폴더 안의 모든 .jsonl 파일 순회
    pattern = os.path.join(jsonl_folder, '*.jsonl')
    for path in glob.glob(pattern):
        fname = os.path.basename(path)
        total = 0
        counts = {}

        with open(path, 'r', encoding='utf-8') as f:
            for line in f:
                data = json.loads(line)
                plan = data.get('answer', {}).get('plan')
                if plan is None:
                    continue
                counts[plan] = counts.get(plan, 0) + 1
                total += 1

        file_totals[fname] = total
        for plan, cnt in counts.items():
            plan_file_counts.setdefault(plan, {})[fname] = cnt

    # 건수 데이터프레임 (행=plan, 열=filename)
    df_counts = (
        pd.DataFrame.from_dict(plan_file_counts, orient='index')
          .fillna(0)
          .astype(int)
    )

    # 파일별 전체 레코드를 비율로 환산
    totals = pd.Series(file_totals)
    df_pct = df_counts.div(totals, axis=1) * 100
    df_pct = df_pct.round(2)

    # 맨 아래에 TOTAL_RECORDS 행 추가 (정수형 그대로)
    df_pct.loc['TOTAL_RECORDS'] = totals

    return df_pct

if __name__ == '__main__':
    # df = compute_plan_percentages('datasets')
    # df.to_csv('datasets/plan_distribution.csv', index=True, sep='\t', header=True)
    # print(df)

    # #만약 퍼센티지 테이블과 별개로 단순히 파일별 총개수만 보고 싶으면:
    # print("\n파일별 전체 데이터 개수:")
    # for fname, total in df.loc['TOTAL_RECORDS'].items():
    #     print(f"{fname}: {int(total)}")

    df = compute_plan_percentages_from_tsv('datasets/train/')
    df.to_csv('datasets/train/plan_distribution.csv', index=True, sep='\t', header=True)
    print(df)
