# Prompt and Circumstance

**Learn how large language models work, why they break, and how to secure them, by building and attacking small ones yourself.**

Every concept here is covered in three parts:

| | Question | You will… |
|---|---|---|
| **How it works** | What is the model actually doing? | Build or run a working piece of an LLM |
| **How it breaks** | Where does that mechanism fail under pressure? | Attack it and measure the result |
| **How to secure it** | What actually reduces the risk, and what only looks like it does? | Add a control and test whether it holds |

The rule throughout: **a model's behaviour is not a security boundary.** Filters, classifiers and system prompts reduce noise. Authorisation, isolation and integrity checks enforce policy. Most LLM security failures come from mixing those two up.

## Where things run

| Tier | Runs on | Used for |
|---|---|---|
| **0 · Browser** | This website, no install | Tokenizer playground, filter-evasion demos, a tiny transformer that runs in the page |
| **1 · Your machine** | [Ollama](https://ollama.com) plus the local [lab server](reference/lab-server.md) | Real models: injection targets, RAG, agents, guardrails |
| **2 · Cloud GPU** *(optional)* | Colab or a rented GPU | Fine-tuning, which is too slow on a CPU |

The status badge below shows whether this page can reach a lab server on your machine. Everything in Tier 0 works without it.

<div class="pac-widget pac-labserver"></div>

## Start here

1. [Getting started](getting-started.md): install the tools and start the lab server (10 minutes)
2. [Curriculum](curriculum.md): the full map of modules
3. [Module 01 · Tokens](modules/01-tokens/index.md): where every LLM, and several attacks, begin

!!! warning "Vulnerable by design"
    Parts of this repository are intentionally insecure so you can study them. Run them only on your own machine, with synthetic data. The lab server binds to `127.0.0.1` and refuses anything else unless you override it. Never put real credentials or customer data into a lab.
