Notes for GIVT, "Generative Infinite-Vocabulary Transformers" (Tschannen, Eastwood, Mentzer; ECCV 2024). Page numbers
follow the arXiv v4 PDF. Format is described at the top of lib.js; run `node tools/check.mjs givt` after editing.

## The VQ recipe, and what it costs
page: 2
quote: employed a two-stage approach which first trains a Vector-Quantized Variational Autoencoder
tag: Context
topic: Background

By 2023 the standard way to generate images with a transformer was [VQ-VAE's two stages](vqvae/#the-prior-comes-second), scaled up: a tokenizer turns each image into a grid of integers from a codebook, and a transformer learns to generate those integers like words. VQGAN and MaskGIT are the systems this paper measures itself against.

The appeal of integer tokens is that images become text-like. A multimodal model can just concatenate the image codebook with the word vocabulary.

The question the paper asks: if [the costs of quantization](#three-costs-of-quantization) exist only so that a transformer can use its usual softmax, can the transformer be changed instead?

## Three costs of quantization
page: 2
quote: A large vocabulary, on the other hand, can lead to low vocabulary utilization
tag: Context
topic: Background

As page 2 lists them:

- **Quantization isn't differentiable**, so it needs workarounds like [straight-through](vqvae/#copy-the-gradient-across-the-argmin).
- **Vocabulary size is a bind.** A small codebook is easy to model but throws away detail, which hurts generation fine detail and dense prediction. A large one suffers from **low utilization**: many codewords go unused, the problem the [VQ-VAE paper never measured](vqvae/#dead-codewords-were-never-counted). Fixing it takes entropy losses, codebook splitting, resets.
- **Large embedding tables**, one row per codeword, at both input and output.

## Two changes to a standard decoder
page: 3
quote: predicts the parameters of a d-variate Gaussian Mixture Model
tag: Core idea
topic: Architecture

A standard decoder-only transformer has a lookup table at the input (token ID to vector) and a softmax at the output (vector to a probability over IDs). GIVT changes exactly those two layers (Fig. 2):

| | discrete-token transformer | GIVT |
|---|---|---|
| a token is | an integer in $\{1, \dots, K\}$ | a real vector in $\mathbb{R}^d$ (a "soft token") |
| input layer | embedding lookup, $K$ rows | one linear layer, $d \to$ width |
| output layer | logits, softmax over $K$ | parameters of a Gaussian mixture over $\mathbb{R}^d$ |
| loss | cross-entropy | negative log-density of the true next vector |

Everything between is unchanged: causal attention mask, **teacher forcing** (during training, each position sees the true previous tokens, not the model's own samples), sequential sampling at test time.

## Soft tokens come straight from a VAE
page: 5
quote: The representation z is reshaped into a hw-length sequence of d-dimensional real-valued vectors
tag: Core idea
topic: Architecture

The soft tokens come from a [β-VAE](#a-gaussian-vae-replaces-the-quantizer) whose encoder outputs a $16 \times 16$ grid of 16-dimensional vectors for a 256 px image. That grid, flattened in raster order, is the sequence. No component quantizes anything (Fig. 3).

In the terms of the [VQ-VAE note on tokenizers](vqvae/#two-meanings-of-token): the tokenizer is still an encoder network, but its output is the token directly, with no nearest-neighbour step and no vocabulary. It is the same kind of token the [Universal Brain Model](universal-brain/#a-token-is-one-sensor-for-half-a-second) feeds its encoder, and here a model also *generates* such tokens.

## A Gaussian VAE replaces the quantizer
page: 5
quote: We first train a continuous-latent β-VAE
tag: Method
topic: Tokenizer

The tokenizer is an ordinary VAE with one knob:

- The encoder predicts a mean $\mu$ and standard deviation $\sigma$ for every latent value, and samples $z = \mu + \sigma \odot \epsilon$ with $\epsilon \sim \mathcal{N}(0, I)$. This is the **reparameterization trick**: the randomness sits in $\epsilon$, so gradients flow through $\mu$ and $\sigma$, and nothing needs a straight-through hack.
- The loss is reconstruction plus $\beta$ times $\mathrm{KL}(\mathcal{N}(\mu, \sigma^2) \,\Vert\, \mathcal{N}(0, I))$, which has a closed form. A **β-VAE** is just a VAE with that weight exposed.
- Reconstruction is MSE plus a perceptual loss plus a GAN loss, copied from MaskGIT.

## MaskGIT's VAE, minus the quantizer, with a tiny β
page: 10
quote: remove the VQ layer and related losses
tag: Method
topic: Tokenizer

The architecture is MaskGIT's VAE with the VQ layer and its losses removed and a linear layer predicting $\mu, \sigma$ in their place. Default: $d = 16$ channels per token, one token per 16 × 16 pixels, $\beta = 5 \cdot 10^{-5}$.

That $\beta$ is tiny. The KL term barely regularizes, so the latent is close to a plain autoencoder's. Its effect is nonetheless large, [in both directions](#easy-to-reconstruct-versus-easy-to-model).

Unlike [VQ-VAE's](vqvae/#the-vae-part-is-nominal), this KL term is real: the encoder is stochastic, and the prior pulls on it during training.

## The output is a mixture of Gaussians per token
page: 6
quote: predicts 2kd + k parameters per soft token
tag: Math
topic: Loss

At each position the transformer outputs a $k$-component Gaussian mixture over the next soft token $z \in \mathbb{R}^d$, with diagonal covariance:

$$
\tilde p(z) = \sum_{m=1}^{k} \pi_m \prod_{c=1}^{d} \mathcal{N}\!\big(z_c;\ \mu_{m,c},\ \sigma_{m,c}^2\big)
$$

That is $kd$ means, $kd$ standard deviations and $k$ weights: $2kd + k$ numbers, 528 for $k = d = 16$, against $K$ logits for a VQ model with a $K$-word codebook. Weights go through a softmax and deviations through a softplus.

## The loss is cross-entropy for a density
page: 6
quote: We use the standard cross-entropy loss (which is equivalent to the negative log-likelihood)
tag: Math
topic: Loss

The loss is the negative log-density of the true next token, summed over the sequence:

$$
\mathcal{L} = \mathbb{E}_z\Big[-\sum_{t} \log \tilde p\big(z_t \mid z_{<t},\, c\big)\Big]
$$

with $c$ the class label for conditional generation. This is the continuous analogue of cross-entropy, and for a single Gaussian it is a variance-weighted squared error.

## Two assumptions inside the mixture
page: 13
quote: only led to very modest gains of about 3%
tag: Caveat
topic: Loss

Within one mixture component the 16 channels are **independent**; correlations between channels have to come from mixing components.

And a mixture, unlike a softmax over codewords, cannot put probability on arbitrary shapes; $k$ limits it. The ablations say $k = 16$ is where gains plateau (page 12), and a single Gaussian with full covariance gains only about 3%.

## Easy to reconstruct versus easy to model
page: 12
quote: increasing β leads to decreased (better) sampling FID
tag: Result
topic: Ablation

The most useful result in the paper is Fig. 4 (page 8), which varies the VAE's KL weight $\beta$ and measures two things. **FID** (Fréchet inception distance) compares the statistics of generated or reconstructed images with real ones in a pretrained network's feature space; lower is better.

- **Reconstruction FID gets worse** as $\beta$ grows: a more regularized latent stores less, and the decoder has to invent more.
- **Sampling FID gets better** as $\beta$ grows: the latent is pushed toward a standard Gaussian, which a transformer can model more easily.

The best generator is at neither end. The tokenizer that reconstructs best is not the one whose tokens are easiest to generate.

## The same dial VQ turns with codebook size
page: 12
quote: it is common in the literature to explore and tune hyper-parameters such as β
tag: Context
topic: Ablation

The [β trade-off](#easy-to-reconstruct-versus-easy-to-model) is the continuous version of one VQ models make with codebook size, which [page 2](#three-costs-of-quantization) describes in words: small codebooks easy to model, large ones detailed. In GIVT it becomes a single smooth dial. The paper notes, fairly, that VQ papers tune codebook size and commitment weight in the same way.

Because the two stages are trained separately, this dial has to be set by sweeping and retraining both. That is why the authors flag [end-to-end training](#end-to-end-training-is-left-for-later) as a natural next step.

## No mask token in an infinite vocabulary
page: 7
quote: there is no obvious choice to define a special mask token
tag: Method
topic: Masked variant

Besides left-to-right generation, GIVT has a **MaskGIT**-style variant. MaskGIT trains like BERT: hide a random subset of tokens and predict them all at once. It generates in a fixed number of rounds (16 here), each round filling in the most confident predictions, so it needs far fewer steps than one token at a time.

With integer tokens, "hidden" is easy: add a `[MASK]` ID to the vocabulary. With real vectors there is no spare value; every vector is a possible token.

## A flag vector instead of a mask token
page: 7
quote: we concatenate one of two learned special vectors in the feature dimension
tag: Method
topic: Masked variant

GIVT's fix is to zero the hidden vectors and concatenate a learned flag vector to every position, `[MASK]` or `[UNMASK]`.

Compare [MAE](mae/#the-encoder-never-sees-a-mask-token), which avoids the question in its encoder by dropping hidden patches entirely and only adds a learned mask token in the decoder. Both solve the same problem: telling a network which inputs to trust when any value could be real.

## The cleanest comparison: MaskGIT with and without VQ
page: 13
quote: GIVT-MaskGIT obtains a 38% lower FID than MaskGIT
tag: Result
topic: Masked variant

The masked variant uses the same VAE architecture as MaskGIT minus quantization, a comparable transformer size, and the same 16 steps, so the difference isolates "VQ tokens versus continuous tokens".

On class-conditional ImageNet, continuous tokens win at both sizes: FID 4.64 against MaskGIT's 4.92 at 256 px (Table 1), a small gap, and 4.86 against 7.80 at 512 px (Table 2), a large one. The MaskGIT numbers were rerun by the authors from public code.

## Sampling tricks, ported to continuous outputs
page: 8
quote: we instead scale the covariance matrices of the predicted Gaussian
tag: Method
topic: Sampling

Discrete generators rely on decoding tricks. Each has to be rethought for a density:

- **Temperature** sharpens a softmax. GIVT's analogue is **variance scaling**: multiply each predicted $\sigma$ by $t < 1$, so samples stay closer to the mode. $t = 0.9$–$0.95$ works best.
- **Nucleus sampling** keeps the most likely tokens. With one Gaussian this amounts to truncating the tails, which is close to variance scaling, so it is not pursued.
- **Beam search** carries over unchanged: keep the $B$ sequences with highest total log-density.
- **Top-$k$** has no analogue: there is no list of candidates to cut.
- **Classifier-free guidance** needs a new derivation ([next note](#guidance-as-a-reshaped-density)).

## Every sampler helps, and the headline depends on it
page: 13
quote: with DB-CFG being the most effective one across all configurations
tag: Result
topic: Sampling

Fig. 5 (page 8) shows that every sampling trick helps, on every model configuration. For the large causal model with $k = 16$ and the adapter, FID goes from 5.24 with plain sampling to 3.46 with variance scaling and 2.59 with guidance.

The headline numbers depend heavily on the choice of sampler. That is also true of the VQ baselines, which use top-$k$ and classifier rejection.

## Guidance as a reshaped density
page: 9
quote: since we directly predict a density
tag: Math
topic: Sampling

**Classifier-free guidance (CFG)**, from diffusion models: train the model both with the class label $c$ and with a "null" label $\varnothing$, then at sampling time push away from the unconditional prediction. For diffusion this is done on the score, the gradient of the log-density:

$$
\tilde\epsilon(z, c) = (1 + w)\,\epsilon(z, c) - w\,\epsilon(z, \varnothing)
$$

Since $\epsilon \propto \nabla_z \log \tilde p$, this is the score of a reweighted density. GIVT predicts densities directly, so it can sample from that density itself:

$$
p_{\text{CFG}}(z \mid c) \propto \tilde p(z \mid c)^{1 + w}\, \tilde p(z \mid \varnothing)^{-w}
$$

Regions the class makes more likely than average get boosted; regions likely regardless of class get suppressed.

## Rejection sampling from the guided density
page: 9
quote: We empirically find that drawing 1000 samples is enough
tag: Method
topic: Sampling

The [guided density](#guidance-as-a-reshaped-density) is not normalized and has no closed form, so GIVT uses **rejection sampling**:

1. Pick a mixture component from the conditional prediction.
2. Propose 1,000 candidates from that component with doubled spread, $\mathcal{N}(\mu_c, 2\sigma_c)$, which covers the target, since unconditional predictions are observed to be wider (Fig. 6).
3. Accept one with probability proportional to target over proposal.

At least one candidate is accepted 99.9% of the time; otherwise it falls back to an ordinary sample. The cost is two forward passes per step plus cheap parallel sampling. Diagonal covariance is what keeps this tractable, one more reason the full-covariance variant was dropped.

## Competitive, with careful caveats on who it beats
page: 12
quote: GIVT-Causal obtains FID of 3.35
tag: Result
topic: Evaluation

Class-conditional ImageNet, FID against the training set (Tables 1 and 2). Comparing the best guided setting of each:

- **Against VQ sequence models the win is clear.** The 304M GIVT (3.35 FID at 256 px) beats a 1.4B VQGAN (5.20). The 1.67B GIVT-Causal-L+A (2.59) beats ViT-VQGAN-L (3.04), which uses 4× as many tokens and so 4× the sampling compute (Appendix G).
- **Against diffusion it is "competitive", as the abstract says.** At 256 px DiT is still better, 2.27 against 2.59. At 512 px GIVT-L edges ahead, 2.92 against 3.04, with a larger model; the paper says so in a parenthesis.

[Not everything in these comparisons is matched](#not-every-comparison-is-matched).

## Not every comparison is matched
page: 6
quote: where FID is calculated w.r.t. the training set
tag: Caveat
topic: Evaluation

GIVT uses MaskGIT's VAE, the VQ baselines their own tokenizers. VQ versus continuous is cleanly isolated only in the [MaskGIT comparison](#the-cleanest-comparison-maskgit-with-and-without-vq).

The FID reference set is ImageNet training images, the standard ADM protocol.

The best numbers also use the [adapter](#the-adapter-a-small-flow-trained-with-givt), which the baselines do not have.

## The adapter: a small flow trained with GIVT
page: 7
quote: We use a small invertible flow model
tag: Method
topic: Evaluation

"+A" is a small invertible network (112k parameters, page 10) between the VAE and GIVT, trained with GIVT to reshape the latents into something easier to model. Because it is invertible it needs no extra loss: samples go back through the inverse, then the VAE decoder.

It stands in for joint training of VAE and GIVT, which the paper [leaves for later](#end-to-end-training-is-left-for-later).

## Frozen features and dense prediction
page: 14
quote: is only outperformed by MAGE
tag: Result
topic: Representations

**Linear probe** on ImageNet, using unconditional GIVT's layer-18 features, average-pooled (Table 4).

GIVT's 65.1% matches the VQ autoregressive model (VIM + ViT, also 65.1) at half the size and a quarter of the sequence length. All decoder-only generators are far behind encoder-style models for frozen features: MAGE, a masked encoder–decoder, reaches 78.9. For scale, [MAE's ViT-L probe](mae/#frozen-features-are-the-weak-spot) was 73.5–75.8, itself lower than contrastive methods. Generative pretraining does not give linearly separable features for free.

## Dense prediction: comparable to VQ
page: 14
quote: performs slightly worse in depth estimation
tag: Result
topic: Representations

UViM encodes a segmentation or depth map with a VQ-VAE and predicts the codes from the image (Table 3, page 13). Replacing its VQ-VAE with a β-VAE and its decoder with GIVT gives COCO panoptic quality 40.2 against 39.0 (higher is better), and NYU depth RMSE 0.474 against 0.459 (lower is better).

Better on one task, slightly worse on the other: "comparable", as the paper says.

## "Infinite vocabulary" is a framing
page: 19
quote: the infinite vocabulary is a consequence of continuous latents
tag: Context
topic: Synthesis

The title's "infinite vocabulary" is explained in Appendix A: a real-valued token can take infinitely many values, so as a vocabulary it is infinite. Even at float32 precision a single channel would need $2^{32}$ entries. GIVT never builds that vocabulary; it models the density instead.

## Discrete or continuous tokens: where this leaves the question
page: 19
quote: Continuous latents naturally fit intrinsically continuous-valued data
tag: Context
topic: Synthesis

Is embeddings-as-tokenizer a thing? Putting the library's papers side by side:

| | input to the transformer | prediction target | where it is discrete |
|---|---|---|---|
| ViT, [MAE](mae/#the-target-is-raw-pixels-and-only-the-hidden-ones) | linear patch embedding | normalized pixels | nowhere |
| BEiT (in the MAE notes) | linear patch embedding | codes from a separate tokenizer | target only |
| [Universal Brain Model](universal-brain/#discrete-targets-from-k-means-not-from-a-tokenizer-network) | per-device patch network | k-means codes of the raw patch | target only |
| [VQ-VAE](vqvae/#tokens-index-a-learned-table), VQGAN, MaskGIT | codebook vector for each token | the next token's ID | input and output |
| **GIVT** | linear projection of VAE latents | a density over the next latent | nowhere |

So: yes, in two directions. *Understanding* models have used continuous embeddings as tokens since ViT. *Generative* sequence models used codebooks because a softmax needs a vocabulary; GIVT drops the discreteness with two layer changes and no loss in quality. Discrete tokens keep one advantage, compatibility with text vocabularies ([next note](#what-is-shown-and-what-is-promised)).

## What is shown, and what is promised
page: 4
quote: improvements in models as ours are straight-forward to transfer to multimodal interleaved modeling
tag: Caveat
topic: Claims

Three claims in the paper are argued rather than tested: multimodal transfer, [end-to-end training](#end-to-end-training-is-left-for-later) and [other modalities](#other-modalities-are-named-not-tried).

**Multimodal transfer.** The introduction counts compatibility with interleaved text-and-image models as an advantage over diffusion. No multimodal experiment is in the paper. Mixing GIVT's soft tokens with discrete word tokens would need two output heads, a softmax for words and a mixture for image latents, and a rule for which to use when. Plausible, and not shown. This is exactly the point where VQ tokens are simplest: one vocabulary, one softmax.

## End-to-end training is left for later
page: 7
quote: this setup comes with its own set of challenges
tag: Caveat
topic: Claims

Without quantization the VAE and GIVT could in principle be trained jointly, through the reparameterization trick. The paper does not do it, citing loss balancing, and uses the [adapter](#the-adapter-a-small-flow-trained-with-givt) as a partial substitute. The [β trade-off](#easy-to-reconstruct-versus-easy-to-model) is still set by hand.

## Other modalities are named, not tried
page: 14
quote: applications of GIVT to other modalities such as audio and time-series modeling
tag: Caveat
topic: Claims

Audio and time series are named as future work. The method is tested on ImageNet generation and two dense prediction tasks.

## The good results need everything at once
page: 10
quote: We configure our GIVT models to predict a 16-mixture GMM
tag: Caveat
topic: Claims

Limits that are in the paper, if quiet:

- The good results need the **large model, adapter, 16-component mixture and guidance** together; the 304M model without guidance is at FID 5.67 (Table 1, page 6).
- **Channel independence** within each mixture component is an assumption that works at $d = 16$; nothing tests larger $d$.
- **Sampling is sequential**: 256 steps for the causal model, the same as VQGAN, against 16 for the masked variant.
