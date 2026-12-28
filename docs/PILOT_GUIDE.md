# Running the pilot

About 20,000 short calls and 6-10 million tokens per model. Two routes; either one is enough.

## Route A: free GPU in Google Colab

1. Open [the notebook](https://colab.research.google.com/github/satkynovilgiz/beyond-confidence/blob/main/notebooks/run_pilot.ipynb).
2. Choose **Runtime > Change runtime type > T4 GPU > Save**.
3. Choose **Runtime > Run all** and allow Google Drive.

The notebook tests a model on fault-free tasks, runs a smoke test and prints an estimate for the full run. It stops there. The full experiment needs `--full`. Finished calls are saved to Drive. After a disconnect, choose **Run all** again.

On your own GPU machine:

```bash
pip install vllm -e .
python scripts/run_pilot.py --model qwen3-14b
```

## Route B: hosted model, no GPU

`configs/pilot_hosted_llama8b.yaml` uses Llama 3.1 8B through Vercel AI Gateway, listed at 0.22 USD per million tokens on 27 December 2026. That is about 1.30-2.20 USD, and the token limit caps it at about 5.50 USD. The free tier covers only some models and is rate limited, so credits may be needed.

In PowerShell, inside the project folder:

```powershell
pip install -e .
$env:AI_GATEWAY_API_KEY = Read-Host "Paste the key here"
recoverlab run --config configs/pilot_hosted_llama8b.yaml --out runs/smoke-llama --limit-tasks 3
recoverlab check runs/smoke-llama
```

If every check passes:

```powershell
recoverlab run --config configs/pilot_hosted_llama8b.yaml --out runs/pilot-llama3.1-8b
recoverlab check runs/pilot-llama3.1-8b
```

Keep the key out of files, commits and chats. If a run stops, repeat the command; finished calls are not paid for twice.

## After the run

Open `report.md`, then read 20 failed runs in `runs.jsonl` by hand and confirm that each was scored correctly. Do not tune prompts on these tasks and then report the same tasks as a test.

## Put the results in the paper

```bash
python paper/make_results.py runs/pilot-qwen3-4b
paper/build.sh
```

Check the generated section against `report.md` and write the interpretation yourself.

## Decide

Read `report.md` and apply the go or no-go rules in [PROTOCOL.md](PROTOCOL.md). Do not tune prompts on these tasks and then report the same tasks as a test.
