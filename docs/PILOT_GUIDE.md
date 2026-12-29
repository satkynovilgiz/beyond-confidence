# Running the experiment

The reported run made 36,799 short calls and used 34 million tokens. To check the published numbers without running a model, use `python scripts/reproduce.py`.

## Route A: free GPU on Kaggle (used for the paper)

1. On Kaggle, create a notebook and import [`notebooks/beyond_confidence_kaggle.ipynb`](../notebooks/beyond_confidence_kaggle.ipynb).
2. In the settings, choose **GPU T4 x2** and turn **Internet** on.
3. Choose **Save Version > Save & Run All (Commit) > Save**. It runs in the background, so the computer can be closed.
4. When it ends, download the results from the **Output** tab.

The notebook practises on fault-free tasks and runs a smoke test. It continues to the full study only if every check passes. `notebooks/run_pilot.ipynb` does the same checks on Google Colab, but a free Colab session can end before a full study does.

On your own GPU machine:

```bash
pip install vllm -e .
python scripts/run_pilot.py --model qwen3-14b --full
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

## Decide

Read `report.md` and apply the go or no-go rules in [PROTOCOL.md](PROTOCOL.md). Do not tune prompts on these tasks and then report the same tasks as a test.
