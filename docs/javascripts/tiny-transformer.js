/*
 * Forward pass of the tiny transformer classifier, in plain JavaScript.
 * Mirrors torch.nn.TransformerEncoderLayer (post-norm, ReLU, no dropout)
 * so the browser gives the same answers as the Python model.
 */
(function (root) {
  "use strict";
  const PAD = 0, UNK = 1;

  const tokenize = (text) => text.toLowerCase().match(/[a-z0-9]+/g) || [];

  // y = x W^T + b for a single vector x
  function linear(x, W, b) {
    return W.map((row, i) => row.reduce((s, w, j) => s + w * x[j], b[i]));
  }

  function layerNorm(x, g, b, eps = 1e-5) {
    const mean = x.reduce((s, v) => s + v, 0) / x.length;
    const v = x.reduce((s, xi) => s + (xi - mean) ** 2, 0) / x.length;
    const inv = 1 / Math.sqrt(v + eps);
    return x.map((xi, i) => (xi - mean) * inv * g[i] + b[i]);
  }

  function softmax(xs) {
    const m = Math.max(...xs);
    const e = xs.map((x) => (x === -Infinity ? 0 : Math.exp(x - m)));
    const s = e.reduce((a, b) => a + b, 0);
    return e.map((x) => x / s);
  }

  function encode(model, text) {
    const tokens = tokenize(text);
    const maxLen = model.meta.max_len;
    let ids = tokens.map((t) => (t in model.vocab ? model.vocab[t] : UNK)).slice(0, maxLen);
    if (!ids.length) ids = [UNK];
    return { tokens: tokens.slice(0, maxLen), ids };
  }

  /** Returns {tokens, ids, p, attention[head][query][key]}. Padding is omitted. */
  function run(model, text) {
    const { tokens, ids } = encode(model, text);
    const d = model.meta.d_model, H = model.meta.nhead, hd = d / H;
    const L = ids.length; // unpadded; equivalent to PyTorch with a key padding mask

    const x = ids.map((id, i) => model.embedding[id].map((v, k) => v + model.position[i][k]));
    const qkv = x.map((xi) => linear(xi, model.in_proj_weight, model.in_proj_bias));
    const q = qkv.map((r) => r.slice(0, d));
    const k = qkv.map((r) => r.slice(d, 2 * d));
    const v = qkv.map((r) => r.slice(2 * d));

    const attention = [];
    const heads = x.map(() => new Array(d).fill(0));
    for (let h = 0; h < H; h++) {
      const lo = h * hd, hi = lo + hd;
      const A = q.map((qi) =>
        softmax(k.map((kj) => {
          let s = 0;
          for (let t = lo; t < hi; t++) s += qi[t] * kj[t];
          return s / Math.sqrt(hd);
        }))
      );
      attention.push(A);
      for (let i = 0; i < L; i++)
        for (let j = 0; j < L; j++)
          for (let t = lo; t < hi; t++) heads[i][t] += A[i][j] * v[j][t];
    }

    const out = x.map((xi, i) => {
      const a = linear(heads[i], model.out_proj_weight, model.out_proj_bias);
      const h1 = layerNorm(xi.map((val, t) => val + a[t]), model.norm1_weight, model.norm1_bias);
      const ff = linear(
        linear(h1, model.linear1_weight, model.linear1_bias).map((z) => Math.max(0, z)),
        model.linear2_weight, model.linear2_bias
      );
      return layerNorm(h1.map((val, t) => val + ff[t]), model.norm2_weight, model.norm2_bias);
    });

    const pooled = new Array(d).fill(0).map((_, t) => out.reduce((s, r) => s + r[t], 0) / L);
    const logits = linear(pooled, model.output_weight, model.output_bias);
    return { tokens, ids, p: softmax(logits)[1], attention };
  }

  const api = { PAD, UNK, tokenize, encode, run };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.TinyTransformer = api;
})(typeof self !== "undefined" ? self : this);
