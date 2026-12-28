# Running the pilot

## What you need

Choose one:

| | GPU (recommended) | Hosted model |
| --- | --- | --- |
| Hardware | One NVIDIA GPU, about 12 GB of memory or more; a 16 GB T4 should fit | None |
| Disk | About 20 GB, including roughly 8 GB for the model | Under 1 GB |
| Model | Qwen/Qwen3-4B | Qwen3-4B or a similar model behind an OpenAI-compatible address |
| Key | None | An API key, kept in an environment variable |
| Internet | Hugging Face and PyPI | The provider |
| Use | About 12,000 short calls | 5-6 million tokens, hard stop at 12 million |
| Cost | Free on a free notebook, if one is available | About 1.00-1.30 USD at 0.20 USD per million tokens |

The simplest route is `notebooks/run_pilot.ipynb` in a GPU notebook such as Google Colab.

## 1. Start a model

**GPU machine or notebook (recommended, about 12 GB of GPU memory or more)**

```bash
pip install vllm
./scripts/serve_vllm.sh          # leave this running
```

**Your own computer**

```bash
ollama pull qwen3:4b
```

Use `configs/pilot_ollama.yaml` in the commands below. Without a GPU the full pilot may take one to two days. A Cohere trial key (1,000 calls a month) is not enough for the full pilot.

## 2. Smoke test

```bash
recoverlab run --config configs/pilot_vllm.yaml --out runs/smoke --limit-tasks 2
recoverlab analyze runs/smoke
```

Open `runs/smoke/calls.jsonl` and `runs.jsonl` and check:

- replies are single JSON actions without a long "thinking" part
- most clean runs reach an answer
- `finish_reason` is mostly `stop`

Multiply the average `latency_s` by 12,000 and divide by `workers` for a rough total time.

## 3. Full pilot

```bash
recoverlab run --config configs/pilot_vllm.yaml --out runs/pilot-qwen3-4b
recoverlab analyze runs/pilot-qwen3-4b
```

If it stops, repeat the command. Keep the whole run folder.

## 4. Put the results in the paper

```bash
python paper/make_results.py runs/pilot-qwen3-4b
paper/build.sh
```

Check the generated section against `report.md` and write the interpretation yourself.

## 5. Decide

Read `report.md` and apply the go or no-go rules in [PROTOCOL.md](PROTOCOL.md). Do not tune prompts on these tasks and then report the same tasks as a test.

## Cost estimate

About 12,000 calls. The mock run averaged 337 prompt tokens a call by a rough count of characters.

| | Estimate | Based on |
| --- | --- | --- |
| Tokens | 5-6 million, hard stop at 12 million | 400 prompt and 40-120 output tokens a call (assumed) |
| Hosted Qwen3-4B | 1.00-1.30 USD, 2.40 at the hard stop | 0.20 USD per million, third-party price list |
| Small GPU, one call at a time | 3-10 hours | 40 output tokens a second (assumed) |
| Laptop CPU | 17-50 hours | 8 output tokens a second (assumed) |

vLLM with 16 parallel calls should be several times faster than one at a time. Prompt reading time is not included. The smoke test replaces these assumptions.
