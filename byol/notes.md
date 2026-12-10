Notes for BYOL (Grill, Strub, Altché, Tallec, Richemond et al., DeepMind, 2020). Format is described at the top of lib.js;
run `node tools/check.mjs byol` after editing.

## The paper that drops negatives
page: 1
quote: While state-of-the art methods rely on negative pairs, BYOL achieves a new state of the art without them.
tag: Context
topic: Background

Everything so far in this library was about *supplying* negatives: [a huge batch](simclr/#negatives-come-for-free-from-the-batch), [a queue](moco/#the-queue), and [MoCo v2](mocov2/) showing the two are interchangeable. Nobody questioned that negatives were needed, for a simple reason. "Make two views of an image agree" has a trivial solution: output the same vector for every image. Negatives are what rule that out.

BYOL (June 2020) removes them and trains with positives only. The loss it minimizes is one a constant output satisfies perfectly, and the network does not go there.

So read this paper as two separate things:

- **An empirical fact**, well supported: the method trains stably and beats the contrastive methods of its day.
- **An explanation of that fact**, which the paper offers as a hypothesis ([here](#collapse-is-the-worst-point-for-the-online-network)) and which later work argued over ([here](#the-batch-norm-debate)).

## The observation that started it
page: 3
quote: the randomly initialized network only achieves 1.4% by itself
tag: Core idea
topic: Bootstrapping

Take a network with random weights and freeze it. Train a second network to predict the first one's output on a *different augmented view* of the same image. No labels, no negatives.

| | ImageNet linear probe |
|---|---:|
| the frozen random network | 1.4% |
| the network trained to predict it | 18.8% |

The student ends up far better than its teacher. The paper reports the number without analysing it. A plausible reading: the student has to give the same answer for every crop and color change of an image, so it must find what those views share, which the random teacher never had to.

If a bad target yields a better network, use that network as the next target, and repeat. That loop is the "bootstrap" in the name. BYOL makes it continuous: the target is a slow moving average of the network being trained, so it improves a little after every step.

## Two networks, one extra head
page: 4
quote: Note that this predictor is only applied to the online branch, making the architecture asymmetric between the online and target pipeline.
tag: Method
topic: Architecture

| | SimCLR | MoCo v2 | BYOL |
|---|---|---|---|
| view 1 goes through | encoder + projector | encoder + projector | **online**: encoder + projector + **predictor** |
| view 2 goes through | the same network | momentum copy | **target**: momentum copy (encoder + projector) |
| gradient into view 2's branch | yes | no | no |
| negatives | rest of the batch | queue | none |

The target network is [MoCo's momentum encoder](moco/#the-momentum-encoder) under another name: $\xi \leftarrow \tau\,\xi + (1-\tau)\,\theta$, with no gradient. MoCo used it to keep a queue of negatives consistent. Here the queue is gone and the momentum copy only produces the thing to predict.

What is new is the **predictor** $q_\theta$, a small MLP on the online side only. The online network does not have to *equal* the target's projection. It has to produce something from which the target's projection can be predicted.

Details:

- Projector: 2048 → 4096 (BN, ReLU) → 256. The predictor is the same kind of MLP, 256 → 4096 → 256.
- $\tau$ starts at 0.996 and rises to 1 on a cosine schedule. Watch the symbol: in this paper $\tau$ is the momentum (MoCo's $m$), not a temperature. BYOL has no temperature.
- After training, only the online encoder $f_\theta$ is kept, as with [SimCLR's head](simclr/#why-throw-away-the-projection-head).

## The loss is the positive half of InfoNCE
page: 4
quote: mean squared error between the normalized predictions and target projections
tag: Math
topic: Loss

With $\bar q$ the L2-normalized prediction and $\bar z'$ the L2-normalized target projection:

$$
\mathcal{L}_{\theta,\xi} = \lVert \bar q_\theta(z_\theta) - \bar z'_\xi \rVert_2^2 = 2 - 2\cos\big(q_\theta(z_\theta),\, z'_\xi\big)
$$

Compare [NT-Xent](simclr/#nt-xent-is-just-softmax-cross-entropy), whose log splits into two terms:

$$
\ell_{i,j} = \underbrace{-\,s_{ij}/\tau}_{\text{pull the positive in}} + \underbrace{\log \sum_{k\neq i} \exp(s_{ik}/\tau)}_{\text{push every other view away}}
$$

BYOL keeps a term of the first kind and has nothing of the second. There is no softmax, no temperature, and nothing in the loss that refers to another image.

The loss is symmetrized (each view takes a turn on the online side) and minimized **with respect to $\theta$ only**. The minimum over both networks is 0, reached by any constant output. Everything interesting is in why training does not arrive there.

## Not gradient descent on any single loss
page: 4
quote: There is therefore no a priori reason why BYOL’s parameters would
tag: Core idea
topic: Collapse

The first half of the paper's argument is about what kind of procedure this is.

- $\theta$ moves down the gradient of the loss.
- $\xi$ does not. It follows $\theta$ by moving average and never sees a gradient.

If both moved downhill on $\mathcal{L}$, the pair would slide to the collapsed minimum. But the target's update is not a descent direction, and the authors conjecture that no loss exists for which the joint update is gradient descent. The comparison they draw is to a GAN: two sets of parameters, each updated by its own rule, with no single objective going down.

That makes "the loss has a collapsed minimum" a weaker statement than it sounds. A minimum only attracts a procedure that descends. It does not make collapse impossible, and the paper says so: the dynamics "still admit undesirable equilibria", which were not observed in practice.

This framing is where [SimSiam](simsiam/) starts. It asks which part matters, the missing gradient or the slow averaging, and finds it is the missing gradient.

## Collapse is the worst point for the online network
page: 5
quote: we hypothesize that the undesirable equilibria are unstable
tag: Math
topic: Collapse

The second half asks what the online network is pushed towards. Suppose the predictor is always optimal for the current networks. The best squared-error prediction is the conditional mean,

$$
q^\star(z_\theta) = \mathbb{E}\big[z'_\xi \mid z_\theta\big],
$$

and with it the loss becomes a conditional variance:

$$
\mathbb{E}\,\big\lVert q^\star(z_\theta) - z'_\xi \big\rVert_2^2 = \mathbb{E}\Big[\sum_i \mathrm{Var}\big(z'_{\xi,i} \mid z_\theta\big)\Big]
$$

In words: how much of the target's variation the online projection fails to account for.

- Knowing less never lowers a conditional variance. A constant $z_\theta$ carries no information, so $\mathrm{Var}(z' \mid z_\theta) \le \mathrm{Var}(z' \mid c)$: collapse is where this loss is **largest** for the online network.
- The *target* could cheat, since a constant $z'_\xi$ has zero variance. But $\xi$ is never trained on the loss. It only moves towards $\theta$.

So the online network is rewarded for keeping whatever helps predict the target, and the target then inherits it.

### How much this establishes

- It assumes an optimal predictor, and drops the normalization and the symmetrization (footnote 6 on page 4). The trained method has none of these properties exactly.
- It shows which way the online network is pushed while the target is not collapsed. It does not show the coupled system cannot drift to a constant. The word in the quote is "hypothesize".
- The moving average gets a specific job here: change the target slowly enough that the predictor stays near-optimal. The paper [tests that reading](#the-moving-average-turns-out-to-be-optional) directly.

## The batch-norm debate
page: 5
quote: This MLP consists in a linear layer with output size 4096 followed by batch normalization
tag: Caveat
topic: Collapse

This inconspicuous line became the centre of an argument after the paper came out. None of what follows is in this PDF.

**The challenge (August 2020).** A widely read blog post by Fetterman and Albrecht reported that their BYOL reimplementation collapsed when batch normalization was removed from the MLPs. Their hypothesis: BN subtracts the batch mean, so every output depends on the other images in the batch. That is a comparison against other images, entering through the normalization instead of the loss. On this reading BYOL was contrastive after all. It is the same channel as the [BatchNorm leak in SimCLR](simclr/#a-sneaky-shortcut-through-batchnorm), this time doing something useful.

**The reply (October 2020).** The BYOL authors' follow-up, "BYOL works even without batch statistics" (arXiv 2010.10241), replaced BN with group normalization plus weight standardization, which use no batch statistics, and reported 73.9% against 74.3% with BN. So batch statistics are not required. Their reading of the failure without any normalization: BN was compensating for a poor initialization, not supplying negatives.

**Independent evidence.** [SimSiam](simsiam/#batch-norm-does-not-explain-it-either) keeps BN exactly as it is, removes only the stop-gradient, and collapses. BN on its own does not prevent collapse.

**Where that leaves things.** "BN is a hidden contrastive loss" does not hold as stated. What survives is narrower: these methods are sensitive to normalization and initialization, and BN is one of several ways to get that right. Why the dynamics avoid collapse was later analysed for linear networks (Tian, Chen and Ganguli, 2021, arXiv 2102.06810), where the predictor, the stop-gradient, the moving average and weight decay each have a role. For deep networks it remains an empirical fact with partial theory.

## 74.3% with a ResNet-50
page: 6
quote: which is a 1.3% (resp. 0.5%) improvement over the previous self-supervised state of the art
tag: Result
topic: Evaluation

Linear probe on ImageNet, standard ResNet-50:

| | top-1 |
|---|---:|
| SimCLR | 69.3 |
| MoCo v2 | 71.1 |
| InfoMin Aug. | 73.0 |
| **BYOL** | **74.3** |
| supervised (SimCLR's baseline) | 76.5 |
| supervised (stronger baseline) | 78.9 |

The supervised gap at equal size shrinks to 2.2 points, or 4.6 against the better-trained baseline, which the authors quote themselves.

Beyond the probe:

- **Few labels.** Fine-tuning on 1% of ImageNet labels: 53.2% top-1 against SimCLR's 48.3%.
- **Bigger networks.** 79.6% with a ResNet-200 (2×), 250M parameters. As with [SimCLR's 4× model](simclr/#read-the-matches-supervised-claim-carefully), compare points of equal size in Figure 1.
- **Transfer.** The text says BYOL "outperforms SimCLR on all benchmarks" in Table 3. Against the authors' own SimCLR reproduction it is 0.2 behind on DTD (linear) and on SUN397 (fine-tuned). Close to all.

Two things about how the number was produced:

- The probe's learning rate was chosen on 10,009 images held out from the *training* set, and accuracy is then reported on the official validation set. That is cleaner than tuning on the reported set, as [MoCo v2 does for its temperature](mocov2/#the-head-only-pays-off-after-retuning-the-temperature).
- The run is 1000 epochs at batch 4096 on 512 TPU cores. The rows above differ in epochs, batch size and augmentation, each taken from its own paper. [SimSiam's reproduction table](simsiam/#the-comparison-table-is-a-reproduction) reruns them under one protocol, and BYOL still leads at long schedules.

## Batch size: flat down to 256
page: 8
quote: the performance of BYOL remains stable over a wide range of batch sizes from 256 to 4096
tag: Result
topic: Batch size

| batch | 4096 | 1024 | 256 | 128 | 64 |
|---|---:|---:|---:|---:|---:|
| BYOL | 72.5 | 72.2 | 71.8 | 69.6 | 59.7 |
| SimCLR (their reproduction) | 67.9 | 67.4 | 64.3 | 63.6 | 59.2 |

(300 epochs, Table 16 on page 26.) SimCLR loses 3.6 points going from 4096 to 256, because the batch is its supply of negatives. BYOL loses 0.7. With no negatives, the batch is just a batch.

Three qualifications:

- Small batches are run by **accumulating gradients** over $N$ steps, so the optimizer still takes large-batch steps. The only thing that actually sees fewer images is batch normalization, and the authors attribute the drop below 256 to it.
- At batch 64 the two methods are level. "Robust to batch size" means robust above about 256.
- A small batch is not a small budget. The separate batch-512 run (73.7%, Appendix G) took about four days on 64 TPU cores.

## Less sensitive to augmentation, not free of it
page: 8
quote: When image augmentations are reduced to mere random crops, BYOL still displays good performance
tag: Caveat
topic: Augmentation

| | BYOL | SimCLR (their reproduction) |
|---|---:|---:|
| full augmentation | 72.5 | 67.9 |
| no color jitter or grayscale | 63.4 | 45.7 |
| crops only | 59.4 | 40.3 |

[SimCLR needs color distortion](simclr/#crop-color-is-the-crucial-pair) because two crops of one photo share a color histogram, and matching histograms is enough to pick the positive out of a batch. BYOL has no batch of candidates to pick from. The authors' explanation is that it is rewarded for keeping anything the target encodes, shortcut or not.

The comparison favours BYOL clearly. In absolute terms it still loses 13 points with crops alone, so the augmentations remain what defines the representation, as in [SimCLR's core idea](simclr/#the-core-idea-in-one-line). The conclusion on page 10 says as much: BYOL "remains dependent on existing sets of augmentations that are specific to vision", and carrying it to other kinds of data means designing new ones.

That dependence is the opening for [masked autoencoders](mae/#almost-no-augmentation-needed), where the training signal comes from hiding part of the input and crops alone are enough.

## A slow target, but not a frozen one
page: 8
quote: There is a trade-off between updating the targets too often and updating them too slowly
tag: Result
topic: Target network

| target | $\tau$ | top-1 (300 ep) |
|---|---:|---:|
| fixed random network | 1 | 18.8 |
| moving average | 0.999 | 69.8 |
| moving average | 0.99 | **72.5** |
| moving average | 0.9 | 68.4 |
| copy of the online network each step | 0 | 0.3 |

Put this next to [MoCo's momentum ablation](moco/#momentum-ablation-slow-is-essential). The shape is the same: a broad plateau of slow updates, and failure at $\tau = 0$.

The reasons given differ. In MoCo a fast key encoder makes the queue inconsistent. Here there is no queue. The paper's account is that a jumpy target is one the predictor cannot keep up with, which is the assumption behind [the variance argument](#collapse-is-the-worst-point-for-the-online-network).

The top row is [the experiment that motivated the method](#the-observation-that-started-it): a target that never improves is stable and caps the result at 18.8%.

## Predictor and target network are both needed
page: 9
quote: The only variant that performs well without negative examples (i.e., with β = 0) is BYOL
tag: Result
topic: Ablations

Table 5b writes SimCLR and BYOL as two corners of one family: a weight $\beta$ on the negative term (1 for SimCLR, 0 for BYOL), with or without a predictor, with or without a target network.

| predictor | target network | negatives | top-1 |
|:-:|:-:|:-:|---:|
| ✓ | ✓ | no | **72.5** (BYOL) |
| ✓ | ✓ | yes | 70.9 |
| | ✓ | yes | 70.7 |
| | | yes | 69.4 (SimCLR) |
| ✓ | | yes | 69.1 |
| ✓ | | no | 0.3 |
| | ✓ | no | 0.2 |
| | | no | 0.1 |

- **With negatives, every variant trains** (69–71%). Negatives are a sufficient defence against collapse, whatever else is attached.
- **Without them, both additions are required.** Either one alone gives chance accuracy.
- **Negatives do not help BYOL.** Added back untuned they cost 1.6 points. With a retuned temperature they match it (72.7% in Table 18, page 27) and do not beat it.
- **A target network helps SimCLR too**, with the number of negatives unchanged: 69.4 → 70.7. The text calls this +1.6, though these two rows differ by 1.3.

One detail of the setup matters for the next note. "No target network" here means the second branch is the online network itself, *with gradients flowing through it*. The case of the same weights with the gradient stopped is only in the appendix.

## The moving average turns out to be optional
page: 10
quote: we can remove the target network without collapse by making the predictor near-optimal
tag: Result
topic: Collapse

[The paper's argument](#collapse-is-the-worst-point-for-the-online-network) gives the moving average one job: keep the predictor close to optimal. If so, another way of keeping it optimal should also work. Version 3 of the paper tests this with the target set to a plain copy of the online network, gradient stopped:

| target = stop-gradient copy of online | top-1 (300 ep) |
|---|---:|
| nothing else changed | 5.5 |
| predictor learning rate ×2 | 62.8 |
| predictor learning rate ×10 | 66.6 |
| predictor solved in closed form on each batch (linear) | 52.5 |
| BYOL with the moving average | 72.5 |

(Table 21 on page 31, and the text on this page. Table 5a lists 0.3% for what reads as the same setting as the first row. It fails either way.) Raising the projector's learning rate as well undoes the effect, so it is specifically the predictor that must run ahead.

What this changes:

- The moving average is **not what prevents collapse**. A fast predictor does it too. In this table the average is worth about 6 points of accuracy.
- It qualifies the main-text ablations, where removing the target network looks fatal. Table 5b's version also lets gradients into the second branch, and Table 5a's keeps the predictor at the default learning rate.
- The 5.5% row is BYOL with only a stop-gradient left. [SimSiam](simsiam/), written at the same time, is that configuration made to work: 68.1% at 100 epochs, with a different optimizer, different head normalization and a constant predictor learning rate.
