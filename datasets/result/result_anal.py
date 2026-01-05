import pandas as pd
import ast

def compute_multi_tsv_inner_file(file_list, selected_plans):
    """
    - file_list: 평가할 TSV 파일 경로 리스트
    - selected_plans: 관심 플랜 리스트
    """
    acc_dfs = []

    for path in file_list:
        df = pd.read_csv(path, sep='\t', dtype=str)
        df['gt_plan'] = df['gt'].apply(
            lambda x: ast.literal_eval(x).get('plan') if pd.notnull(x) else None
        )
        df['correct'] = df['all'].str.lower() == 'pass'
        df_sel = df[df['gt_plan'].isin(selected_plans)]
        df_sel = df
        if df_sel.empty:
            print(f"[경고] {path}에 선택된 플랜 데이터가 없습니다.")
            continue

        pivot = df_sel.pivot_table(
            index='gt_plan',
            columns='file',
            values='correct',
            aggfunc='mean'
        ) * 100

        # 외부TSV|내부파일 형태로 컬럼명 변경
        new_cols = {col: f"{path}|{col}" for col in pivot.columns}
        pivot = pivot.rename(columns=new_cols)
        acc_dfs.append(pivot)

    if not acc_dfs:
        print("유효한 데이터가 하나도 없습니다.")
        return

    # 1) 모든 pivot DataFrame을 오른쪽으로 합치기
    result = pd.concat(acc_dfs, axis=1)

    # 2) 내부 파일명 기준으로 컬럼 정렬
    sorted_cols = sorted(
        result.columns,
        key=lambda col: col.split('|', 1)[1]
    )
    result = result[sorted_cols]

    # 3) 컬럼별 매크로 평균 계산 (NaN 제외) 후 맨 아래 'Macro' 행으로 추가
    macro_avg = result.mean(axis=0, skipna=True)
    result.loc['Macro'] = macro_avg

    # 4) 출력 (결측치는 'N/A', 소수점 둘째 자리 포맷)
    print("플랜별 × (외부TSV|내부파일) 정확도 (맨 아래 ‘Macro’는 컬럼별 평균):")
    print(result.fillna("N/A").to_string(float_format="{:.4f}".format))

    # 5) 결과를 TSV로 저장
    result.to_csv(
        "result.tsv",
        sep='\t',
        index=True,
        na_rep="N/A",
        float_format="%.2f"
    )


if __name__ == "__main__":
    file_list = [
        #"rma_complex.tsv",
        #"complex_rewrite_gemini.tsv",        
        #"complex_history_gemini.tsv"
        #"base_rewrite_gt.tsv",
        # "../manual/phi-history.tsv",
        # "../manual/phi-rewrite.tsv",
        "phi4-rewrite-complex.tsv",
        "phi4-history-complex.tsv",        
    ]
    selected_plans = [
        'ACTION_EDIT_ALARM', 'ACTION_EDIT_CONTACT', 'ACTION_EDIT_DOCUMENT',
        'ACTION_EDIT_VIDEO', 'ACTION_INSERT_CONTACT', 'ACTION_INSERT_EVENT',
        'ACTION_NAVIGATE_TO_LOCATION', 'ACTION_OPEN_CONTENT',
        'dial', 'play_music', 'play_video', 'search_location',
        'send_email', 'send_message'
    ]
    compute_multi_tsv_inner_file(file_list, selected_plans)
