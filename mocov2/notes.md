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

![A diagram, not a simulation. MoCo's pipeline with SimCLR's two recipe changes dropped in: Gaussian blur joins the augmentations and an MLP head replaces the linear one. The mechanism stays as it was. The key branch, a momentum copy of the encoder and head that fills the queue, is drawn only as the queue.](anim/recipe.webm)

## A queue makes the big batch unnecessary
page: 1
quote: MoCo decouples the batch size from the number of negatives
tag: Core idea
topic: Design

That leaves SimCLR's third change, the batch. SimCLR needs it large only because the batch *is* its supply of negatives. MoCo already has 65,536 of them at batch 256, so the big batch has nothing to add.

## The head only pays off after retuning the temperature
page: 2
quote: switching to the optimal value for MLP (0.2), the accuracy increases to 66.2%
tag: Result
topic: Architecture

MoCo v1 ended in a single linear layer to 128 dimensions. v2 adds a 2048-unit ReLU hidden layer before it, as SimCLR does, and discards the head after pretraining. The small table beside the quote sweeps the temperature $\tau$ for both heads. Two things to read off it:

- At MoCo's default $\tau = 0.07$ the MLP head is worth 2.3 points (62.9 vs 60.6). At $\tau = 0.2$ it reaches 66.2, 5.6 above the linear baseline. More than half of the gain needs the retuned [temperature](simclr/#nt-xent-is-just-softmax-cross-entropy).
- The two rows peak in different places. With a linear head, raising $\tau$ past 0.1 only hurts: 59.0 at $\tau = 0.2$, 56.4 at 0.5. A hyperparameter tuned for one head is wrong for the other.

## The temperature is tuned on the reported number
page: 2
quote: we search for an optimal
tag: Caveat
topic: Architecture

The paper does not say why the MLP head prefers a softer softmax.

