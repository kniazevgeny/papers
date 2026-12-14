Notes for SimCLR (Chen et al., 2020). Format is described at the top of lib.js;
run `node tools/check.mjs simclr` after editing to confirm every quote is found.

## Where this paper sits
page: 1
quote: This paper presents SimCLR: a simple framework for contrastive learning of visual representations.
tag: Context
topic: Background

By early 2020, self-supervised vision had two camps: hand-designed **pretext tasks** (predict rotation, solve jigsaws, colorize) and **contrastive** methods (CPC, InstDisc, MoCo). Contrastive methods were winning, but each came with machinery: memory banks, momentum encoders, special architectures.

SimCLR's contribution is less a new idea than a *subtraction*: strip contrastive learning down to one encoder, one loss, in-batch negatives, and then ablate carefully to find which ingredients actually matter. The three findings in the abstract — augmentation composition, a nonlinear projection head, big batches — became the default recipe for the next wave (MoCo v2, BYOL, SimSiam, DINO).

## Read the "matches supervised" claim carefully
page: 1
quote: Gray cross indicates supervised ResNet-50.
tag: Caveat
topic: Evaluation

The headline 76.5% top-1 that "matches a supervised ResNet-50" comes from **SimCLR (4x)** — a ResNet-50 four times wider, roughly 375M parameters against about 24M for the supervised baseline. At equal size (the plain "SimCLR" dot), the gap to supervised is still around 7 points.

That's still a big result for 2020: a linear classifier on frozen features, with no labels during pretraining. Just compare points at the same x-coordinate.

## The core idea in one line
page: 2
quote: SimCLR learns representations by maximizing agreement between differently augmented views of the same data example
tag: Core idea
topic: Objective

Treat every image as its own class. Two random augmentations of the same image should map to nearby embeddings; augmentations of *different* images should map far apart.

![A toy, shared by the clips in this series: six made-up images, a linear map into 2D as the encoder, and Gaussian noise in place of augmentation (the photo, crop and color views are only schematic). Every embedding is a direction, a point on the circle, and an image's two views share its hue. The dots move by real gradient steps on NT-Xent at τ = 0.2, with the rest of the batch as the only negatives. The toy cannot undo noise in its own input, so siblings end up neighbors rather than one point, while the six images spread evenly round the circle.](anim/two-views.webm)

The interesting consequence: **the augmentations define what the representation ignores.** If two crops of a dog must match, the network learns to discard position and scale; if a color-jittered copy must match, it learns to discard color. You never tell the model what a dog is — you tell it which differences don't matter. [Which augmentations matter most](#crop-color-is-the-crucial-pair) turns out to be the paper's biggest finding.

## Negatives come for free from the batch
page: 2
quote: we treat the other 2(N − 1) augmented examples within a minibatch as negative examples
tag: Method
topic: Batch size

There's no separate store of negatives. A batch of $N$ images becomes $2N$ views; for each view, its sibling is the positive and the remaining $2(N-1)$ views are negatives.

This is why batch size matters so much here: at $N=4096$ each positive is contrasted against 8,190 negatives. More negatives make the task harder and the gradient more informative. MoCo got the same effect differently — a queue of past embeddings from a slowly updated momentum encoder — which works with small batches on ordinary GPUs. SimCLR needed 32–128 TPU cores to get there.

## NT-Xent is just softmax cross-entropy
page: 2
quote: for convenience, we term it NT-Xent
tag: Math
topic: Loss

Write $s_{ik} = z_i^\top z_k / (\|z_i\|\,\|z_k\|)$ for cosine similarity. For a positive pair $(i, j)$:

$$
\ell_{i,j} = -\log \frac{\exp(s_{ij}/\tau)}{\sum_{k \neq i} \exp(s_{ik}/\tau)}
$$

Read it as a $(2N-1)$-way classification: "which of the other views is my sibling?", with logits $s_{ik}/\tau$ and the positive as the correct class.

Two knobs matter:

- **Normalization** puts all embeddings on the unit sphere, so the model can't cheat by inflating norms.
- **Temperature $\tau$** sharpens the softmax. Small $\tau$ makes the loss focus on the *hardest* negatives (the ones with high similarity), because their softmax weight dominates the gradient. Table 5 on page 7 shows $\tau = 0.1$ beating $0.5$ by almost 4 points.

![Made-up positions: an anchor view, its sibling, and the six views of three other images (N = 4, so 2(N − 1) = 6 negatives). Line width is each negative's softmax weight as a share of all six, which sets how hard the gradient pushes the anchor away from it. The closest negative takes 47% of the push at τ = 0.5 and 93% at τ = 0.1. The numbers belong to these positions, not to a trained model.](anim/temperature.webm)

## A sneaky shortcut through BatchNorm
page: 3
quote: the model can exploit the local information leakage to improve prediction accuracy without improving representations
tag: Caveat
topic: Training

With data parallelism, each device normalizes with its *own* batch statistics. Both views of an image land on the same device, so the BN statistics carry a faint signature of "which images are together here". The network can use that to identify positives without learning anything about the image content.

The fix is to compute BN mean and variance across all devices (Global BN). MoCo's version of the same fix is "Shuffle BN". It's a good general lesson for self-supervised objectives: if there's any side channel that solves the task, the optimizer will find it.

## What "linear evaluation" measures
page: 3
quote: a linear classifier is trained on top of the frozen base network
tag: Method
topic: Evaluation

Freeze the encoder, train only a linear layer on labeled ImageNet, report its accuracy. It asks whether the classes are already **linearly separable** in the learned features.

It's the standard yardstick for comparing methods, but it's not the whole story. Some representations score modestly under a linear probe but fine-tune very well ([masked autoencoders](mae/#frozen-features-are-the-weak-spot), a couple of years later, are the famous case). Keep that in mind when you read later papers that switch to fine-tuning numbers.

## Crop + color is the crucial pair
page: 5
quote: it is critical to compose cropping with color distortion
tag: Result
topic: Augmentation

Why color in particular? Two random crops of the same photo share a **color histogram** almost exactly (Figure 6 on this page). With crops alone, the network can match views by comparing color distributions — a shortcut that solves the contrastive task without understanding shapes or objects.

Color distortion destroys that shortcut, forcing the model to match on content. It's the same lesson as [the BatchNorm note](#a-sneaky-shortcut-through-batchnorm): contrastive learning is only as good as the shortcuts you remove. The paper also finds that contrastive learning wants *stronger* augmentation than supervised learning does.

## Why throw away the projection head?
page: 6
quote: nonlinear projection is better than a linear projection (+3%), and much better than no projection (>10%)
tag: Result
topic: Architecture

The loss is applied to $z = g(h)$, but downstream tasks use $h$, the layer *before* the head. And $h$ is better than $z$ by over 10 points.

The explanation: the contrastive loss explicitly trains $z$ to be **invariant** to the augmentations — so $z$ throws away color, orientation and similar information. Some of that information is useful downstream. The nonlinear head $g$ absorbs the invariance, leaving $h$ richer.

This "train through a head, use the backbone" pattern stuck: MoCo v2 adopted the MLP head within weeks, and BYOL, SimSiam and DINO all keep a projection head that is discarded after training.
