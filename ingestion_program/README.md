# Ingestion Program

The ingestion program runs a VM scheduling source-code submission.

It expects either:

- one zip file in `sample_code_submission/`, or
- an already-unpacked project in `sample_code_submission/`.

The submission must contain:

```text
code/main.sh
```

For each `.txt` instance in `input_data/`, ingestion runs:

```bash
bash code/main.sh < instance.txt > <instance-name>.out
```

The generated `.out` files, `run.log`, and `run_summary.json` are written to `sample_result_submission/` locally or `/app/output` on Codabench.

Run locally from the bundle root:

```bash
bash ingestion_program/run_ingestion.sh
```
