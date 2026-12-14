Notes for BYOL (Grill, Strub, Altché, Tallec, Richemond et al., DeepMind, 2020). Format is described at the top of lib.js;
run `node tools/check.mjs byol` after editing.

## The paper that drops negatives
page: 1
quote: While state-of-the art methods rely on negative pairs, BYOL achieves a new state of the art without them.
tag: Context
topic: Background

Everything so far in this library was about *supplying* negatives: [a huge batch](simclr/#negatives-come-for-free-from-the-batch), [a queue](moco/#the-queue), and [MoCo v2](mocov2/) showing the two are interchangeable. Nobody questioned that negatives were needed, for a simple reason. "Make two views of an image agree" has a trivial solution: output the same vector for every image. Negatives are what rule that out.

BYOL (June 2020) removes them and trains with positives only. The loss it minimizes is one a constant output satisfies perfectly, and the network does not go there.

![The toy from the SimCLR clips: six made-up images, a linear map into 2D as the encoder, noise for augmentation, the same start on both sides and real gradient steps. Left: only the positive term, with gradients into both views. Every image reaches one point and the loss reaches 0. Right: a predictor on the online side and a target that is a moving average of the online encoder, with no gradient (rings mark the target's output). The average uses τ = 0.99, faster than the paper's 0.996, to fit 240 steps. The points stay apart. This is the outcome in one toy, not an explanation, which the notes below discuss. Over ten random seeds the left side collapses in 7. The right side never does, though in one it ends bunched to one side.](anim/collapse.webm)

## A fact, and a hypothesis about it
page: 2
quote: We hypothesize (see Section 3.2) that the
tag: Context
topic: Background

Read this paper as two separate things:

- **An empirical fact**, well supported: the method trains stably and beats the contrastive methods of its day.
- **An explanation of that fact**, which the paper offers as a hypothesis ([here](#collapse-is-the-worst-point-for-the-online-network)) and which later work argued over ([here](#the-batch-norm-debate)).

## The observation that started it
page: 3
quote: the randomly initialized network only achieves 1.4% by itself
tag: Core idea
topic: Bootstrapping

Take a network with random weights and freeze it. Train a second network to predict the first one's output on a *different augmented view* of the same image. No labels, no negatives.

On the ImageNet linear probe, the student ends up far better than its teacher: 18.8% against 1.4%. The paper reports the number without analysing it. A plausible reading: the student has to give the same answer for every crop and color change of an image, so it must find what those views share, which the random teacher never had to.

## Bootstrapping: the student becomes the next teacher
page: 3
quote: using a slowly moving exponential average of the online network as the target network
tag: Core idea
topic: Bootstrapping

If [a bad target yields a better network](#the-observation-that-started-it), use that network as the next target, and repeat. That loop is the "bootstrap" in the name.

BYOL makes it continuous: the target is a slow moving average of the network being trained, so it improves a little after every step.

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

What is new is the **predictor** $q_\theta$, a small MLP on the online side only. The online network does not have to *equal* the target's projection. It has to produce something from which the target's projection can be predicted.

## The target is MoCo's momentum encoder
page: 3
quote: given a target decay rate
tag: Method
topic: Architecture

The target network is [MoCo's momentum encoder](moco/#the-momentum-encoder) under another name: $\xi \leftarrow \tau\,\xi + (1-\tau)\,\theta$, with no gradient. MoCo used it to keep a queue of negatives consistent. Here the queue is gone and the momentum copy only produces the thing to predict.

$\tau$ starts at 0.996 and rises to 1 on a cosine schedule (page 5). Watch the symbol: in this paper $\tau$ is the momentum (MoCo's $m$), not a temperature. BYOL has no temperature.

## Head sizes, and what is kept
page: 5
quote: output of this MLP is not batch normalized
tag: Method
topic: Architecture

- Projector: 2048 → 4096 (BN, ReLU) → 256. The predictor is the same kind of MLP, 256 → 4096 → 256.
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

## A minimum only attracts a procedure that descends
page: 4
quote: still admit undesirable equilibria
tag: Caveat
topic: Collapse

[No single loss going down](#not-gradient-descent-on-any-single-loss) makes "the loss has a collapsed minimum" a weaker statement than it sounds. It does not make collapse impossible either, and the paper says so: the dynamics "still admit undesirable equilibria", which were not observed in practice.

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

In words: how much of the target's variation the online projection fails to account for. [What follows from that](#discarding-information-can-only-raise-the-loss).

## Discarding information can only raise the loss
page: 5
quote: purely discarding information from the online projection cannot decrease the conditional
tag: Math
topic: Collapse

With an optimal predictor the loss is [a conditional variance](#collapse-is-the-worst-point-for-the-online-network). Two consequences:

- Knowing less never lowers a conditional variance. A constant $z_\theta$ carries no information, so $\mathrm{Var}(z' \mid z_\theta) \le \mathrm{Var}(z' \mid c)$: collapse is where this loss is **largest** for the online network.
- The *target* could cheat, since a constant $z'_\xi$ has zero variance. But $\xi$ is never trained on the loss. It only moves towards $\theta$.

So the online network is rewarded for keeping whatever helps predict the target, and the target then inherits it.

## How much the variance argument establishes
page: 5
quote: We hypothesize that the main role of BYOL’s moving-averaged target network is to ensure the near-optimality
tag: Caveat
topic: Collapse

- [The argument](#collapse-is-the-worst-point-for-the-online-network) assumes an optimal predictor, and drops the normalization and the symmetrization (footnote 6 on page 4). The trained method has none of these properties exactly.
- It shows which way the online network is pushed while the target is not collapsed. It does not show the coupled system cannot drift to a constant. The paper's word is "hypothesize".
- The moving average gets a specific job here: change the target slowly enough that the predictor stays near-optimal. The paper [tests that reading](#the-moving-average-turns-out-to-be-optional) directly.

## The batch-norm debate
page: 5
quote: This MLP consists in a linear layer with output size 4096 followed by batch normalization
tag: Caveat
topic: Collapse

This inconspicuous line became the centre of an argument after the paper came out. None of what follows is in this PDF.

**The challenge (August 2020).** A widely read blog post by Fetterman and Albrecht reported that their BYOL reimplementation collapsed when batch normalization was removed from the MLPs. Their hypothesis: BN subtracts the batch mean, so every output depends on the other images in the batch. That is a comparison against other images, entering through the normalization instead of the loss. On this reading BYOL was contrastive after all. It is the same channel as the [BatchNorm leak in SimCLR](simclr/#a-sneaky-shortcut-through-batchnorm), this time doing something useful.

## The reply: BYOL works without batch statistics
page: 8
quote: The only dependency on batch size in our training pipeline sits within the batch normalization layers
tag: Caveat
topic: Collapse

As the footnote quoted here says, BN is the only place the batch enters. The BYOL authors' follow-up (October 2020), "BYOL works even without batch statistics" (arXiv 2010.10241), replaced BN with group normalization plus weight standardization, which use no batch statistics, and reported 73.9% against 74.3% with BN.

So batch statistics are not required. Their reading of the failure without any normalization: BN was compensating for a poor initialization, not supplying negatives. Not in this PDF.

## Where the batch-norm debate leaves things
page: 9
quote: removing the weight decay in either BYOL or SimCLR leads to network divergence
tag: Caveat
topic: Collapse

**Independent evidence.** [SimSiam](simsiam/#batch-norm-does-not-explain-it-either) keeps BN exactly as it is, removes only the stop-gradient, and collapses. BN on its own does not prevent collapse.

**So** "BN is a hidden contrastive loss" does not hold as stated. What survives is narrower: these methods are sensitive to normalization and initialization, and BN is one of several ways to get that right. Why the dynamics avoid collapse was later analysed for linear networks (Tian, Chen and Ganguli, 2021, arXiv 2102.06810), where the predictor, the stop-gradient, the moving average and weight decay each have a role. For deep networks it remains an empirical fact with partial theory.

## 74.3% with a ResNet-50
page: 6
quote: which is a 1.3% (resp. 0.5%) improvement over the previous self-supervised state of the art
tag: Result
topic: Evaluation

Table 1 is the linear probe on ImageNet with a standard ResNet-50. The quoted gains are over InfoMin Aug. (73.0 top-1, 91.1 top-5); SimCLR and MoCo v2 sit at 69.3 and 71.1. The supervised gap at equal size shrinks to 2.2 points against SimCLR's supervised baseline (76.5), or 4.6 against the better-trained one (78.9), which the authors quote themselves.

- **Few labels.** Fine-tuning on 1% of ImageNet labels: 53.2% top-1 against SimCLR's 48.3%.
- **Bigger networks.** 79.6% with a ResNet-200 (2×), 250M parameters. As with [SimCLR's 4× model](simclr/#read-the-matches-supervised-claim-carefully), compare points of equal size in Figure 1.

## Transfer: ahead of SimCLR on nearly all benchmarks
page: 6
quote: outperforms SimCLR on all benchmarks and the Supervised-IN baseline
tag: Result
topic: Evaluation

The text says BYOL "outperforms SimCLR on all benchmarks" in Table 3 (page 7). Against the authors' own SimCLR reproduction it is 0.2 behind on DTD (linear) and on SUN397 (fine-tuned). Close to all.

## How the 74.3% was produced
page: 17
quote: on a local validation set
tag: Caveat
topic: Evaluation

- The probe's learning rate was chosen on 10,009 images held out from the *training* set, and accuracy is then reported on the official validation set. That is cleaner than tuning on the reported set, as [MoCo v2 does for its temperature](mocov2/#the-temperature-is-tuned-on-the-reported-number).
- The run is 1000 epochs at batch 4096 on 512 TPU cores. The other rows of Table 1 differ in epochs, batch size and augmentation, each taken from its own paper. [SimSiam's reproduction table](simsiam/#the-comparison-table-is-a-reproduction) reruns them under one protocol, and BYOL still leads at long schedules.

## Batch size: flat down to 256
page: 8
quote: the performance of BYOL remains stable over a wide range of batch sizes from 256 to 4096
tag: Result
topic: Batch size

Figure 3a plots the drop in accuracy as the batch shrinks from 4096, for BYOL and the authors' SimCLR reproduction, at 300 epochs (the values are in Table 16, page 26). SimCLR loses 3.6 points going from 4096 to 256 (67.9 to 64.3), because the batch is its supply of negatives. BYOL loses 0.7 (72.5 to 71.8). With no negatives, the batch is just a batch.

## A small batch is not a small budget
page: 8
quote: we average gradients over N consecutive steps before updating the online network
tag: Caveat
topic: Batch size

Three qualifications to [the batch-size result](#batch-size-flat-down-to-256):

- Small batches are run by **accumulating gradients** over $N$ steps, so the optimizer still takes large-batch steps. The only thing that actually sees fewer images is batch normalization, and the authors attribute the drop below 256 to it.
- At batch 64 the two methods are level, 59.7 and 59.2. "Robust to batch size" means robust above about 256.
- The separate batch-512 run (73.7%, Appendix G) took about four days on 64 TPU cores.

## Less sensitive to augmentation, not free of it
page: 8
quote: When image augmentations are reduced to mere random crops, BYOL still displays good performance
tag: Caveat
topic: Augmentation

Figure 3b removes augmentations one by one, for BYOL and the authors' SimCLR reproduction (values in Table 17, page 26). With crops only, BYOL falls from 72.5 to 59.4 and SimCLR from 67.9 to 40.3. Most of SimCLR's loss comes from dropping color jitter and grayscale alone, which leaves it at 45.7.

[SimCLR needs color distortion](simclr/#crop-color-is-the-crucial-pair) because two crops of one photo share a color histogram, and matching histograms is enough to pick the positive out of a batch. BYOL has no batch of candidates to pick from. The authors' explanation is that it is rewarded for keeping anything the target encodes, shortcut or not.

## The augmentations still define the representation
page: 10
quote: remains dependent on existing sets of augmentations that are specific to vision applications
tag: Caveat
topic: Augmentation

The [crops-only comparison](#less-sensitive-to-augmentation-not-free-of-it) favours BYOL clearly. In absolute terms it still loses 13 points with crops alone, so the augmentations remain what defines the representation, as in [SimCLR's core idea](simclr/#the-core-idea-in-one-line). The conclusion says as much, and carrying BYOL to other kinds of data means designing new augmentations.

That dependence is the opening for [masked autoencoders](mae/#almost-no-augmentation-needed), where the training signal comes from hiding part of the input and crops alone are enough.

## A slow target, but not a frozen one
page: 8
quote: There is a trade-off between updating the targets too often and updating them too slowly
tag: Result
topic: Target network

Table 5a sweeps the target decay rate $\tau$ at 300 epochs, from a fixed random network ($\tau = 1$) to a copy of the online network at every step ($\tau = 0$). Everything from 0.9 to 0.999 trains (68.4–72.5, best at 0.99); $\tau = 0$ gives 0.3%.

Put this next to [MoCo's momentum ablation](moco/#momentum-ablation-slow-is-essential). The shape is the same: a broad plateau of slow updates, and failure at $\tau = 0$.

## Why a jumpy target fails here
page: 8
quote: makes the training stable but prevents iterative improvement
tag: Result
topic: Target network

The reasons for [the slow-target result](#a-slow-target-but-not-a-frozen-one) differ from MoCo's. In MoCo a fast key encoder makes the queue inconsistent. Here there is no queue. The paper's account is that a jumpy target is one the predictor cannot keep up with, which is the assumption behind [the variance argument](#collapse-is-the-worst-point-for-the-online-network).

The $\tau = 1$ row is [the experiment that motivated the method](#the-observation-that-started-it): a target that never improves is stable and caps the result at 18.8%.

## Predictor and target network are both needed
page: 9
quote: The only variant that performs well without negative examples (i.e., with β = 0) is BYOL
tag: Result
topic: Ablations

Table 5b writes SimCLR and BYOL as two corners of one family: a weight $\beta$ on the negative term (1 for SimCLR, 0 for BYOL), with or without a predictor, with or without a target network.

- **With negatives, every variant trains** (69–71%). Negatives are a sufficient defence against collapse, whatever else is attached.
- **Without them, both additions are required.** Either one alone gives chance accuracy (0.2–0.3%); with both, it is BYOL at 72.5.

## Negatives don't help BYOL; a target network helps SimCLR
page: 9
quote: Simply adding a target network to SimCLR already improves performance
tag: Result
topic: Ablations

More from [Table 5b](#predictor-and-target-network-are-both-needed):

- **Negatives do not help BYOL.** Added back untuned they cost 1.6 points (70.9). With a retuned temperature they match it (72.7% in Table 18, page 27) and do not beat it.
- **A target network helps SimCLR too**, with the number of negatives unchanged: 69.4 → 70.7. The text calls this +1.6, though these two rows differ by 1.3.

One detail of the setup matters for the next note. "No target network" here means the second branch is the online network itself, *with gradients flowing through it*. The case of the same weights with the gradient stopped is only in the appendix.

## The moving average turns out to be optional
page: 10
quote: we can remove the target network without collapse by making the predictor near-optimal
tag: Result
topic: Collapse

[The paper's argument](#collapse-is-the-worst-point-for-the-online-network) gives the moving average one job: keep the predictor close to optimal. If so, another way of keeping it optimal should also work. Version 3 of the paper tests this with the target set to a plain copy of the online network, gradient stopped, at 300 epochs.

With nothing else changed that gives 5.5%. Multiplying the predictor's learning rate by 10 brings it to 66.6% (Table 21, page 31), and solving a linear predictor in closed form on each batch to 52.5%. Table 5a lists 0.3% for what reads as the same setting as the 5.5% run; it fails either way.

## What dropping the moving average changes
page: 31
quote: The predictor learning rate needs to be higher than the projector learning rate
tag: Result
topic: Collapse

Raising the projector's learning rate as well undoes [the effect](#the-moving-average-turns-out-to-be-optional) (Table 22), so it is specifically the predictor that must run ahead.

- The moving average is **not what prevents collapse**. A fast predictor does it too. Against BYOL's 72.5, the average is worth about 6 points of accuracy.
- It qualifies the main-text ablations, where removing the target network looks fatal. Table 5b's version also lets gradients into the second branch, and Table 5a's keeps the predictor at the default learning rate.
- The 5.5% row is BYOL with only a stop-gradient left. [SimSiam](simsiam/), written at the same time, is that configuration made to work: 68.1% at 100 epochs, with a different optimizer, different head normalization and a constant predictor learning rate.
