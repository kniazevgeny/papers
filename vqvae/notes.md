Notes for VQ-VAE, "Neural Discrete Representation Learning" (van den Oord, Vinyals, Kavukcuoglu; NeurIPS 2017).
Page numbers follow the arXiv v2 PDF. Format is described at the top of lib.js; run `node tools/check.mjs vqvae` after editing.

## A VAE whose latents are integers
page: 1
quote: the encoder network outputs discrete, rather than continuous, codes
tag: Context
topic: Background

This paper changes two things about the [variational autoencoder](#a-variational-autoencoder-in-one-equation), as the abstract says: the codes are **discrete**, one integer per latent position, and the prior is **learned** after the fact rather than fixed. The motivation is [posterior collapse](#posterior-collapse-a-strong-decoder-ignores-the-latent), which discrete codes, it turns out, [resist](#the-test-that-breaks-ordinary-vaes).

This is the paper behind the word "token" for images. Every later system that turns a picture into a sequence of integers for a transformer descends from it, and [GIVT](givt/) is the paper that asks whether the integers were needed.

## A variational autoencoder in one equation
page: 3
quote: Typically, the posteriors and priors in VAEs are assumed normally distributed with diagonal covariance
tag: Context
topic: Background

A **variational autoencoder (VAE)** has three parts: an encoder that maps an input $x$ to a distribution over latent codes $q(z \mid x)$, a decoder $p(x \mid z)$ that maps a code back to data, and a prior $p(z)$ over codes. It is trained by maximizing the **ELBO** (evidence lower bound):

$$
\log p(x) \ge \mathbb{E}_{q(z \mid x)}\big[\log p(x \mid z)\big] - \mathrm{KL}\big(q(z \mid x)\,\Vert\, p(z)\big)
$$

reconstruct well, but keep each code's distribution close to the prior. To generate, sample $z$ from the prior and decode. In the standard VAE everything is Gaussian and continuous.

## Posterior collapse: a strong decoder ignores the latent
page: 1
quote: where the latents are ignored when they are paired with a powerful autoregressive decoder
tag: Context
topic: Background

Give a VAE a very strong decoder, such as PixelCNN, which generates an image pixel by pixel, each conditioned on the ones before. It can model the data well with no help from $z$, so the KL term pushes $q(z \mid x)$ onto the prior and the latents end up carrying nothing.

That failure is called **posterior collapse**, and avoiding it is the paper's stated reason for discrete codes.

## Tokens index a learned table
page: 3
quote: the samples drawn from these distributions index an embedding table
tag: Core idea
topic: Quantization

The model keeps a **codebook**: $K$ vectors $e_1, \dots, e_K \in \mathbb{R}^D$, learned along with the networks. An image goes through:

1. **Encode.** A CNN maps the image to a grid of vectors $z_e(x)$, e.g. $32 \times 32$ vectors of dimension $D$ for a 128 px image.
2. **Quantize.** Replace each vector by its nearest codebook entry:

$$
k = \arg\min_j \lVert z_e(x) - e_j \rVert_2, \qquad z_q(x) = e_k
$$

3. **Decode** the grid of chosen entries back to an image.

The integers $k$ are the **tokens**. With $K = 512$ each is a 9-bit symbol. The encoder plus the argmin is the **tokenizer**: it turns an image into a $32 \times 32$ grid of integers, to be modeled as a language model models words.

## Two meanings of "token"
page: 3
quote: a regular autoencoder with a particular non-linearity that maps the latents to 1-of-K embedding vectors
tag: Context
topic: Quantization

Is "embeddings as tokenizer" a thing? There are two senses, and this paper is the second:

- **Input side.** A ViT, or the [Universal Brain Model](universal-brain/#a-token-is-one-sensor-for-half-a-second), maps each patch to a vector with a linear layer or small network and calls that vector the token. Nothing is discrete.
- **Discrete tokens.** Here the embedding is followed by a nearest-neighbour lookup, so the token is an *index*, and the codebook is the vocabulary. Only this kind can be predicted with a softmax, as words are.

[GIVT](givt/#two-changes-to-a-standard-decoder) is the third option: keep continuous vectors and still generate them autoregressively.

## Copy the gradient across the argmin
page: 3
quote: we approximate the gradient similar to the straight-through estimator
tag: Math
topic: Training

The argmin has no useful gradient: nudge $z_e$ slightly and the chosen $e_k$ usually does not change. Backpropagation stops at the quantizer.

The fix is the **straight-through estimator**: in the forward pass use $z_q$, in the backward pass pretend the quantizer was the identity:

$$
\frac{\partial \mathcal{L}}{\partial z_e} := \frac{\partial \mathcal{L}}{\partial z_q}
$$

In code this is one line, `z_q = z_e + stopgrad(z_q - z_e)`: its value is $z_q$, but its gradient flows to $z_e$ unchanged. [Why that works, and what it costs](#why-copying-the-gradient-works-and-its-bias).

## Why copying the gradient works, and its bias
page: 4
quote: Since the output representation of the encoder and the input to the decoder share the same D dimensional space
tag: Math
topic: Training

Encoder output and decoder input live in the same $D$-dimensional space. The decoder's gradient says which way the input vector should move to lower the loss, and moving $z_e$ that way may make it snap to a different codeword next time (Fig. 1, right).

The estimator is **biased**: it is the gradient of a different function. The paper calls it a choice that "worked well for the initial experiments" and does not analyze it.

## Why not a soft relaxation
page: 3
quote: the decoder was always able to invert the continuous relaxation
tag: Method
topic: Training

The alternatives on page 2 replace the hard choice with a smooth one: Gumbel-softmax, or a softened quantizer annealed to hard.

The authors report a specific failure of the latter: trained from scratch, the decoder learned to undo the softening, so no real quantization took place. Hard quantization in the forward pass removes that loophole.

## Three loss terms, three things trained
page: 4
quote: It is has three components that are used to train different parts of VQ-VAE
tag: Math
topic: Training

The objective, with $\mathrm{sg}$ the stop-gradient (identity forward, zero gradient):

$$
\mathcal{L} = -\log p\big(x \mid z_q(x)\big) + \big\lVert \mathrm{sg}[z_e(x)] - e \big\rVert_2^2 + \beta \big\lVert z_e(x) - \mathrm{sg}[e] \big\rVert_2^2
$$

(The paper prints the first term without the minus sign; it means the negative log-likelihood. With a Gaussian decoder it is mean squared error.)

| term | trains | does |
|---|---|---|
| reconstruction | decoder, and encoder via [straight-through](#copy-the-gradient-across-the-argmin) | make the image come back |
| codebook | codebook entries only | pull each chosen $e_k$ toward the encoder outputs assigned to it |
| commitment, weight $\beta$ | encoder only | pull the encoder output toward its chosen $e_k$ |

Straight-through skips the codebook, so only the second term learns it: [k-means in disguise](#the-codebook-term-is-online-k-means).

## Commitment keeps the encoder near its code
page: 4
quote: To make sure the encoder commits to an embedding and its output does not grow, we add a commitment loss
tag: Math
topic: Training

Nothing else ties the encoder's outputs to the codebook's region of space, so the encoder could move away faster than the codewords follow, its outputs growing without bound. The commitment term holds it near the code it chose.

The stop-gradients make the two pulls asymmetric: the codebook moves toward the encoder at full weight, the encoder toward the codebook at $\beta$. $\beta = 0.25$ throughout; results "did not vary for values of β ranging from 0.1 to 2.0".

The [stop-gradient](simsiam/#one-operation-separates-learning-from-collapse) is the same operation SimSiam later made central, here used to decide which side of a distance each term updates.

## The "VAE" part is nominal
page: 3
quote: we obtain a KL divergence constant and equal to log K
tag: Caveat
topic: Theory

The paper frames the model as a VAE. Look at what the ELBO's terms become:

- The encoder is deterministic: $q(z = k \mid x)$ is 1 for the nearest codeword and 0 for every other.
- During training the prior is uniform, $p(z) = 1/K$.
- So $\mathrm{KL}(q \Vert p) = \log K$ per latent, a constant. It has no gradient and is dropped.

What remains is an **autoencoder with a quantization bottleneck**; the only regularizer is that there are just $K$ choices per position. That is also why [posterior collapse](#posterior-collapse-a-strong-decoder-ignores-the-latent) has no lever here: collapse happens when the KL term makes using the latent costly, and here using the latent is free.

## The likelihood bound assumes a converged decoder
page: 4
quote: the decoder should not allocate any probability mass to p(x|z) for z
tag: Caveat
topic: Theory

The probabilistic reading comes back only after training, when a [prior is fitted](#the-prior-comes-second) to the codes the encoder actually produces.

The paper's likelihood bound, $\log p(x) \ge \log p(x \mid z_q)\,p(z_q)$, relies on the decoder having put all its mass on the one code the encoder picks. That is an argument, not a guarantee.

## The codebook term is online k-means
page: 11
quote: we can use exponential moving averages as an online version of this update
tag: Method
topic: Training

Hold the assignments fixed. The codebook loss $\sum_j \lVert z_{i,j} - e_i \rVert^2$ over the $n_i$ encoder outputs assigned to codeword $e_i$ is minimized by their mean:

$$
e_i = \frac{1}{n_i} \sum_{j=1}^{n_i} z_{i,j}
$$

That is the k-means update. Minibatches see only a sample, so the appendix keeps running averages instead, with $\gamma = 0.99$:

$$
N_i \leftarrow \gamma N_i + (1-\gamma)\, n_i, \qquad m_i \leftarrow \gamma m_i + (1-\gamma) \sum_j z_{i,j}, \qquad e_i = m_i / N_i
$$

The paper mentions it as an option "not used for the experiments in this work". It became the common choice in later VQ models, because it converges more smoothly than the gradient term.

## The same k-means as the brain model, behind an encoder
page: 11
quote: This update is typically used in algorithms such as K-Means.
tag: Context
topic: Training

Compare the [Universal Brain Model's targets](universal-brain/#discrete-targets-from-k-means-not-from-a-tokenizer-network): its codebooks are k-means centroids of the raw z-scored signal patches, frozen after 1,000 steps, with no encoder before the quantizer.

VQ-VAE runs the same k-means on the *output of a learned encoder*, while that encoder trains. The brain model's notes name the VQ-VAE-style "neural tokenizers" it chose not to use (LaBraM, BrainOmni); this is the design they come from.

## The prior comes second
page: 5
quote: After training, we fit an autoregressive distribution over z
tag: Core idea
topic: Generation

Training happens in two stages:

1. **VQ-VAE**, with a uniform prior: learn the tokenizer and the decoder.
2. **Prior**: freeze them, encode the whole dataset into token grids, and train an **autoregressive** model on those grids: a model that predicts each token from the ones before it in a fixed order, as a language model does. Here a PixelCNN for images and a WaveNet for audio.

To generate, sample a token grid from the prior one token at a time, then decode it to pixels in one pass.

## Tokens let the prior model layout, not texture
page: 5
quote: capture the global structure instead of the low-level statistics of images
tag: Core idea
topic: Generation

The point of the [two-stage split](#the-prior-comes-second) is where capacity goes. A PixelCNN on raw pixels spends most of its effort on local texture. On a $32 \times 32$ grid of tokens, each standing for a 4 × 4 patch, it models layout and objects, and the decoder handles texture.

The paper also notes the practical gain: sampling 1,024 tokens is far faster than sampling 49,152 pixel values.

## The template later systems scaled
page: 5
quote: Training the prior and the VQ-VAE jointly, which could strengthen our results, is left as future research
tag: Context
topic: Generation

The two-stage template, tokenizer then sequence model over tokens, is what VQGAN, DALL·E and MaskGIT later scaled, with transformers in place of the PixelCNN. [GIVT](givt/#the-vq-recipe-and-what-it-costs) keeps the two stages and removes the quantizer.

Joint training of prior and VQ-VAE is left as future research here.

## Discrete, at nearly no cost in likelihood
page: 5
quote: The VAE, VQ-VAE and VIMCO models obtain 4.51 bits/dim
tag: Result
topic: Evaluation

On CIFAR-10, same architecture throughout, likelihood in **bits per dimension** (the negative log-likelihood per pixel channel in bits; lower is better, 8 means no better than uniform over 256 values). VQ-VAE's 4.67 sits between the continuous Gaussian VAE at 4.51 and VIMCO at 5.14, the earlier discrete-latent model trained with a sampled-gradient estimator.

The claim is narrow and supported: VQ-VAE is the first discrete-latent model to come close to a continuous VAE, and clearly ahead of the previous discrete method.

## What the CIFAR-10 number is not
page: 5
quote: All reported likelihoods are lower bounds
tag: Caveat
topic: Evaluation

- **Not a strong likelihood.** Models without latents, such as Gated PixelCNN, were at about 3.0 bits/dim on CIFAR-10 by then (my figure, not the paper's). The introduction admits that the best likelihoods come from models "without latents but a powerful decoder" (page 1). The paper's case for latents is usefulness, not likelihood.
- **Bounds, not exact values**, and the text does not say which prior the VQ-VAE figure uses.
- **One small experiment**, a single dataset with no error bars.

## 42× fewer bits, slightly blurrier
page: 5
quote: We model images by learning a powerful prior (PixelCNN) over z.
tag: Result
topic: Images

ImageNet at 128 × 128 × 3 is encoded to a $32 \times 32$ grid with $K = 512$:

$$
\frac{128 \times 128 \times 3 \times 8 \text{ bits}}{32 \times 32 \times 9 \text{ bits}} \approx 42.6
$$

The reconstructions (Fig. 2) are "only slightly blurrier than the originals". The blur comes from the MSE reconstruction loss, which averages over plausible detail; the authors suggest a perceptual or adversarial loss instead. VQGAN later did exactly that, and it is the main reason VQ tokenizers got sharp.

## ImageNet samples are shown, not scored
page: 6
quote: Samples drawn from the PixelCNN were mapped to pixel-space with the decoder of the VQ-VAE
tag: Caveat
topic: Images

Samples from the PixelCNN prior (Fig. 3) are recognizable as their class (fox, whale, coral reef) but far from photographic.

The paper reports no sample-quality metric, so the image claims rest on the figures.

## The test that breaks ordinary VAEs
page: 6
quote: This setup typically breaks VAEs
tag: Result
topic: Posterior collapse

The direct test of the posterior-collapse claim, on DeepMind Lab frames (84 × 84 renders of a 3D maze game):

1. A first VQ-VAE maps each frame to a $21 \times 21$ token grid.
2. A **second** VQ-VAE compresses that grid to just **3 tokens** ($K = 512$ each, 27 bits for a whole image) and decodes with a **PixelCNN**, the kind of powerful decoder that normally learns to ignore its latent.

If collapse happened, the 3 tokens would carry nothing and the outputs would be unrelated to the input. Fig. 5 (page 7) shows outputs that keep the room layout and nearby walls of the input frame, with textures invented by the PixelCNN. The latents are used.

## 27 bits keep the layout; the decoder invents the rest
page: 7
quote: the textures are generated procedurally by the PixelCNN
tag: Caveat
topic: Posterior collapse

The three-token test is a qualitative demonstration on one dataset, and a persuasive one, since 27 bits is less than a single float32.

It also shows what a strong bottleneck does: the code keeps the layout, and the decoder makes up everything else.

## Speech tokens keep the words, not the voice
page: 7
quote: the reconstruction has the same content (same text contents)
tag: Result
topic: Audio

The audio experiments are the paper's strongest evidence that the tokens mean something.

- **Content, not waveform.** Speech compressed 64× and decoded keeps the words but not the exact waveform or prosody.
- **Speaker conversion** (page 8). The decoder is conditioned on a speaker ID. Encode one person's sentence, decode with another's ID, and you get the same words in the other voice. The tokens have shed speaker identity.

## Speech tokens that line up with phonemes
page: 8
quote: The accuracy of this 41-way classification was 49.3%
tag: Result
topic: Audio

On a model with $K = 128$ tokens at 25 Hz, each token is mapped to the phoneme it most often coincides with, out of 41. That mapping labels frames correctly **49.3%** of the time, against 7.2% for always guessing the most common phoneme. No phoneme labels were used in training.

How to read 49.3%: the mapping is fitted on the same alignments it is scored on, and it is many-to-one, 128 tokens onto 41 phonemes. It shows that tokens and phonemes are strongly related. It is not a phoneme recognizer. The footnote adds the opposite caveat: tokens might encode pairs or triples of phonemes, which a one-to-one mapping cannot credit.

## A prior over speech tokens speaks in words
page: 7
quote: contain clear words and part-sentences
tag: Result
topic: Audio

The prior trained on speech tokens produces "clear words and part-sentences" where WaveNet alone babbles: a rudimentary language model learned from raw audio, with no text.

## What the paper does not address
page: 2
quote: and has no variance issues
tag: Caveat
topic: Limits

**"No variance issues"** is true of the gradient, which is deterministic, but that gradient is [biased](#why-copying-the-gradient-works-and-its-bias) and the bias is not studied.

**Evaluation.** Apart from one CIFAR-10 likelihood table and the phoneme mapping, the evidence is samples and reconstructions shown in figures, with no FID or listening test. The video experiment (page 8) is also qualitative.

Nor is [codebook use](#dead-codewords-were-never-counted) measured. None of this undoes the contribution. The paper is short and its claims are mostly qualitative, but the recipe (nearest-neighbour codebook, straight-through, commitment loss, a prior over tokens) is the one still in use.

## Dead codewords were never counted
page: 3
quote: where K is the size of the discrete latent space
tag: Caveat
topic: Limits

The paper never reports how many of the $K$ codewords are actually used. Codewords that no encoder output is nearest to get no updates and stay dead.

This became the standard problem with VQ: as GIVT puts it, a large vocabulary "can lead to low vocabulary utilization", and later work added codebook resets, entropy penalties and lower-dimensional lookups to fight it ([GIVT's account](givt/#the-vq-recipe-and-what-it-costs)).

## Codes are chosen for reconstruction, not for modelling
page: 5
quote: Whilst training the VQ-VAE, the prior is kept constant and uniform.
tag: Caveat
topic: Limits

The tokenizer is fixed before the prior sees it, so the codes are chosen for reconstruction, not for being easy to model. GIVT makes this trade-off explicit with its [β sweep](givt/#easy-to-reconstruct-versus-easy-to-model).
