import pandas as pd
from typing import List, Tuple

def evaluate_files(file_paths: List[str],
                   wrong_output_path: str = None
                  ) -> Tuple[pd.DataFrame, dict, dict]:
    """
    Args:
        file_paths: 평가할 TSV 파일 경로 리스트 (예: ["a.tsv", "b.tsv", "c.tsv"])
        wrong_output_path: 모든 잘못된 예시를 저장할 TSV 경로. None 이면 저장 안 함.
    Returns:
        wrong_df: 모든 파일에서 틀린 예시만 모은 DataFrame
        per_file_metrics: {파일명: {"plan": acc, "arguments": acc, "all": acc}}
        overall_metrics: {"plan": acc, "arguments": acc, "all": acc}
    """
    per_file_metrics = {}
    wrong_dfs = []
    all_dfs = []

    for fp in file_paths:
        df = pd.read_csv(fp, sep='\t')
        all_dfs.append(df)

        # 'pass' 문자열을 1, 'fail' 을 0 으로 바꿔서 mean() 으로 Accuracy 계산
        acc_plan = (df['plan'] == 'pass').mean()
        acc_args = (df['arguments'] == 'pass').mean()
        acc_all  = (df['all'] == 'pass').mean()

        per_file_metrics[fp] = {
            'plan': acc_plan,
            'arguments': acc_args,
            'all': acc_all
        }

        print(f"\n=== {fp} ===")
        print(f"Plan accuracy      : {acc_plan:.2%}")
        print(f"Arguments accuracy : {acc_args:.2%}")
        print(f"All accuracy       : {acc_all:.2%}")

        # 틀린 행만 추출
        wrong = df[(df['plan'] != 'pass') |
                   (df['arguments'] != 'pass') |
                   (df['all'] != 'pass')].copy()
        wrong['source_file'] = fp
        wrong_dfs.append(wrong)


    # 모든 틀린 예시 합치기
    wrong_df = pd.concat(wrong_dfs, ignore_index=True)
    if wrong_output_path:
        wrong_df.to_csv(wrong_output_path, sep='\t', index=False)
        print(f"\n[Saved wrong cases to {wrong_output_path}]")

    wrong_df = pd.concat(wrong_dfs, ignore_index=True)
    if wrong_output_path:
        wrong_df.to_csv(wrong_output_path, sep='\t', index=False)
        print(f"\n[Saved wrong cases to {wrong_output_path}]")

    # 5) wrong_df를 읽어서 plan 별로 틀린 것들을 파일명과 함께 출력
    if not wrong_df.empty:
        print("\n=== Wrong Cases by GT Plan ===")
        for plan_name, group in wrong_df.groupby('plan'):
            print(f"\nPlan {plan_name}:")
            for _, row in group.iterrows():
                print(f"  File: {row['source_file']},  Row idx: {row.name}")
    else:
        print("\nNo wrong cases found.")

    return wrong_df, per_file_metrics

if __name__ == "__main__":
    files = ["logs/llama-base-e4.tsv", "logs/o4base_it-base.tsv", "logs/gemini_it-base.tsv"]
    wrong_df, per_file_metrics = evaluate_files(
        files,
        wrong_output_path="logs/tmp_base_failed.tsv"
    )
