import os
import pandas as pd

flist = os.listdir("datasets/")

source_list = []
target_list = []
for f in flist:
    if 'baseline' in f:        
        source_file = f.split('baseline')[0][:-1]+f.split('baseline')[1]
        source_path = os.path.join("datasets/", source_file)
        target_path = os.path.join("datasets/", f)
        source_list.append(source_path)
        target_list.append(target_path)

print("Source files:", source_list)
print("Target files:", target_list)

# Validate lengths
if len(source_list) != len(target_list):
    raise ValueError(f"Number of source files ({len(source_list)}) and target files ({len(target_list)}) must match.")

# Loop through each source-target pair
for source_path, target_path in zip(source_list, target_list):
    # Check existence
    if not os.path.isfile(source_path):
        raise FileNotFoundError(f"Source file not found: {source_path}")
    if not os.path.isfile(target_path):
        raise FileNotFoundError(f"Target file not found: {target_path}")

    # Load dataframes
    df_a = pd.read_csv(source_path, sep='\t', dtype={'candidates': object})
    df_b = pd.read_csv(target_path, sep='\t', dtype={'candidates': object})

    # Overwrite the 'candidates' column by position
    df_b['candidates'] = df_a['candidates'].values

    # Save back to the same target file
    df_b.to_csv(target_path, sep='\t', index=False)
    print(f"Updated candidates in {target_path} using {source_path}")