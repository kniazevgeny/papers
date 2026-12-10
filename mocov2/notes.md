Notes for MoCo v2 (Chen, Fan, Girshick, He, 2020). Format is described at the top of lib.js;
run `node tools/check.mjs mocov2` after editing.

## A two-page experiment, not a new method
page: 1
quote: we verify the effectiveness of two of SimCLR’s design improvements by implementing them in the MoCo framework
tag: Context
topic: Background

This note appeared in March 2020, less than a month after [SimCLR](simclr/) and four months after [MoCo](moco/). The same group that wrote MoCo asks one question: SimCLR scored 69.3% under the linear probe and MoCo 60.6%. Is that gap about how the negatives are obtained, or about everything else SimCLR changed at the same time?

The answer is "everything else". Two of SimCLR's three changes are copied into MoCo, the third (a 4k–8k batch) is left out, and the result passes SimCLR on one 8-GPU machine.

Nothing here is new, and the authors say so. Its value is the control: one codebase, one variable at a time.

## The recipe and the mechanism are separate things
page: 1
quote: are orthogonal to the frameworks of MoCo and SimCLR
tag: Core idea
topic: Design

A contrastive method makes two kinds of choices.

- **Mechanism: where the negatives come from.** In-batch, as in [SimCLR](simclr/#negatives-come-for-free-from-the-batch), or from [MoCo's queue](moco/#the-queue) filled by a [momentum encoder](moco/#the-momentum-encoder). Figure 1 on this page draws the two side by side.
- **Recipe: what the loss is applied to.** Which augmentations produce the two views, and what sits between the backbone and the loss.

SimCLR changed the recipe and scaled up the batch in one paper. The claim here is that the two don't interact: the [MLP head](simclr/#why-throw-away-the-projection-head) and the [stronger augmentation](simclr/#crop-color-is-the-crucial-pair) are about the recipe, and work the same on top of a queue.

That leaves the batch. SimCLR needs it large only because the batch *is* its supply of negatives. MoCo already has 65,536 of them at batch 256, so that third change has nothing to add.

## The head only pays off after retuning the temperature
page: 2
quote: switching to the optimal value for MLP (0.2), the accuracy increases to 66.2%
tag: Result
topic: Architecture

MoCo v1 ended in a single linear layer to 128 dimensions. v2 puts a 2048-unit hidden layer with ReLU in front of it, as SimCLR does, and discards the whole head after pretraining.

| $\tau$ | 0.07 | 0.1 | 0.2 | 0.3 | 0.4 | 0.5 |
|---|---:|---:|---:|---:|---:|---:|
| linear head | 60.6 | 60.7 | 59.0 | 58.2 | 57.2 | 56.4 |
| MLP head | 62.9 | 64.9 | **66.2** | 65.7 | 65.0 | 64.3 |

Two things to read off the table:

- At MoCo's default $\tau = 0.07$ the MLP head is worth 2.3 points. At $\tau = 0.2$ it is worth 5.6. More than half of the gain needs the retuned [temperature](simclr/#nt-xent-is-just-softmax-cross-entropy).
- The two rows peak in different places. With a linear head, raising $\tau$ only hurts. A hyperparameter tuned for one head is wrong for the other.

The paper does not say why the MLP head prefers a softer softmax. Note also that $\tau$ is chosen by ImageNet validation accuracy, the same number that is then reported. That was common practice in these papers, and the 0.5-point differences between neighbouring columns should be read with it in mind.

## Blur adds 2.8 points alone, 1.1 on top of the head
page: 2
quote: The extra augmentation alone (i.e., no MLP) improves the MoCo baseline on ImageNet by 2.8%
tag: Result
topic: Augmentation

MoCo v1 already used random crops, color jitter, grayscale and flips. The only addition is SimCLR's Gaussian blur. SimCLR's stronger color distortion was tried and had "diminishing gains", so "aug+" in the tables means blur.

| | linear head | MLP head |
|---|---:|---:|
| v1 augmentation | 60.6 | 66.2 |
| + blur | 63.4 | 67.3 |

The gains do not add up: $5.6 + 2.8 = 8.4$ points if they were independent, 6.7 measured. So "orthogonal" in this paper means *orthogonal to the mechanism*. The head and the augmentation overlap with each other.

Switching to SimCLR's cosine learning-rate schedule adds another 0.2 (67.5), too little to read much into from one run.

## Ten points on ImageNet, one and a half on detection
page: 2
quote: in contrast to the big leap on ImageNet, the detection gains are smaller
tag: Caveat
topic: Evaluation

MoCo v1's main argument was [transfer to detection](moco/#the-real-headline-transfer), so Table 1 reports both yardsticks. They move very differently.

| | ImageNet linear | VOC detection AP |
|---|---:|---:|
| supervised | 76.5 | 53.5 |
| MoCo v1, 200 ep | 60.6 | 55.9 |
| + MLP | 66.2 | 56.4 |
| + blur (no MLP) | 63.4 | 56.8 |
| + both, cosine, 200 ep | 67.5 | 57.0 |
| same, 800 ep | 71.1 | 57.4 |

- The whole recipe moves the linear probe by **10.5** points and detection AP by **1.5**.
- Blur alone beats the MLP alone on detection (56.8 vs. 56.4) while trailing it by 2.8 on ImageNet. The authors draw the conclusion themselves: linear accuracy "is not monotonically related to transfer performance in detection".
- Training four times longer buys 3.6 points of linear accuracy and 0.4 AP.

One way to read this: MoCo v1's features were already good where fine-tuning can reshape them, and most of what v2 fixes is how linearly separable the ImageNet classes are in the frozen features. The paper measures the mismatch and does not explain it. It is the [linear probe vs. fine-tuning](simclr/#what-linear-evaluation-measures) gap again, here inside one method.

Both columns also say where things stood: 5.4 points behind supervised on the probe with the same ResNet-50, 3.9 AP ahead of it on detection.

## Passing SimCLR at batch 256
page: 2
quote: this is 5.6% higher than SimCLR under the same epochs and batch size
tag: Result
topic: Comparison

| | epochs | batch | negatives per positive | top-1 |
|---|---:|---:|---:|---:|
| SimCLR | 200 | 256 | 510 | 61.9 |
| SimCLR | 200 | 8192 | 16,382 | 66.6 |
| **MoCo v2** | 200 | 256 | 65,536 | **67.5** |
| SimCLR | 1000 | 4096 | 8,190 | 69.3 |
| **MoCo v2** | 800 | 256 | 65,536 | **71.1** |

The negatives column is mine: $2(N-1)$ for SimCLR, the queue length for MoCo.

The quoted 5.6-point gap compares 510 negatives with 65,536, so it mostly restates that [a queue decouples negatives from batch size](moco/#the-queue). The informative rows are the other two. Against SimCLR's *best* batch, MoCo v2 is ahead by 0.9 at 200 epochs and by 1.8 with fewer epochs at the long schedule.

How controlled is it? Less than the ablation table:

- The SimCLR rows are SimCLR's published numbers, with its own optimizer (LARS), temperature and stronger color distortion. Nothing was rerun.
- "Epoch" does not cost the same in both. SimCLR's loss uses both views of each image as anchors. MoCo v2 computes one query per image. The later [SimSiam paper](simsiam/#the-comparison-table-is-a-reproduction) symmetrizes MoCo v2's loss and gets 69.9% at 200 epochs instead of 67.5%.

The second point works against MoCo v2 if anything, so the conclusion stands: with the same recipe, the queue matches a huge batch.

## What "accessible" costs
page: 2
quote: it back-propagates to both q and k encoders, while MoCo back-propagates to the q encoder only
tag: Result
topic: Compute

Table 3 puts numbers on the practical argument, on 8 V100 GPUs with 16 GB each:

| | batch | memory per GPU | time, 200 epochs |
|---|---:|---:|---:|
| MoCo | 256 | 5.0 GB | 53 h |
| end-to-end | 256 | 7.4 GB | 65 h |
| end-to-end | 4096 | 93.0 GB (estimated) | not run |

At equal batch the end-to-end variant is still about 50% heavier in memory and 23% slower, for the reason in the quote: the key encoder in MoCo runs forward only.

The "end-to-end" rows are the authors' PyTorch reimplementation, standing in for SimCLR's TPU code, and the 93 GB figure is an extrapolation.

"Accessible" is relative. By the table's own rate, the 800-epoch run behind 71.1% takes about 212 hours, close to nine days on eight GPUs. That is within reach of a university lab, which SimCLR's 32–128 TPU cores were not, and one 8-GPU machine became the budget that [SimSiam](simsiam/) and other later papers from this group assume.
