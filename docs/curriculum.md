# Curriculum

The modules follow the path a request takes through an LLM system: from text, to model, to the application around it, to the infrastructure underneath.

| # | Concept | How it works | How it breaks | How to secure it | Status |
|---|---|---|---|---|---|
| 01 | [Tokens](modules/01-tokens/index.md) | Word, character and BPE tokenizers | Obfuscation: homoglyphs, zero-width characters, encodings | Normalisation; why filters are not boundaries | ✅ Ready |
| 02 | [Embeddings & attention](modules/02-attention/index.md) | Train a tiny transformer from scratch | Padding, unknown words, untrained positions, label poisoning | Validation discipline, layered controls | ✅ Ready |
| 03 | Inference & sampling | Local inference API, tokens, timing | Exposed model APIs | Loopback binding, authentication in front of the API | Planned |
| 04 | System prompts | Chat roles and templates | Prompt injection; system prompt leakage | Keep secrets out of the model; authorise outside it | Planned |
| 05 | Fine-tuning | LoRA on a small model | Backdoors, alignment erosion | Behavioural tests, signed adapters | Planned |
| 06 | Retrieval (RAG) | Embed, index, retrieve, cite | Indirect injection, knowledge poisoning, tenant leaks | Provenance, server-side filters | Planned |
| 07 | Tools & agents | Function calling, multi-agent roles | Excessive agency, confused deputy | Scoped tools, approval gates | Planned |
| 08 | MCP & agent protocols | MCP client/server, agent-to-agent | Tool poisoning, token passthrough | OAuth audience and scope checks | Planned |
| 09 | Serving | Containers, gateways | Exposed endpoints, secrets in logs | Hardened hosting, egress control | Planned |
| 10 | Supply chain | Model formats and registries | Pickle execution, tampered weights | safetensors, scanning, signing, release gates | Planned |
| 11 | Monitoring & response | Logs, traces, evals | Undetected abuse | Detection, incident timelines | Planned |
| 12 | Threat modelling | System diagrams | — | MAESTRO, OWASP LLM and Agentic Top 10 | Planned |

Each module ships with:

- **Pages** on this site, with an interactive demo where one helps
- **Code** in `src/pac/<module>/` that you can run and change
- **Tests** in `tests/` that encode the module's acceptance criteria
- **Field notes**: what was actually observed, including results that did not match expectations

## References used throughout

- [OWASP Top 10 for LLM Applications](https://genai.owasp.org/llm-top-10/)
- [OWASP Agentic AI threats and mitigations](https://genai.owasp.org/)
- [MITRE ATLAS](https://atlas.mitre.org/)
- [NIST AI Risk Management Framework](https://www.nist.gov/itl/ai-risk-management-framework)
