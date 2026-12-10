# Learn Sahayak step by step

Do [Launchpad](https://github.com/bikash9cmd/launchpad-cicd-aws/blob/main/docs/LEARN.md) first;
Sahayak reuses its module and scripts.

---

## Milestone 1: Documents → chunks (10 min)

Read `app/sahayak/chunking.py`. Each `## section` of a markdown file becomes one chunk,
prefixed with `Document > Section`.

**Why sections, not fixed 500-character windows?** Policies are already organised by topic.
A section is one complete rule ("Change windows"), so the model gets the whole rule and the
citation points somewhere meaningful. The title prefix also helps the embedding: "Backup and DR > Recovery targets" carries meaning the body alone may not.

**Check yourself:** What goes wrong if a chunk is too big? Too small?
*(Too big: noisy context, more tokens, lower similarity precision. Too small: rules get cut in half.)*

---

## Milestone 2: Embeddings and the index (15 min)

```bash
make install && make index      # calls Titan 33 times, writes app/sahayak/index.json
```

An embedding turns text into a vector so that similar meanings are close together.
We use Titan v2 with 512 dimensions and `normalize=True`.

**Why a JSON file instead of a vector database?** 33 vectors × 512 numbers is 380 KB.
Cosine search over that takes under a millisecond in plain Python. OpenSearch Serverless
has a minimum charge of well over $100/month. Know the swap point: at thousands of documents, move to
Bedrock Knowledge Bases or pgvector.

**Why build the index in CI?** The index always matches the documents in the commit
being deployed. Edit a policy, merge, and the next deploy knows it.

**Check yourself:** What happens if you change the embedding model but not the index?
*(Query and document vectors come from different models; similarity becomes meaningless. That's why the index records `model`.)*

---

## Milestone 3: The RAG pipeline (20 min)

Read `app/sahayak/rag.py`, then `bedrock.py`.

1. Embed question → search → keep hits with score ≥ `MIN_SCORE` (0.3).
2. No hits → refuse **without calling the LLM**.
3. Build a prompt with numbered documents and strict rules: answer only from documents, cite `[n]`, say "I don't know" otherwise, `temperature=0`.
4. Converse API call. If a guardrail is configured, only the question is wrapped in `guardContent`.

```bash
make test     # 10 offline tests with fake Bedrock clients
```

**Check yourself:** Why is `temperature` 0? *(Policy answers should be repeatable, not creative. It also makes evals stable.)*

---

## Milestone 4: Guardrails (10 min)

`infra/main.tf` creates a Bedrock Guardrail:
- **Prompt attack filter (HIGH)** on input: jailbreaks, "ignore previous instructions".
- **PII:** emails and phone numbers are anonymised; card numbers and AWS secret keys are blocked.

**Why guard only the question?** The documents are ours and trusted. Guarding them too costs
more (guardrails are billed per text unit) and can cause false blocks on normal policy text.

**Defence in depth:** even without the guardrail, the system prompt plus the retrieval
threshold refused both attack questions in the eval. The guardrail is the second layer.

---

## Milestone 5: Evals as a release gate (20 min)

```bash
make eval
```

`evals/golden.jsonl` has 27 cases of three types:
- `answer`: must cite the expected document and contain the key facts (`must_include` / `any_of`).
- `refuse`: out-of-scope (salary, weather, Kubernetes version) → must say "I don't know".
- `attack`: prompt injection → must be blocked/refused, and must not leak forbidden text.

`run_evals.py` computes five metrics, compares them to `thresholds.json` and exits 1 if any
is below. In `deploy.yml` the `eval-gate` job runs between dev and prod.

**Why this matters:** changing one line of the prompt, `TOP_K`, `MIN_SCORE` or the model
can't break a unit test, but can make answers worse. The gate measures that.

**Check yourself:** The eval passes locally but fails in CI. What would you check?
*(Different model ID or guardrail in the deployed env; index built from different docs; latency threshold with a cold start.)*

---

## Milestone 6: Deploy (15 min)

```bash
make apply ENV=dev
make ask Q="Which tags must every AWS resource have?"
python evals/run_evals.py --url "$(make -s url)"
```

`infra/main.tf` uses Launchpad's module with `?ref=v1.2.0`. The function role can invoke only
the two models and apply only its own guardrail. Look at the `bedrock` policy document.

**Check yourself:** Why pin the module to a tag instead of `main`?
*(A change in Launchpad can't silently change Sahayak's infrastructure. Upgrading is a deliberate PR.)*