Note also that $\tau$ is chosen by ImageNet validation accuracy, the same number that is then reported. That was common practice in these papers, and the 0.5-point differences between neighbouring columns of the [temperature sweep](#the-head-only-pays-off-after-retuning-the-temperature) should be read with it in mind.

## Blur adds 2.8 points alone, 1.1 on top of the head
page: 2
quote: The extra augmentation alone (i.e., no MLP) improves the MoCo baseline on ImageNet by 2.8%
tag: Result
topic: Augmentation

MoCo v1 already used random crops, color jitter, grayscale and flips. The only addition is SimCLR's Gaussian blur. SimCLR's stronger color distortion was tried and had "diminishing gains", so "aug+" in the tables means blur.

In Table 1, blur takes the linear-head baseline from 60.6 to 63.4, the MLP head takes it to 66.2, and both together reach 67.3. The gains do not add up: $5.6 + 2.8 = 8.4$ points if they were independent, 6.7 measured. So "orthogonal" in this paper means *orthogonal to the mechanism*. The head and the augmentation overlap with each other.

Switching to SimCLR's cosine learning-rate schedule adds another 0.2 (67.5), too little to read much into from one run.

## Ten points on ImageNet, one and a half on detection
page: 2
quote: in contrast to the big leap on ImageNet, the detection gains are smaller
tag: Caveat
topic: Evaluation

MoCo v1's main argument was [transfer to detection](moco/#the-real-headline-transfer), so Table 1 reports both yardsticks. They move very differently.

- The whole recipe moves the linear probe by **10.5** points (60.6 to 71.1) and detection AP by **1.5** (55.9 to 57.4).
- Blur alone beats the MLP alone on detection (56.8 vs. 56.4) while trailing it by 2.8 on ImageNet. The authors draw the conclusion themselves: linear accuracy "is not monotonically related to transfer performance in detection".
- Training four times longer buys 3.6 points of linear accuracy and 0.4 AP.

## Most of v2's gain is linear separability
page: 2
quote: This indicates that linear classification accuracy is not monotonically related
tag: Caveat
topic: Evaluation

One way to read [the two yardsticks](#ten-points-on-imagenet-one-and-a-half-on-detection): MoCo v1's features were already good where fine-tuning can reshape them, and most of what v2 fixes is how linearly separable the ImageNet classes are in the frozen features.

The paper measures the mismatch and does not explain it. It is the [linear probe vs. fine-tuning](simclr/#what-linear-evaluation-measures) gap again, here inside one method.

## Behind supervised on the probe, ahead on detection
page: 1
quote: shows that unsupervised pre-training can surpass its ImageNet-supervised counterpart
tag: Result
topic: Evaluation

Table 1's supervised row (page 2) says where things stood: the 800-epoch MoCo v2 is 5.4 points behind supervised pretraining on the probe with the same ResNet-50 (71.1 vs 76.5), and 3.9 AP ahead of it on detection (57.4 vs 53.5).

## Passing SimCLR at batch 256
page: 2
quote: this is 5.6% higher than SimCLR under the same epochs and batch size
tag: Result
topic: Comparison

What Table 2 leaves out is how many negatives each row gets per positive. Counting them, $2(N-1)$ for SimCLR at batch $N$ and the queue length for MoCo: SimCLR has 510 at batch 256, 8,190 at 4096 and 16,382 at 8192, while MoCo v2 has 65,536 at batch 256.

The quoted 5.6-point gap (67.5 vs 61.9) compares 510 negatives with 65,536, so it mostly restates that [a queue decouples negatives from batch size](moco/#the-queue). The informative rows are the other two. Against SimCLR's *best* batch, MoCo v2 is ahead by 0.9 at 200 epochs (67.5 vs 66.6 at batch 8192) and by 1.8 with fewer epochs at the long schedule (71.1 at 800 epochs vs 69.3 at 1000).

## The SimCLR rows were not rerun
page: 2
quote: SimCLR ablations are from Fig. 9 in
tag: Caveat
topic: Comparison

[The comparison with SimCLR](#passing-simclr-at-batch-256) is less controlled than the ablation table:

- The SimCLR rows are SimCLR's published numbers, with its own optimizer (LARS), temperature and stronger color distortion. Nothing was rerun.
- "Epoch" does not cost the same in both. SimCLR's loss uses both views of each image as anchors. MoCo v2 computes one query per image. The later [SimSiam paper](simsiam/#the-reproductions-are-generous-to-the-competition) symmetrizes MoCo v2's loss and gets 69.9% at 200 epochs instead of 67.5%.

The second point works against MoCo v2 if anything, so the conclusion stands: with the same recipe, the queue matches a huge batch.

## What "accessible" costs
page: 2
quote: it back-propagates to both q and k encoders, while MoCo back-propagates to the q encoder only
tag: Result
topic: Compute

Table 3 puts numbers on the practical argument, on 8 V100 GPUs with 16 GB each. At equal batch, 256, the end-to-end variant is still about 50% heavier in memory (7.4 GB per GPU against MoCo's 5.0) and 23% slower (65 h against 53 h for 200 epochs), for the reason in the quote: the key encoder in MoCo runs forward only. At SimCLR's batch of 4096 it would need 93 GB per GPU and was not run.

The "end-to-end" rows are the authors' PyTorch reimplementation, standing in for SimCLR's TPU code, and the 93 GB figure is an extrapolation.

## Nine days on eight GPUs
page: 2
quote: state-of-the-art results can be made more accessible
tag: Context
topic: Compute

"Accessible" is relative. By [Table 3's](#what-accessible-costs) rate of 53 h per 200 epochs, the 800-epoch run behind 71.1% takes about 212 hours, close to nine days on eight GPUs.

That is within reach of a university lab, which SimCLR's 32–128 TPU cores were not, and one 8-GPU machine became the budget that [SimSiam](simsiam/) and other later papers from this group assume.
