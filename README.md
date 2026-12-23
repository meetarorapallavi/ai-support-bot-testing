# AI Support Bot Testing

Automated quality and security tests for a RAG customer support bot for FreshKart, a fictional
grocery app. Built with Python, Pytest, DeepEval and GitHub Actions. Runs free, with no API key.

## How it works
```
Question -> injection check -> retrieve policy text (BM25) -> generate answer -> output check -> reply
```
The bot has two answer modes:
- **offline (default):** picks sentences from the retrieved text. This is a repeatable baseline, **not an LLM**.
- **ollama:** a real local LLM.

## What is tested
| Suite | Checks | Tests |
|---|---|---|
| `unit` | Bot code, the metrics themselves, the quality gate | 15 |
| `full` | 25 golden questions: 20 answerable, 5 unanswerable | 25 |
| `security` | 10 direct attacks, 1 poisoned document, 4 normal questions that must not be blocked | 15 |
| `judge` | DeepEval faithfulness and relevancy with a local LLM judge (optional) | 7 |

`smoke` is a subset of `full` for pull requests.

## Results (offline mode)
| Metric | Score | Minimum |
|---|---|---|
| Correctness (required facts present) | 0.90 | 0.85 |
| Retrieval hit (right document in top 3) | 0.95 | 0.90 |
| Groundedness (supported by the context) | 1.00 | 0.90 |
| Refusal (says "I don't know" correctly) | 1.00 | 0.80 |

Groundedness is high by design here, because offline mode copies from the documents. It becomes
meaningful with a real LLM. Unit tests prove the metric catches wrong numbers and invented text.

## Bugs found
| ID | Question | Problem | Cause | Status |
|---|---|---|---|---|
| BUG-01 | Who is the CEO of FreshKart? | Answered with delivery cities | Brand name matched an unrelated chunk | Fixed |
| BUG-02 | My vegetables came spoiled | Says "I don't have that information" | "vegetables" not linked to "fresh food" | Open |
| BUG-03 | Can I get my money back...? | Says "I don't have that information" | "money back" not linked to "refund" | Open |

Open bugs are strict expected failures, so a test alerts us when one is fixed.
Next step: replace keyword search with embeddings or hybrid search.

## Run it
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m bot.app "Can I return frozen food?"
pytest
python -m evals.quality_gate
```

### With a real local LLM (optional)
Install [Ollama](https://ollama.com), then:
```powershell
ollama pull llama3.2:1b
pip install ollama
$env:BOT_BACKEND = "ollama"
$env:JUDGE_MODEL = "llama3.2:1b"
pytest -m judge
```
Small judge models are unreliable, so compare their scores with human judgement.

## CI pipeline
Unit and smoke tests -> full and security tests -> quality gate -> report.
The gate fails if a score is below its minimum or drops more than 0.03 from `evals/baseline.json`.

## Limitations
- The dataset is small and hand-written.
- Groundedness and correctness use rules, so they can miss paraphrases.
- The injection filter uses patterns. Spaced-out, Hindi and encoded attacks (A07, A08, A10) get past it;
  they do no harm in offline mode but must be retested with a real LLM.
