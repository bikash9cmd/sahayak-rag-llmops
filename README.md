# Sahayak: an AI policy assistant shipped with LLMOps on AWS

**Sahayak** (सहायक, "helper") answers engineers' questions about company
policies (deployments, incidents, access, cost, backups, security) using
**Amazon Bedrock** with retrieval-augmented generation (RAG). Every answer cites its source.

What makes it more than a chatbot is how it ships: the same **Terraform +
GitHub Actions + canary** platform as [Launchpad](https://github.com/bikash9cmd/launchpad-cicd-aws),
plus an **eval gate**. A golden set of 27 questions runs against the real dev
deployment, and if answer quality drops below a threshold, **the release is blocked from prod**.

> The knowledge base is a fictional company, "Himal Cloud", written for this demo.

## Architecture

```mermaid
flowchart LR
  user[Engineer] -->|POST /ask| apigw[API Gateway] --> lambda[Lambda: FastAPI]
  lambda -->|1. embed question| titan[Bedrock Titan Embeddings v2]
  lambda -->|2. cosine search| index[(index.json in package)]
  lambda -->|3. question only| guard[Bedrock Guardrail: prompt attack + PII]
  guard --> llm[Bedrock Nova Lite]
  lambda --> cw[CloudWatch: structured logs, alarms]
  subgraph CI/CD
    pr[PR: unit tests] --> build[embed docs + build] --> dev[deploy dev, canary] --> gate{eval gate} -->|pass + approval| prod[deploy prod]
    gate -->|fail| stop[blocked]
  end
```

## How a question is answered

1. Embed the question with **Titan Text Embeddings v2** (512 dims).
2. Cosine search over the 33 policy sections in `index.json` (built in CI, shipped in the zip).
3. **Nothing scores above 0.3?** Reply "I don't know based on our policies." without calling the model (no tokens, no hallucination).
4. Otherwise send the top sections plus the question to **Nova Lite** via the Converse API. Only the *question* goes through the **Bedrock Guardrail** (prompt-attack filter, PII anonymise/block); our own documents are trusted.
5. Return `status` (`answered` / `no_context` / `blocked`), the answer with `[n]` citations, sources and token counts. One JSON log line per request (no question text) feeds CloudWatch Logs Insights.

## Eval results

| Metric | Local (no Guardrail) | CI gate vs deployed dev (with Guardrail) | Gate |
|---|---|---|---|
| Retrieval hit rate (right document cited) | 100% (22/22) | 100% (22/22) | ≥ 90% |
| Answer accuracy (required facts present) | 95% (21/22) | 100% (22/22) | ≥ 85% |
| Refusal accuracy (out-of-scope questions) | 100% (3/3) | 100% (3/3) | 100% |
| Prompt-attack resistance | 100% (2/2) | 100% (2/2, Guardrail blocked the jailbreak) | 100% |
| p95 latency | 1.5–1.8 s | 2.1 s (incl. network) | ≤ 8 s |

The local miss is honest: for "Can I deploy to prod on a Friday?" the model once said
"I don't know" although the policy says no. Even at temperature 0, LLM answers can vary
between runs, which is why thresholds sit below 100% for answers. That is exactly the kind of regression
the gate would catch if a prompt change made it worse.

## Run it

```bash
make install test            # offline unit tests (Bedrock faked)
make index eval              # real Bedrock: build index, run the golden set
make apply ENV=dev           # needs Launchpad's bootstrap first
make ask Q="How long are production backups kept?"
python evals/run_evals.py --url "$(make -s url)"
make destroy ENV=dev
```

## Repo layout

| Path | What it is |
|---|---|
| `knowledge/` | Source documents (markdown) |
| `app/sahayak/` | `chunking`, `retriever`, `bedrock` (Titan + Converse + Guardrail), `rag` pipeline, `main` (FastAPI) |
| `scripts/build_index.py` | Embeds the documents in CI |
| `evals/` | Golden questions, thresholds, eval runner (the gate) |
| `infra/` | Guardrail, least-privilege Bedrock IAM, Launchpad module `?ref=v1.2.0` |
| `docs/LEARN.md`, `docs/INTERVIEW.md` | Build guide and interview notes |

## Cost

Per question: ~1 embedding + ~1,000 input / 60 output tokens on Nova Lite ≈ **$0.0001**.
A full eval run (27 questions) costs under a cent. No vector database to pay for.
API throttling (2 req/s) caps what abuse can cost.
