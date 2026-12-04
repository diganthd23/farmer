# Matching Engine Evaluation (Simulated Data)

> **Note:** All evaluation metrics below are computed on **simulated test scenarios** (`backend/scripts/eval_matching.py`), not live field hiring outcomes.

## Method
- Evaluated hand-labelled Sullia/Dakshina Kannada scenarios covering:
  1. **Paddy Transplanting (2 workers):** Checks skill filtering, distance decay (Sullia vs. Bellare), and experience weighting.
  2. **Tractor Ploughing (`worker_brings` + `LMV-TRACTOR`):** Verifies that drivers who can operate but do *not* own a tractor are excluded by the hard ownership rule while licensed owners rank top-1.

## Run Command
```bash
cd backend
python scripts/eval_matching.py
```

## Metrics Measured
- **Precision@k:** Fraction of top-k returned candidates matching hand-labelled expected workers.
- **Simulated Fill Rate:** Ratio of matched eligible headcount to `workers_needed`.
- **Execution Latency:** Wall-clock matching time in milliseconds.
