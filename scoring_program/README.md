# Scoring Program

The scoring program validates and scores VM scheduling outputs.

It reads:

```text
reference_data/*.txt
prediction_result/<instance-name>.out
```

For local bundle testing, these directories are:

```text
output/
sample_result_submission/
scoring_output/
```

The scorer replays each instance day by day, validates purchase, migration, deployment, deletion, resource, and migration-count constraints, then computes:

```text
total_cost = hardware_cost + energy_cost
```

Lower `total_cost` is better. Invalid submissions receive `total_cost = 1e18`, `valid = 0`, and a structured reason in `scoring_debug.json`.

Run locally from the bundle root:

```bash
python3 scoring_program/run_scoring.py
```
