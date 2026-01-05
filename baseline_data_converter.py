import json
import os
import re
import argparse

def load_query_map(path):
    """Generate a mapping from unique_idx to query for a TurnX JSONL file."""
    mapping = {}
    with open(path, 'r', encoding='utf-8') as f:
        for line in f:
            record = json.loads(line)
            mapping[record['unique_idx']] = record['query']
    return mapping


def rewrite_generic(target_path, map_paths, sample_n=5):
    """Rewrite conversation_history in the target JSONL using mappings from previous turn files."""
    # Load all mapping files
    maps = [load_query_map(path) for path in map_paths]
    # Determine which turns correspond to these maps (Turn 2, Turn 3, ...)
    prev_turns = list(range(2, 2 + len(maps)))
    # The target turn index to update
    target_turn = prev_turns[-1] + 1

    out_path = os.path.splitext(target_path)[0] + '_modified.jsonl'
    total_count = 0
    changed_count = 0
    unchanged_count = 0
    sample_shown = 0

    with open(target_path, 'r', encoding='utf-8') as f_in, \
         open(out_path, 'w', encoding='utf-8') as f_out:

        for line in f_in:
            total_count += 1
            record = json.loads(line)
            old_history = record.get('conversation_history', [])
            segments = record['unique_idx'].split('-')
            new_history = []

            # Update each entry in conversation_history
            for entry in old_history:
                match = re.match(r"\s*turn\s+(\d+):", entry, re.IGNORECASE)
                if not match:
                    new_history.append(entry)
                    continue

                turn_num = int(match.group(1))
                if turn_num in prev_turns:
                    lhs, rhs = entry.split(' -> ', 1)
                    prefix = lhs.split(':', 1)[0] + ':'
                    offset = 2 * (target_turn - turn_num)
                    prev_uid = (
                        '-'.join(segments[:-offset])
                        if offset < len(segments)
                        else record['unique_idx']
                    )
                    map_index = prev_turns.index(turn_num)
                    new_query = maps[map_index].get(prev_uid)
                    if new_query:
                        new_history.append(f"{prefix} {new_query} -> {rhs}")
                    else:
                        print(
                            f"Warning: mapping for turn {turn_num} (uid={prev_uid}) not found."
                        )
                        new_history.append(entry)
                else:
                    new_history.append(entry)

            record['conversation_history'] = new_history
            f_out.write(json.dumps(record, ensure_ascii=False) + '\n')

            # Detect changes between old and new entries
            differences = []
            for old_e, new_e in zip(old_history, new_history):
                if '->' in old_e and '->' in new_e:
                    old_lhs = old_e.split(' -> ', 1)[0]
                    new_lhs = new_e.split(' -> ', 1)[0]
                    if old_lhs != new_lhs:
                        differences.append((old_lhs, new_lhs))

            if differences:
                changed_count += 1
                if sample_shown < sample_n:
                    print(f"\nSample {sample_shown+1}: turns {prev_turns} -> {target_turn}")
                    for old_q, new_q in differences:
                        print(f"{old_q}  →  {new_q}")
                    sample_shown += 1
            else:
                unchanged_count += 1

    # Print summary statistics
    print(f"\nProcessing complete: {out_path}")
    print(f"Total records: {total_count}")
    print(f"Records changed: {changed_count}")
    print(f"Records unchanged: {unchanged_count}")


def main():
    parser = argparse.ArgumentParser(
        description=
        "Generic script to rewrite conversation_history for a target Turn using previous turns' mappings."
    )
    parser.add_argument(
        '--maps',
        nargs='+',
        required=True,
        help=
        "List of JSONL mapping files for previous turns (e.g., Turn2, Turn3, ...)."
    )
    parser.add_argument(
        '--target',
        required=True,
        help="Target JSONL file to be rewritten (e.g., Turn5 file)."
    )
    parser.add_argument(
        '--sample',
        type=int,
        default=5,
        help="Number of examples to display (default: 5)."
    )
    args = parser.parse_args()

    rewrite_generic(args.target, args.maps, args.sample)

if __name__ == '__main__':
    main()


# python3 baseline_data_converter.py --maps datasets/it2_s1_filtered.jsonl datasets/it3_s1_filtered.jsonl datasets/it4_s1_filtered.jsonl --target datasets/it5_s1_filtered.jsonl
# python3 baseline_data_converter.py --maps datasets/it2_s1_filtered.jsonl datasets/it3_s1_filtered.jsonl --target datasets/it4_s1_filtered.jsonl
# python3 baseline_data_converter.py --maps datasets/it2_s1_filtered.jsonl --target datasets/it3_s1_filtered.jsonl


# python3 baseline_data_converter.py --maps datasets/it2_s1_filtered.jsonl datasets/it3_s1_filtered.jsonl datasets/it4_s1_filtered.jsonl --target datasets/it5_s1_complex_filtered.jsonl
# python3 baseline_data_converter.py --maps datasets/it2_s1_filtered.jsonl datasets/it3_s1_filtered.jsonl --target datasets/it4_s1_complex_filtered.jsonl
# python3 baseline_data_converter.py --maps datasets/it2_s1_filtered.jsonl --target datasets/it3_s1_complex_filtered.jsonl