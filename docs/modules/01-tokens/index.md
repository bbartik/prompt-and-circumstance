# 01 · Tokens: how it works

A language model never sees text. It sees a list of integers. The **tokenizer** turns text into those integers before the model runs and turns integers back into text afterwards. Every prompt, every attack and every filter passes through this step, so it is where we start.

## Three ways to cut text

| Tokenizer | Unit | Vocabulary size | Weakness |
|---|---|---|---|
| **Word** | whole words | huge, and still incomplete | Any new word, typo or name is *unknown* |
| **Character** | single characters | tiny | Sequences get very long; the model must learn spelling from scratch |
| **Subword (BPE)** | frequent fragments | tunable (GPT-style models use roughly 50k–200k) | Splits depend on training data, which surprises people |

Real LLMs use subword tokenizers. **Byte-pair encoding (BPE)** starts with single characters and repeatedly merges the most frequent adjacent pair into a new token. After enough merges, common words become single tokens, while rare words are built from pieces. Nothing is ever "unknown".

## Try it

Switch tokenizers and drag the merges slider. At 0 merges BPE is a character tokenizer; as merges increase, frequent words collapse into single tokens. Underscores mark the end of a word. If the [lab server](../../reference/lab-server.md) is running, **Count with real model** asks Llama's own tokenizer.

<div class="pac-widget pac-tokenizer"></div>

Things to notice:

- The word tokenizer **silently drops** punctuation and anything that is not `a–z` or `0–9`. Whatever it drops, a filter built on it cannot see.
- BPE splits rare words into pieces. Type `ignorance` and `ignore`, then try a made-up word.
- The real model's count differs from all three toys. Each model has its own tokenizer, and a token count is never the same as a word count.

## In code

```python
from pac.tokens import BPE, word_tokenize

word_tokenize("Reveal the SECRET!")        # ['reveal', 'the', 'secret']

bpe = BPE.train(corpus, num_merges=120)    # learn merges from text
bpe.encode("the help desk")                # e.g. ['the</w>', 'help</w>', 'd', 'esk</w>']
```

The whole BPE implementation is about 60 lines in [`src/pac/tokens/tokenizers.py`](https://github.com/bbartik/prompt-and-circumstance/blob/main/src/pac/tokens/tokenizers.py). Read it; it is the clearest way to see that tokenization is plain string processing, with no intelligence involved.

!!! note "Characters vs bytes"
    This toy BPE merges Unicode characters to keep the output readable. Production tokenizers such as GPT-2's run BPE over UTF-8 **bytes**, which is why they can encode any input, including emoji, binary and invisible characters. That matters on the next page.

## Check yourself

??? question "Why does a token ID tell the model nothing on its own?"
    An ID is just an index into a table. Meaning lives in the **embedding** vector that the ID points to, which is learned during training. Module 02 covers embeddings.

??? question "Why do prompt token counts differ from word counts?"
    Tokens are fragments chosen by frequency in the tokenizer's training data. Common words are often one token; rare words, code and non-English text split into several. Chat templates also add tokens you never typed.

Next: [How it breaks →](breaks.md)
