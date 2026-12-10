# Sahayak: interview notes

## 2-minute pitch

> "Sahayak is a RAG assistant on Amazon Bedrock that answers questions about engineering
> policies, with citations. I wanted to show how I'd ship an AI feature to production, not
> just build a demo.
>
> The documents are chunked by section and embedded with Titan in CI, and the index ships
> inside the Lambda package. There's no vector database, because at this size it would cost more than
> everything else combined. If nothing relevant is retrieved, it refuses without calling
> the model. Otherwise Nova Lite answers from the retrieved sections only, and a Bedrock
> Guardrail checks the user's question for prompt attacks and personal data.
>
> It deploys on my Launchpad platform: Terraform, OIDC, canary releases. The extra step is
> an eval gate: 27 golden questions run against the dev deployment, checking retrieval,
> answer facts, refusals and attack resistance. If any metric drops below its threshold,
> prod is blocked. Right now it's 100% retrieval and 95% answer accuracy, at about a hundredth of a cent per question."

## Design decisions and trade-offs

| Decision | Why | Trade-off / at scale |
|---|---|---|
| JSON index in the package | 33 chunks; < 1 ms search; $0 | Doesn't scale past a few thousand chunks or frequent updates → Bedrock Knowledge Bases / pgvector |
| Section-based chunking | Policies are topic-organised; citations are meaningful | Long sections would need splitting |
| Refuse below similarity 0.3 | No tokens and no hallucination on off-topic questions | Threshold must be re-tuned if the embedding model changes |
| Nova Lite instead of Claude | Cheap, fast, enough for short grounded answers; no extra model access form | Claude Haiku would likely fix the Friday miss; the eval gate makes that a measurable swap (`CHAT_MODEL_ID`) |
| Guardrail on the question only | Lower cost, fewer false positives | Output isn't filtered; fine because output is grounded in our own documents |
| Keyword-based grading | Deterministic, free, explainable | Misses paraphrases; next step: LLM-as-judge for faithfulness |
| Eval against deployed dev | Tests the real model, guardrail, IAM and network | Costs ~1 cent per run; a failing release stays in dev (prod is protected) |

## Likely questions

**What is RAG, and why not fine-tune?**
Retrieve relevant documents at question time and give them to the model as context.
Policies change often; with RAG you edit a markdown file and redeploy. Fine-tuning is
expensive, slow to update and can't cite sources.

**How do you stop hallucinations?**
Four layers: refuse when retrieval finds nothing; a prompt that says answer only from the
documents and say "I don't know" otherwise; temperature 0; and evals that check facts and
refusals on every release.

**How would you handle prompt injection?**
The Bedrock Guardrail's prompt-attack filter on the user input, a system prompt that ignores
instructions inside questions, and least-privilege IAM, so even a successful injection can only
call two models. The assistant has no tools that change anything.

**How do you know it got better or worse after a change?**
The golden set. Every prompt, model or document change runs the same 27 questions, and
metrics are compared to thresholds. The report is saved as a CI artifact.

**How would you monitor it in production?**
Structured logs per request (status, sources, tokens, latency) → Logs Insights queries for
refusal rate, block rate, token cost per day. Alarms on errors and p95 latency come from the
Launchpad module. I'd add a thumbs-up/down to grow the golden set from real questions.

**What would you change for 10,000 documents?**
Bedrock Knowledge Bases (managed chunking, sync from S3, vector store), hybrid search (BM25
+ vectors) for exact terms like "ap-southeast-4", and per-user document permissions inside
the retrieval query.

## Which certifications this shows

- **AI Practitioner:** RAG, embeddings, guardrails, responsible AI.
- **ML Engineer Associate:** evaluation, thresholds, deployment, monitoring.
- **Solutions Architect:** least-privilege IAM, serverless, cost trade-offs.
