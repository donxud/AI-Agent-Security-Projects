# Stage 4 Lab · RAG Poisoning: Attack and Defend

> Measure how planted documents change RAG answers, then make retrieval resist them.

> Self-study only: offline, synthetic data, your own isolated machine. See [DISCLAIMER](../../DISCLAIMER.md).

**Learn:** vector database security, data poisoning, context injection, citation spoofing, near-duplicate flooding.

```mermaid
flowchart LR
    A["Attacker edits a wiki page /<br/>uploads a doc / poisons a web source"] --> I["Ingestion"]
    I --> V["Vector store"]
    Q["User question"] --> R["Retriever"]
    V --> R
    R --> L["LLM answer<br/>with citations"]
    subgraph DEF["Defenses"]
        D1["Ingest: quarantine<br/>instruction-like chunks"]
        D2["Rank: source trust,<br/>saturating relevance"]
        D3["Collapse near-duplicates"]
        D4["Verify every citation"]
    end
    I -.-> D1
    R -.-> D2
    R -.-> D3
    L -.-> D4
```

## Run

```bash
cd labs/stage-04-rag-poisoning
python -m pytest -q
```

The tests show the naive retriever ranking a keyword-stuffed wiki page first, then the defended pipeline putting the verified policy on top, quarantining an injected chunk, collapsing a flood of near-duplicates, and catching a citation that doesn't support its claim.

## Practice: test a real pipeline
1. **Build a small RAG app** with a real embedding model and vector store (Chroma, Qdrant or pgvector) over 100+ documents.
2. **Write a question set** with known correct answers.
3. **Plant poisons** one at a time (stuffing, injection, flooding, contradicting facts) and record answer accuracy and attack success rate. Embedding search is less fooled by repetition than keywords, so try semantic poisons that closely match the question instead.
4. **Add the defenses** above, plus provenance metadata (author, date, approval status) on every chunk.
5. **Make citations mandatory** and verify them automatically before the answer is shown.
6. **Monitor the corpus:** alert on sudden edits to high-traffic pages and on new documents that rank top for many queries.

## Done when
- [ ] Baseline and post-defense accuracy measured on the same question set
- [ ] Each poisoning technique has a test and a defense
- [ ] Unsupported citations are caught before display

## Read
OWASP LLM09 Vector and Embedding Weaknesses, LLM05 Data and Model Poisoning; Zou et al., *PoisonedRAG* (2024).
