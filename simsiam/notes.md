Notes for SimSiam (Chen & He, 2020). Format is described at the top of lib.js;
run `node tools/check.mjs simsiam` after editing.

## What is left when everything is removed
page: 1
quote: simple Siamese networks can learn meaningful representations even using none of the following
tag: Context
topic: Background

By November 2020 each method in this line had named the ingredient that stops the network from mapping every image to one point:

| Method | What prevents collapse, per its paper |
|---|---|
| [SimCLR](simclr/), [MoCo](moco/) | negative pairs |
| SwAV | online clustering with balanced assignments |
| [BYOL](byol/) | a predictor plus a momentum-averaged target |

SimSiam, from two of the [MoCo v2](mocov2/) authors, deletes all three and still trains. What remains is two views, one shared encoder, a small predictor on one side and a stop-gradient on the other.

## One removal away from each method
page: 1
quote: SimSiam is related to each method by removing one of its core components
tag: Context
topic: Background

SimSiam is "BYOL without the momentum encoder", "SimCLR without negatives" and "SwAV without online clustering" at once. The paper's worth is in that position.

It is not the most accurate of these methods ([comparison](#the-comparison-table-is-a-reproduction)). It is the smallest one that works, which makes it the right place to ask what the others actually depend on.

## BYOL got there at the same time
page: 2
quote: Our work was done concurrently with this arXiv update
tag: Context
topic: Background

BYOL's authors reached part of this on their own: the third arXiv version of BYOL [drops the momentum encoder](byol/#the-moving-average-turns-out-to-be-optional) and survives with a faster predictor. Footnote 2 calls the two works concurrent.

## The whole method fits in a dozen lines
page: 2
quote: z = z.detach() # stop gradient
tag: Method
topic: Architecture

Algorithm 1 is complete as printed. Per image:

$$
\mathcal{L} = \tfrac12\,\mathcal{D}\big(p_1, \mathrm{stopgrad}(z_2)\big) + \tfrac12\,\mathcal{D}\big(p_2, \mathrm{stopgrad}(z_1)\big), \qquad \mathcal{D}(p, z) = -\frac{p}{\lVert p\rVert}\cdot\frac{z}{\lVert z\rVert}
$$

with $z = f(x)$ the encoder output (backbone plus projection MLP) and $p = h(z)$ the predictor output. This is [BYOL's loss](byol/#the-loss-is-the-positive-half-of-infonce) up to a constant and a factor, with one difference: the target $z_2$ comes from **the same network** $f$, not a slow copy of it.

`detach()` means $z_2$ is treated as a constant in that term. The encoder is updated through the branch that goes into the predictor and never through the branch that serves as the target.

## Settings that depart from BYOL
page: 3
quote: does not require a large-batch optimizer such as LARS
tag: Method
topic: Architecture

- Plain **SGD**, batch 512, learning rate $0.05 \times \text{batch}/256$. No LARS.
- Projection MLP: 3 layers, batch norm on every layer including the output, 2048-d out.
- Predictor: 2 layers with a **bottleneck**, 2048 → 512 → 2048, no BN on its output.
- Ablations run for 100 epochs.

## One operation separates learning from collapse
page: 3
quote: Without stop-gradient it degenerates immediately
tag: Core idea
topic: Collapse

Figure 2 is the paper's central experiment. Two runs share the architecture, the hyperparameters and the batch norm. One has `detach()`, the other does not. Without it, the loss hits $-1$, its minimum, almost at once, and the linear probe scores 0.1% against 67.7%.

![Illustrative only. The toy from the SimCLR and BYOL clips: six made-up images, a linear map into 2D as the encoder, noise for augmentation, the same start on both sides and real gradient steps. Both sides have the predictor and the symmetrized loss, and differ only in whether the gradient also flows into the target view. Without stop-gradient every image reaches one point and the standard deviation of the normalized outputs drops to 0. With it the points stay spread, at 0.71, which is 1/√d for d = 2. Over ten random seeds the left side collapses in 7. The right side never does, though in 5 it ends bunched to one side (std 0.23 to 0.35). The toy shows the effect, not the reason, and does not test the EM-like hypothesis.](anim/stop-gradient.webm)

What the experiment licenses:

- **Collapsed solutions exist for this loss and architecture**, and plain gradient descent finds them immediately.
- **Nothing held fixed across the two runs is sufficient to prevent collapse**: not the predictor, not batch norm, not the normalization in the loss.
- **Stop-gradient is necessary.** Whether it is *sufficient* is a separate question, and the answer is no. [It also needs the predictor](#without-the-predictor-stop-gradient-does-nothing).

## The output's spread tells collapse from failure
page: 3
quote: If the outputs collapse to a constant vector, their std over all samples should be zero for each channel
tag: Method
topic: Collapse

The middle plot of Figure 2 is the diagnostic to remember: the standard deviation of the normalized output, which stays near $1/\sqrt{d}$ with stop-gradient and drops to 0 without.

If outputs were spread evenly over the unit sphere in $d$ dimensions, each coordinate would have standard deviation about $1/\sqrt{d}$ (0.022 for $d = 2048$). A standard deviation of zero means every image maps to the same vector. Checking it tells collapse apart from a run that merely diverged, which also scores 0.1% (footnote 4 on page 4).

## Without the predictor, stop-gradient does nothing
page: 4
quote: using stop-gradient is equivalent to removing stop-gradient and scaling the loss by 1/2
tag: Math
topic: Predictor

This is the one statement in the paper that is derived instead of observed. Set $h$ to the identity, so $p = z$:

$$
\mathcal{L} = \tfrac12\,\mathcal{D}\big(z_1, \mathrm{stopgrad}(z_2)\big) + \tfrac12\,\mathcal{D}\big(z_2, \mathrm{stopgrad}(z_1)\big)
$$

The first term contributes the gradient through $z_1$ only, the second through $z_2$ only. Since $\mathcal{D}$ is symmetric in its arguments, their sum is

$$
\nabla_\theta \mathcal{L} = \tfrac12\,\nabla_\theta\,\mathcal{D}(z_1, z_2),
$$

the gradient of the plain loss with no stop-gradient, at half the step size. So the symmetric loss without a predictor *is* the collapsing case, and Table 1 confirms it at 0.1%.

The derivation covers only the symmetrized loss. For the one-sided loss, the need for $h$ is an observation.

## The predictor has to keep up
page: 4
quote: h with a constant lr (without decay) can work well
tag: Result
topic: Predictor

[Table 1](#without-the-predictor-stop-gradient-does-nothing)'s other two rows matter too. A predictor frozen at random initialization (1.5%) fails differently: the loss stays high and nothing converges, which is not collapse.

A predictor trained with its learning rate held constant instead of decayed is the best variant, 68.1 against the baseline's 67.7. The predictor has to keep tracking the current representation, which matches [BYOL's finding](byol/#the-moving-average-turns-out-to-be-optional) that the predictor must stay near-optimal.

## Small batches, plain SGD
page: 4
quote: Our method works reasonably well over this wide range of batch sizes
tag: Result
topic: Batch size

Table 2 sweeps the batch from 64 to 4096. Accuracy is flat at 67.9–68.1 from 256 to 2048, and drops to 66.1 at 64 and 64.0 at 4096.

With no negatives, the batch is not a source of anything, as in [BYOL](byol/#batch-size-flat-down-to-256). Two differences make this the stronger demonstration:

- These are **real** small batches with the learning rate scaled down to match. BYOL's sweep accumulated gradients to imitate a large batch.
- The optimizer is SGD throughout. SimCLR, BYOL and SwAV all use LARS.

At batch 64 the cost is 2 points, where BYOL's sweep lost 13.

## The drop at batch 4096 is the optimizer
page: 4
quote: our results show that a specialized optimizer is not necessary for preventing collapsing
tag: Caveat
topic: Batch size

By the authors' account, [the drop at 4096](#small-batches-plain-sgd) is the optimizer: plain SGD is known to struggle at that size, and they "expect" LARS to fix it. That was not run.

What the row does show is that a large-batch optimizer is not what keeps the method from collapsing.

## Batch norm does not explain it either
page: 5
quote: we have seen no evidence that BN helps to prevent collapsing
tag: Result
topic: Collapse

This section bears on [the argument that batch norm acts as hidden negatives](byol/#the-batch-norm-debate), which was circulating at the time. Table 3 (page 4) varies where the two MLP heads have BN: none at all gives 34.6%, against 68.1% for the default, and BN on the predictor output too makes training unstable, again without collapse.

Two facts carry the argument:

- **BN is not sufficient.** The [stop-gradient experiment](#one-operation-separates-learning-from-collapse) has identical BN in both runs, and one collapses.
- **BN in the heads is not necessary.** Without it accuracy halves, but the outputs stay spread out. The authors read the drop as an ordinary optimization problem, the same thing BN fixes in supervised training.

## Only the heads lose their batch norm
page: 4
quote: we remove all BN layers in the MLP heads
tag: Caveat
topic: Collapse

The limit of [the BN test](#batch-norm-does-not-explain-it-either): BN is removed from the *heads* only. The ResNet-50 backbone keeps all of its batch norm layers, so this is not a network free of batch statistics.

That experiment is in the BYOL authors' follow-up, which swaps every BN for group normalization with weight standardization and still trains. Together the two papers leave little of the hidden-negatives explanation standing.

## The hypothesis: two sets of variables, updated in turn
page: 5
quote: SimSiam is an implementation of an Expectation-Maximization (EM) like algorithm
tag: Core idea
topic: Hypothesis

If stop-gradient changes the outcome this much, the method is probably not minimizing the loss as written. The authors propose what it minimizes instead.

Give every image $x$ its own free vector $\eta_x$, a target representation that is a variable of the problem and not the output of any network. Then solve for the network weights $\theta$ and all the $\eta_x$ together, by alternating:

1. Hold the targets fixed, improve the network so that each augmented view lands on its image's target.
2. Hold the network fixed, move each target to where the network currently puts that image.

The analogy in the paper is **k-means**: step 1 is updating the centroids, step 2 is reassigning the points.

## Stop-gradient is alternation written as one line
page: 5
quote: The presence of stop-gradient is the consequence of introducing the extra set of variables
tag: Core idea
topic: Hypothesis

In step 1 of [the alternation](#the-hypothesis-two-sets-of-variables-updated-in-turn) the targets are constants by construction. Seen this way, stop-gradient is what alternating optimization looks like when written as one line of code, and removing it means solving a different problem.

Section 5 opens with the word "hypothesis", and the paper holds to it. [The next note](#stop-gradient-falls-out-of-the-alternation) has the equations, and [this one](#what-is-shown-and-what-is-conjectured) sorts out how much of it is supported.

## Stop-gradient falls out of the alternation
page: 6
quote: The stop-gradient operation is a natural consequence
tag: Math
topic: Hypothesis

The proposed objective (page 5), with $\mathcal{T}$ a random augmentation and $\mathcal{F}_\theta$ the network:

$$
\mathcal{L}(\theta, \eta) = \mathbb{E}_{x,\mathcal{T}}\Big[\big\lVert \mathcal{F}_\theta(\mathcal{T}(x)) - \eta_x \big\rVert_2^2\Big]
$$

Alternate between the two sets of variables:

$$
\theta^{t} \leftarrow \arg\min_\theta\, \mathcal{L}(\theta, \eta^{t-1}), \qquad \eta^{t}_x \leftarrow \mathbb{E}_{\mathcal{T}}\big[\mathcal{F}_{\theta^{t}}(\mathcal{T}(x))\big]
$$

The second has a closed form because the loss is a squared error: the best target for an image is its **mean embedding over all augmentations**.

## SimSiam is one-step alternation
page: 6
quote: SimSiam can be approximated by one-step alternation
tag: Math
topic: Hypothesis

[The alternation](#stop-gradient-falls-out-of-the-alternation) with two shortcuts:

- **One sample in place of the mean.** $\eta_x \leftarrow \mathcal{F}_{\theta^t}(\mathcal{T}'(x))$ for a single random view $\mathcal{T}'$. That is the second branch of the Siamese network.
- **One SGD step in place of the argmin.** The network moves once, then the targets are recomputed.

Substituting gives $\lVert \mathcal{F}_\theta(\mathcal{T}(x)) - \mathcal{F}_{\theta^t}(\mathcal{T}'(x)) \rVert^2$ with $\theta^t$ held constant: two views of one image, gradient through one side only.

## Where the predictor fits
page: 6
quote: to learn to predict the expectation
tag: Math
topic: Hypothesis

The [first shortcut](#simsiam-is-one-step-alternation) is crude, since one view is a noisy estimate of the mean. The optimal predictor is by definition

$$
h(z_1) = \mathbb{E}_z[z_2] = \mathbb{E}_{\mathcal{T}}\big[f(\mathcal{T}(x))\big],
$$

which is the mean that was skipped. So the conjecture is that $h$ learns to supply it. This is the same object as [BYOL's optimal predictor](byol/#collapse-is-the-worst-point-for-the-online-network), a conditional expectation, reached from a different direction.

## Two experiments the hypothesis predicted
page: 6
quote: All multi-step variants work well.
tag: Result
topic: Hypothesis

A hypothesis earns something when it predicts that a *different* algorithm should also work. Two are tried.

**Take many network steps per target update.** If SimSiam alternates every step, alternating less often should be fine. Targets are computed once, cached, and used for $k$ SGD steps. All variants in the small table train, and 10 and 100 steps are slightly better than SimSiam's 1 (68.9 at 100 against 68.1). Targets as stale as a full epoch still work, at 67.0.

The second experiment [replaces the predictor](#an-average-in-place-of-the-predictor).

## An average in place of the predictor
page: 6
quote: This variant has 55.0% accuracy without the predictor
tag: Result
topic: Hypothesis

If $h$ stands in for the mean over augmentations, keeping a running mean of each image's embedding should make $h$ unnecessary. With a per-image moving average (momentum 0.8) and **no predictor**: 55.0%. Without the average and without the predictor: 0.1%.

How far the two experiments go: [the multi-step one](#two-experiments-the-hypothesis-predicted) supports "alternating optimization is a valid description". This one supports "the predictor is related to the expectation", and no more than that, since 55.0% is 13 points short of the predictor it replaces.

## A predictor and stop-gradient do nothing for SimCLR
page: 8
quote: Neither the stop-gradient nor the extra predictor is necessary or helpful for SimCLR
tag: Result
topic: Hypothesis

Adding a predictor and stop-gradient to SimCLR does nothing for it (66.5 → 66.0). This fits [the hypothesis](#the-hypothesis-two-sets-of-variables-updated-in-turn): they are not general-purpose improvements. They belong to this optimization problem and not to the contrastive one.

## What is shown and what is conjectured
page: 7
quote: non-collapsing behavior still remains as an empirical observation
tag: Caveat
topic: Hypothesis

The paper is careful about its own claims, and it is easy to come away remembering more than it says. Sorted by strength:

| Claim | Status |
|---|---|
| Symmetric loss with no predictor equals the loss with no stop-gradient | **Derived** ([two lines](#without-the-predictor-stop-gradient-does-nothing)) |
| Collapsed solutions exist; removing stop-gradient or the predictor reaches them | **Shown by experiment** |
| Negatives, momentum encoder, large batch, LARS, BN in the heads are not needed to avoid collapse | **Shown by experiment** on ImageNet with a ResNet-50 (the basic result repeats on CIFAR-10) |
| SimSiam behaves like alternating optimization over $\theta$ and $\eta$ | **Hypothesis**, with [supporting experiments](#two-experiments-the-hypothesis-predicted) |
| The predictor approximates the mean over augmentations | **Hypothesis**, weaker support |
| Why the alternation does not collapse | **[Open](#why-the-alternation-avoids-collapse-is-open)** |

## Why the alternation avoids collapse is open
page: 7
quote: It does not explain why collapsing is prevented.
tag: Caveat
topic: Hypothesis

The alternating objective does not remove the problem: a constant network with constant targets gives $\mathcal{L}(\theta, \eta) = 0$, its global minimum. The hypothesis says what procedure SimSiam approximates. It does not say why that procedure stays away from the trivial solution.

## A trajectory argument, not a mechanism
page: 7
quote: The alternating optimization provides a different trajectory
tag: Caveat
topic: Hypothesis

The authors offer a sketch. Targets start as the outputs of a randomly initialized network, which are scattered, and an optimizer that updates each $\eta_x$ separately has no step that moves them all to one point together. That is an intuition about trajectories and comes with no experiment.

So "stop-gradient prevents collapse" is an accurate summary of the experiments and should not be read as a mechanism. The later analysis of linear models mentioned in [the BYOL notes](byol/#where-the-batch-norm-debate-leaves-things) is the nearest thing to one.

## The comparison table is a reproduction
page: 7
quote: All competitors are from our reproduction
tag: Result
topic: Evaluation

Table 4 is an ImageNet linear probe on ResNet-50, every method rerun by these authors with two 224-pixel views.

- SimSiam is **best at 100 epochs and fourth of five at 800**: 68.1 against 66.5–67.4 for the others, then 71.3 against BYOL's 74.3 and MoCo v2's 72.2. It learns fast and levels off early.
- BYOL ends 3 points ahead. The two differ in more than the momentum encoder (batch size, optimizer, heads), so this bounds what the moving average is worth more than it measures it. The authors' own wording is that it "may be beneficial for accuracy".
- "Competitive" in the abstract is fair. "Simplest" is the claim that holds without qualification.

## The reproductions are generous to the competition
page: 7
quote: improved reproduction vs. the original
tag: Caveat
topic: Evaluation

SimCLR, MoCo v2 and SwAV all come out *better* in [Table 4](#the-comparison-table-is-a-reproduction) than in their own papers (Table C.1, page 10).

MoCo v2 gains 2.4 points at 200 epochs from a symmetrized loss, the adjustment that [its own comparison](mocov2/#the-simclr-rows-were-not-rerun) lacked.

## On detection, the five are close
page: 7
quote: they can surpass or be on par with the ImageNet supervised pre-training
tag: Result
topic: Evaluation

On transfer (Table 5), the five methods sit within about 2 AP of each other on VOC and COCO, and all are level with supervised pretraining or ahead of it.

On detection the choice among them matters much less than the linear probe suggests, as in [MoCo v2](mocov2/#ten-points-on-imagenet-one-and-a-half-on-detection).

## "Siamese is the core factor" goes beyond the evidence
page: 7
quote: This comparison suggests that the Siamese structure is a core factor for their general success.
tag: Caveat
topic: Claims

The paper's broadest conclusion is that what SimCLR, MoCo, BYOL, SwAV and SimSiam share, two weight-sharing branches fed two views, is the reason they all work.

The support is an argument from the common factor: five different methods all succeed, and this is what they share. Two things are missing for that to be more than suggestive.

- **No method without the structure is in the comparison.** Every row of Tables 4 and 5 is Siamese, so the tables cannot show what happens without it.
- **The five share other things too**, above all the same augmentation recipe and the same projection-head pattern. [SimCLR's ablations](simclr/#crop-color-is-the-crucial-pair) and [BYOL's](byol/#less-sensitive-to-augmentation-not-free-of-it) both show the augmentations carrying a large part of the result.

## Two-view invariance is one route among several
page: 8
quote: Siamese networks are natural and effective tools for modeling invariance
tag: Context
topic: Claims

What the paper does establish is narrower than [its broadest claim](#siamese-is-the-core-factor-goes-beyond-the-evidence) and still useful: within this family, the pieces that looked essential (negatives, momentum, clustering) can each be removed.

A year later the same two authors led [MAE](mae/), which has a single branch, a single view and almost no augmentation, and matches or passes these methods when fine-tuned. Two-view invariance turned out to be one route to good representations among several.
