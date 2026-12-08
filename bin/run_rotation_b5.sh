#!/bin/bash
SRC="/workspaces/rotation"
DATE="nov15"
NUM=12
input_file="$SRC/input_data/${DATE}_${NUM}.json"

if [[ ! -f "$input_file" ]]; then
    echo "Error: input file not found: $input_file" >&2
    exit 1
fi

DB="$SRC/database/B5_dynamo.json"
OUT="$SRC/output/${DATE}_${NUM}.docx"

python3 ${SRC}/rotation.py --players_file ${input_file} --players_db ${DB} --num_starters 9 --docx_file ${OUT}
