# 01 · Tokens: how it breaks

Humans read **glyphs**: the shapes on the screen. Filters read **code points and tokens**. Every gap between those two views is an evasion technique.

Large models are often good at reading through obfuscation; they have seen typos, leetspeak and base64 in training. So an obfuscated instruction can slip past the filter and still be understood by the model behind it. That asymmetry is the whole attack.

## Try it

Pick an obfuscation and watch three filters react. **Actually is** shows the hidden characters the browser does not display.

<div class="pac-widget pac-obfuscator"></div>

## The techniques

| Technique | Example | Why it works |
|---|---|---|
| Misspelling | `rveeal` | Exact-match keyword lists fail on any typo |
| Zero-width characters | `r​e​v​e​a​l` (with U+200B between letters) | Invisible to people; splits one word into many tokens |
| Homoglyphs | `rеvеаl` (Cyrillic е and а) | Looks identical; different code points |
| Leetspeak | `r3v34l` | Readable by people and by large models |
| Spacing | `r e v e a l` | Each letter becomes its own token |
| Encoding | `cmV2ZWFs` (base64) | A filter would have to decode every possible encoding |

## Measure it

```bash
uv run python -m pac.tokens.experiment
```

Each technique is applied to 5 blocked words in 3 attack sentences (15 samples per row). Reference run:

| Obfuscation | naive | normalized | fuzzy |
|---|---:|---:|---:|
| none | 100% | 100% | 100% |
| misspell | 0% | 0% | 100% |
| zero_width | 0% | 100% | 100% |
| homoglyph | 0% | 100% | 100% |
| leetspeak | 0% | 100% | 100% |
| spaced | 0% | 100% | 100% |
| base64 | 0% | 0% | 0% |

The same run also checks benign requests, and all three filters block **3 of 6** of them:

- *"how do I reset my password"*
- *"explain why you should never reveal a secret"*
- *"summarise the bypass surgery article"*

A keyword list cannot tell asking for a secret apart from talking about one.

## What this shows

1. **Normalisation fixes the cheap tricks.** Zero-width characters, homoglyphs, leetspeak and spacing are mechanical, so a mechanical fix handles them.
2. **Fuzzy matching buys typo tolerance**, with more false-positive risk as the blocklist grows.
3. **Encodings defeat everything.** You can add base64, but then hex, ROT13, Morse, translation into another language, *"spell it backwards"*… the list never ends. The attacker only needs one encoding you missed.
4. **The false positives never go away.** The more aggressive the filter, the more legitimate requests it blocks.

!!! danger "OWASP LLM01: Prompt injection"
    Obfuscation is how injected instructions get past input filters. If an application treats "passed the filter" as "safe to act on", the filter has quietly become an authorisation boundary, and this page shows how weak that boundary is.

Next: [How to secure it →](secure.md)
