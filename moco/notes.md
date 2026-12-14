Notes for MoCo (He, Fan, Wu, Xie, Girshick, 2019/2020). Format is described at the top of lib.js;
run `node tools/check.mjs moco` after editing.

## Wait — MoCo came first
page: 1
quote: We present Momentum Contrast (MoCo) for unsupervised visual representation learning.
tag: Context
topic: Background

We're reading this after [SimCLR](simclr/), but MoCo is actually older: it appeared in November 2019, SimCLR three months later. The two papers attacked the same question from opposite ends:

- **SimCLR:** get lots of negatives by making the batch huge (4096+ images, 32–128 TPU cores).
- **MoCo:** get lots of negatives *without* a huge batch, by remembering embeddings from previous batches.

Then they swapped ideas. MoCo v2 (2020) took SimCLR's MLP projection head and stronger augmentations and beat SimCLR on 8 GPUs. So read this paper as "the efficient engineering route to the same goal".

## Contrastive learning as a dictionary
page: 1
quote: an encoded “query” should be similar to its matching key and dissimilar to others
tag: Core idea
topic: Objective

MoCo's framing: the encoder builds a **dictionary**. Each image's embedding is a key; a new view of an image is a query, and the task is to look up its matching key among many others.

That framing makes the two requirements obvious:

