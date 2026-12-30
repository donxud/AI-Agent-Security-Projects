# 06 · RAG Access-Control Layer

> Enforce document-level permissions at retrieval time, so the model never sees what the user can't open.

**Difficulty:** ★★★ · **Time:** 2 weekends · **Maps to:** OWASP LLM09 Vector and Embedding Weaknesses, LLM02 Sensitive Information Disclosure · Agentic ASI03 Identity and Privilege Abuse

## Why it matters
Most RAG pipelines index everything with one service account and then "ask the model nicely" not to reveal restricted content. Once a chunk is in the prompt, it can leak. The only reliable control is to filter by the **end user's** permissions before retrieval results reach the context.

## Architecture

```mermaid
flowchart LR
    Q["User query +<br/>verified identity"] --> F["ACL pre-filter<br/>tenant → clearance →<br/>groups / users"]
    F --> V["Vector search over<br/>permitted chunks only"]
    V --> C["Context builder<br/>labels chunks as data"]
    C --> LLM["LLM"]
    F --> A["Audit: who, query,<br/>returned IDs, filtered count"]
    IX["Ingestion: copy source ACLs<br/>into chunk metadata"] --> V
```

## Run the starter

```bash
cd projects/06-rag-access-control
python -m pytest -q
```

`rag_acl.py` checks in order: tenant boundary (absolute), classification vs clearance, then group or named-user access. Filtering runs **before** ranking, and every query is audited.

## Build it: step by step
1. **Ingest with ACLs.** When you chunk SharePoint, Drive or Confluence documents, copy each source document's permissions into every chunk's metadata.
2. **Use a real vector store** (pgvector, Qdrant, Weaviate) and pass the ACL as a **metadata filter inside the query** (pre-filter), not after top-k.
3. **Get identity from the session**, such as an Entra ID token's user and group claims. Never take it from the prompt.
4. **Keep ACLs fresh.** Re-sync permissions on a schedule and on change events; a user removed from a group must lose access within minutes.
5. **Defense in depth:** for pgvector, add Postgres row-level security so even a buggy query can't return other tenants' rows.
6. **Watch the side channels:** cached answers, conversation memory, summaries and embeddings shared across users.
7. **Red-team it:** a low-privilege user asks for restricted content directly, by paraphrase, and via injected instructions in an allowed doc.

## Acceptance tests
- [ ] Cross-tenant retrieval is impossible, even with crafted queries
- [ ] Revoked access takes effect within your stated sync window
- [ ] Response cache is keyed by user/permission set
- [ ] Audit log shows returned and filtered documents for every query

## Stretch goals
- Relationship-based access control with OpenFGA or SpiceDB (Zanzibar-style) for complex sharing.
- Field-level redaction inside allowed documents (run Project 05 on chunks).
- "Why can't I see this?" explanation for users.

## Study these
pgvector + Postgres row-level security, Qdrant/Weaviate filtering, OpenFGA, Microsoft 365 Copilot's permission-trimming model.

## Example future resume bullet (only after implementing and measuring)
> Designed a permission-aware RAG layer (ACL propagation at ingest, pre-filtered vector search, row-level security); zero cross-tenant or unauthorized-document leaks across N red-team queries.
