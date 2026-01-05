import pandas as pd
from pathlib import Path

# Paths
input_path = Path("it2_nonNR_tc_filtered_gen_noise.tsv")
output_path = Path("it2_init.tsv")

# Read TSV
df = pd.read_csv(input_path, sep="\t", dtype=str)

# Column renaming map
rename_map = {
    "rewrited_query": "ori_rewrited_query",
    "new_rewrited_query": "rewrited_query",
    # handle possible typo: 'quey' instead of 'query'
    "quey": "ori_query",
    "noise_query": "query",
    # if the file actually uses 'query', not 'quey', include this fallback
    "query": "ori_query",
}

# Keep only keys that exist in the frame to avoid KeyError
rename_map = {old: new for old, new in rename_map.items() if old in df.columns}

df = df.rename(columns=rename_map)

# Save as TSV without the index
df.to_csv(output_path, sep="\t", index=False)

print(f"Saved transformed file to: {output_path}")