1. **Large** — more keys means a harder, more informative lookup (the same reason [SimCLR wants big batches](simclr/#negatives-come-for-free-from-the-batch)).
2. **Consistent** — all keys should come from (nearly) the same encoder, otherwise the query is compared against embeddings that live in slightly different spaces.

Previous methods got one or the other. MoCo's whole contribution is getting both.

## InfoNCE is the same loss as SimCLR's
page: 2
quote: this loss is the log loss of a (K+1)-way softmax-based classifier that tries to classify q as k+
tag: Math
topic: Loss

$$
\mathcal{L}_q = -\log \frac{\exp(q\cdot k_+/\tau)}{\sum_{i=0}^{K} \exp(q\cdot k_i/\tau)}
$$

This is exactly [SimCLR's NT-Xent](simclr/#nt-xent-is-just-softmax-cross-entropy) with different bookkeeping: $q$ and $k$ are L2-normalized, so the dot product is cosine similarity, and the softmax picks the positive out of $K+1$ candidates.

The only real difference is **where the $K$ negatives come from**: SimCLR takes them from the current batch, MoCo from a queue.

## Three ways to keep the dictionary
page: 3
quote: The three mechanisms differ in how the keys are maintained and how the key encoder is updated.
tag: Core idea
topic: Architecture

- **(a) End-to-end** — keys come from the current batch, encoded by the network being trained. Perfectly consistent, but dictionary size = batch size, capped by GPU memory. This is SimCLR's route.
- **(b) Memory bank** — store an embedding for *every* image in the dataset and sample negatives from it. Huge dictionary, but each stored embedding was computed whenever that image was last seen — up to a whole epoch ago, by a very different encoder. Inconsistent.
- **(c) MoCo** — a queue of only the last ~65k keys, all encoded by a slowly changing copy of the network.

## The queue
page: 3
quote: The introduction of a queue decouples the dictionary size from the mini-batch size.
tag: Method
topic: Negatives

Each step, the current batch's keys are pushed into the queue and the oldest batch is dropped. With batch 256 and $K = 65{,}536$, the queue holds keys from the last 256 steps.

![A toy queue of 6 batches with 4 keys each (the paper: 65,536 keys at batch 256, so 256 batches), at made-up places on the circle. One image per batch is followed in its own hue; the rest are gray. Each step the key encoder's outputs for the new batch go in and the oldest batch comes out. The query, the followed image's other view, is contrasted with its own key and with the queued keys, so this step's positive key is a negative for the next six steps' queries.](anim/queue.webm)

Dropping the oldest keys matters: they were made by the oldest encoder, so they're the least consistent with the current one. A memory bank never drops anything, which is exactly its problem.

## The momentum encoder
page: 3
quote: a relatively large momentum (e.g., m = 0.999, our default) works much better than a smaller value
tag: Core idea
topic: Architecture

You can't backpropagate through 65k queued keys. So the key encoder $f_k$ gets no gradients and is instead an exponential moving average of the query encoder $f_q$:

$$
\theta_k \leftarrow m\,\theta_k + (1-m)\,\theta_q
$$

With $m = 0.999$, the key encoder changes very slowly, so keys encoded 256 steps apart are still nearly comparable. That slowness is the point.

![Encoder weights drawn as a 2D point. The query encoder's path is made up: a slow drift plus step-to-step noise standing in for SGD's jitter. The key encoder is computed from it with the update above. Amber marks are where the key encoder was when each batch now in the queue was encoded, one mark per 32 of the last 256 steps. At m = 0 the key encoder is the query encoder, so the queued keys come from encoders scattered by the noise. At m = 0.999 it trails about 1,000 steps behind and the noise averages out, so the marks sit on one short, smooth stretch. How much that matters in a real network depends on how noisy its weights are, which this drawing does not know.](anim/momentum.webm)

This "slow teacher" trick outlived the queue: BYOL, DINO and DINOv2 all keep an EMA target network, even though they drop negatives entirely. Worth remembering when we get there.

## Momentum ablation: slow is essential
page: 5
quote: at the extreme of no momentum (m is 0), the training loss oscillates and fails to converge
tag: Result
topic: Training

The small table on this page runs $m$ from 0 to 0.9999. $m = 0$ means "copy the query encoder every step" — the queue then holds keys from 256 different encoders, and training doesn't converge at all. Anything from 0.99 to 0.9999 works (57.8–59.0); even 0.9 already costs almost 4 points (55.2 against 59.0 at the default 0.999). A clean demonstration that **consistency** is the property that matters, not just size.

## Shuffling BN: the same leak SimCLR found
page: 4
quote: The model appears to “cheat” the pretext task and easily finds a low-loss solution.
tag: Caveat
topic: Training

This is the [BatchNorm shortcut from the SimCLR notes](simclr/#a-sneaky-shortcut-through-batchnorm) — MoCo actually reported it first. BN statistics computed over a GPU's mini-batch leak which samples are in that batch, and the model uses the leak to find its positive.

MoCo's fix differs from SimCLR's global BN: shuffle the order of samples *before* sending them to the key encoder's GPUs, so a query and its positive key are normalized with statistics from different subsets. Same goal, cheaper.

## Mechanism comparison
page: 5
quote: But it is 2.6% worse than MoCo. This is inline with our hypothesis
tag: Result
topic: Negatives

Figure 3 on this page compares all three mechanisms with the same loss and augmentations:

- **End-to-end** tracks MoCo while it fits in memory, then runs out at batch 1024 on 8×32 GB GPUs.
- **Memory bank** keeps scaling in size but stays 2.6 points behind at $K=65536$ — the cost of stale keys.
- **MoCo** reaches 60.6% top-1 under the linear probe.

60.6% is well below SimCLR's 69.3% with the same ResNet-50. That gap is almost entirely augmentation and the projection head, not the mechanism: MoCo v2 adds those and reaches 71.1% (mentioned on page 6).

## The real headline: transfer
page: 6
quote: A main goal of unsupervised learning is to learn features that are transferrable.
tag: Result
topic: Evaluation

The linear probe was not MoCo's main argument. The paper's claim is that **fine-tuned on detection and segmentation**, MoCo features beat ImageNet-supervised pretraining in 7 tasks (Tables 2–6), e.g. +3.7 AP on VOC detection with the Instagram-1B model.

That was a big deal in 2019: it was the first convincing case that you could replace supervised ImageNet pretraining for dense tasks. It's also a reminder from the [linear evaluation note](simclr/#what-linear-evaluation-measures): the linear probe and fine-tuning can rank methods differently.

## Training on uncurated data
page: 4
quote: This dataset is relatively uncurated comparing to IN-1M, and has a long-tailed, unbalanced distribution of real-world data.
tag: Caveat
topic: Data

MoCo also trains on ~1 billion Instagram images. Gains over ImageNet pretraining are real but **small** (usually under 1 point extra), despite ~700× more images. The paper's honest takeaway is that the method works on messy data, not that more data alone helps much.

This question — how to make self-supervised learning actually benefit from huge uncurated data — is the main thing DINOv2 solves later, with automatic data curation.
