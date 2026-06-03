#!/bin/bash
set -u

TIMEOUT_SECONDS="${TIMEOUT_SECONDS:-90}"
STATUS="failed"
ERROR=""
RUN_LOG=""
RESULT_FILES=""

if [ "${1:-}" = "--codabench" ]; then
    INPUT_DIR="/app/input_data"
    OUTPUT_DIR="/app/output"
    SUBMISSION_DIR="/app/ingested_program"
else
    SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
    ROOT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
    INPUT_DIR="$ROOT_DIR/input_data"
    OUTPUT_DIR="$ROOT_DIR/sample_result_submission"
    SUBMISSION_DIR="$ROOT_DIR/sample_code_submission"
fi

mkdir -p "$OUTPUT_DIR"
WORK_DIR="$(mktemp -d "$OUTPUT_DIR/vm_submission_XXXXXX")"
RUN_LOG="$OUTPUT_DIR/run.log"
: > "$RUN_LOG"

cleanup() {
    rm -rf "$WORK_DIR"
}
trap cleanup EXIT

json_escape() {
    printf '%s' "$1" | sed 's/\\/\\\\/g; s/"/\\"/g; s/	/\\t/g'
}

write_summary() {
    mkdir -p "$OUTPUT_DIR"
    {
        printf '{\n'
        printf '  "status": "%s",\n' "$(json_escape "$STATUS")"
        printf '  "error": "%s",\n' "$(json_escape "$ERROR")"
        printf '  "timeout_seconds": %s,\n' "$TIMEOUT_SECONDS"
        printf '  "result_files": "%s",\n' "$(json_escape "$RESULT_FILES")"
        printf '  "run_log": "%s"\n' "$(json_escape "$RUN_LOG")"
        printf '}\n'
    } > "$OUTPUT_DIR/run_summary.json"
    echo "[*] Wrote run summary to $OUTPUT_DIR/run_summary.json" >> "$RUN_LOG"
}

fail() {
    ERROR="$1"
    echo "[-] $ERROR" >> "$RUN_LOG"
    write_summary
    exit 0
}

copy_tree_contents() {
    local source_dir="$1"
    local target_dir="$2"
    mkdir -p "$target_dir"
    (cd "$source_dir" && find . -mindepth 1 -maxdepth 1 -exec cp -R {} "$target_dir/" \;) \
        || fail "Failed to copy submission files."
}

prepare_submission() {
    local zip_count
    zip_count="$(find "$SUBMISSION_DIR" -maxdepth 1 -type f -name '*.zip' | wc -l | tr -d ' ')"
    if [ "$zip_count" -gt 1 ]; then
        fail "Submission contains multiple zip files."
    fi

    if [ "$zip_count" -eq 1 ]; then
        local zip_file
        zip_file="$(find "$SUBMISSION_DIR" -maxdepth 1 -type f -name '*.zip' | head -n 1)"
        unzip -q "$zip_file" -d "$WORK_DIR" || fail "Failed to unzip submission."
    else
        copy_tree_contents "$SUBMISSION_DIR" "$WORK_DIR"
    fi

    if [ ! -f "$WORK_DIR/code/main.sh" ]; then
        local nested_main
        nested_main="$(find "$WORK_DIR" -mindepth 3 -maxdepth 3 -path '*/code/main.sh' -type f | head -n 1)"
        if [ -n "$nested_main" ]; then
            local project_root
            project_root="$(cd "$(dirname "$nested_main")/.." && pwd)"
            local flattened
            flattened="$(mktemp -d "$OUTPUT_DIR/vm_flattened_XXXXXX")"
            copy_tree_contents "$project_root" "$flattened"
            rm -rf "$WORK_DIR"
            WORK_DIR="$flattened"
        fi
    fi

    if [ ! -f "$WORK_DIR/code/main.sh" ]; then
        fail "Submission must contain code/main.sh."
    fi
    chmod +x "$WORK_DIR/code/main.sh" || fail "Failed to chmod code/main.sh."
}

find_instances() {
    find "$INPUT_DIR" -type f -name '*.txt' | sort
}

run_one_instance() {
    local instance_file="$1"
    local instance_name
    local output_file
    instance_name="$(basename "$instance_file")"
    output_file="$OUTPUT_DIR/$instance_name.out"

    echo "[*] Running $instance_name" >> "$RUN_LOG"
    if command -v timeout >/dev/null 2>&1; then
        (
            cd "$WORK_DIR" || exit 126
            timeout -k 30s "${TIMEOUT_SECONDS}s" bash code/main.sh < "$instance_file"
        ) > "$output_file" 2>> "$RUN_LOG"
    else
        (
            cd "$WORK_DIR" || exit 126
            bash code/main.sh < "$instance_file"
        ) > "$output_file" 2>> "$RUN_LOG"
    fi

    local exit_code=$?
    if [ "$exit_code" -ne 0 ]; then
        if [ "$exit_code" -eq 124 ] || [ "$exit_code" -eq 137 ]; then
            fail "Submission exceeded the ${TIMEOUT_SECONDS}-second time limit on $instance_name. See run.log."
        fi
        fail "Submission execution failed on $instance_name with exit code $exit_code. See run.log."
    fi
    if [ ! -s "$output_file" ]; then
        fail "Submission produced an empty output for $instance_name."
    fi
    RESULT_FILES="${RESULT_FILES}${instance_name}.out "
}

echo "----------------------------------------------" >> "$RUN_LOG"
echo "VM Scheduling Ingestion started." >> "$RUN_LOG"
echo "----------------------------------------------" >> "$RUN_LOG"

prepare_submission

instance_count=0
while IFS= read -r instance_file; do
    instance_count=$((instance_count + 1))
    run_one_instance "$instance_file"
done < <(find_instances)

if [ "$instance_count" -eq 0 ]; then
    fail "No .txt input instances found."
fi

STATUS="success"
write_summary

echo "----------------------------------------------" >> "$RUN_LOG"
echo "VM Scheduling Ingestion finished." >> "$RUN_LOG"
echo "----------------------------------------------" >> "$RUN_LOG"
