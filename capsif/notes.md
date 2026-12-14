Notes for CAPSIF (Canner, Shanker and Gray, 2023). General ML framing and benchmark interpretation;
run `node tools/check.mjs capsif` after editing to check tags, anchors, and links.

## From image segmentation to residue classification
page: 2
quote: The two methods have different architectures, one using voxel convolutions and the other using graph convolutions.
tag: Context
topic: Background

Unlike [SimCLR](simclr/) and [MoCo](moco/), CAPSIF is **supervised prediction**, not representation learning from unlabeled examples. Given a protein structure, it assigns binding labels at residue level. The methodological question is how to represent an irregular 3D object: rasterize it into a volume and use image-style convolutions, or preserve it as a graph and pass messages between nearby residues.

The useful ML comparison is two geometric inductive biases on one small dataset. The paper does not establish a general winner between voxel networks and graph networks.

## "Residue" means amino acid, not residual
page: 2
quote: obtaining residue-level interaction knowledge
tag: Context
topic: Terminology

A **residue** is one amino acid inside a protein chain: when amino acids join, each loses a water molecule, and what remains is its residue. It has nothing to do with a statistical residual or a prediction error.

So "residue-level interaction knowledge" means knowing *which amino acids* touch the sugar. Experimentally that takes a solved structure or mutational scanning, which mutates residues one at a time to see which ones break binding. CAPSIF predicts it from structure instead: one binds/doesn't-bind label per residue, scored by Dice overlap with the true contact set (see [what counts as a positive label](#what-counts-as-a-positive-label)).

## A small, curated dataset with a narrow scope
page: 3
quote: 521 training structures, 125 validation structures, and 162 test structures
tag: Method
topic: Data

The dataset has **808 structures**, representing 16 carbohydrate monomer types; only **5.2% of residues** are labeled positive. It contains single-chain interactions with non-covalently bound carbohydrates. Resolution filtering and manual removal of apparent crystallization additives improve label relevance, but also make this a curated structural benchmark rather than a representative sample of all proteins.

Use the 521/125/162 split reported here and repeated in Methods. Page 4 instead says 512 training structures; that appears to be a reporting inconsistency, not evidence of a documented second split.

## What counts as a positive label?
page: 9
quote: any heavy atom within 4.2 Å of a carbohydrate-heavy atom
tag: Caveat
topic: Labels

The label is a **geometric contact in an observed structure**. It is not a measurement of affinity, binding strength, or a residue's causal importance. A residue outside an observed contact is treated as negative even though this benchmark cannot establish that it never participates in another interaction.

Both models pool carbohydrate types into one positive class. Good contact prediction therefore does not imply identification of a preferred carbohydrate or prediction of whether a previously uncharacterized protein binds carbohydrates at all.

## Low sequence identity is not a family-held-out test
page: 9
quote: only accounting for chain homology and not domain homology
tag: Caveat
topic: Generalization

The authors remove structures above 30% sequence identity, then split pseudo-randomly while balancing carbohydrate species across splits. This reduces obvious sequence redundancy, but the explicit domain-homology caveat matters: related domains or folds can remain across partitions.

Read the test scores as generalization within this curated collection. They do not establish performance on entirely unseen structural families, unseen carbohydrate types, or arbitrary proteins. A family- or domain-held-out benchmark would test a stronger claim; the paper does not report that experiment.

## Shared residue abstraction, different geometric biases
page: 3
quote: We chose a residue-level representation
tag: Core idea
topic: Representation

Both models compress each residue to a representative position and a small set of chemical and structural features. This abstraction deliberately discards atomistic detail, motivated by limited data and the hope of tolerating some conformational change.

**Voxel UNet:** place these features on a 3D grid, compress the volume, then decode spatial predictions with skip connections. It can reason over occupied space and empty pocket volume.

**Equivariant graph:** keep residues as nodes and communicate through spatial-neighbor edges. Geometry is represented without grid quantization, and equivariance constrains how internal geometric quantities change under spatial transformations. Equivariance is a symmetry prior, not a guarantee of higher predictive accuracy.

![The same made-up 2D pocket, seen both ways. CAPSIF:V places each residue, by its Cβ atom (Cα for glycine), in a 2 Å voxel of a 3D grid; CAPSIF:G links residues within 12 Å of each other. Sizes here are schematic.](anim/voxel-vs-graph.webm)

## Augmentation approximates a symmetry the graph builds in
page: 9
quote: CNNs are not rotation invariant
tag: Method
topic: Inductive bias

A conventional grid CNN can produce different answers after the same object is rotated relative to the grid. CAPSIF:V addresses this through random rotations during training. This connects to the [SimCLR augmentation lesson](simclr/#the-core-idea-in-one-line): training views communicate which transformations should preserve the answer, although CAPSIF uses supervised labels rather than a contrastive objective.

CAPSIF:G instead uses an equivariant architecture to encode geometric symmetry. These are different routes to handling orientation. This paper's aggregate scores do not isolate the contribution of rotation handling from capacity, features, or optimization.

![The same made-up pocket, turning. The grid stays axis-aligned, so different voxels fill; CAPSIF:V trains on random rotations to cope. The graph keeps its edges and distances, so an equivariant network's per-residue output (circled, also made up) turns with the input by construction: a symmetry prior, not a guarantee of accuracy.](anim/rotation.webm)

## Dice avoids the easy majority-class answer
page: 3
quote: chose the complement of the Dice similarity coefficient
tag: Math
topic: Loss

With 5.2% positives, predicting every residue negative would give roughly 94.8% residue accuracy across the dataset while finding no contacts. CAPSIF instead trains with $L=1-d$, where

$$
d=\frac{2TP}{2TP+FP+FN}.
$$

For binary predictions, Dice is the positive-class F1 score: it rewards overlap while penalizing both missed contacts and extra predictions. True negatives do not enter the formula. This avoids rewarding the majority-class shortcut, but does not make the result independent of class prevalence, annotation quality, or the choice of prediction threshold.

## The main test result, with precision and recall attached
page: 5
quote: Average metric for each method on the test set.
tag: Result
topic: Evaluation

Table 1 reports averages over the 162-structure test set. The voxel model improves mean Dice by **0.054** over the graph model (0.597 vs 0.543) and leads on both precision and recall. Its precision of 0.598 still leaves substantial false-positive prediction. These are reported averages: applying the F1 formula to the mean precision and mean recall need not reproduce mean Dice.

![Two made-up proteins. A predicts half of the true site and nothing else; B predicts the whole site and as many extra residues. Each scores Dice 0.67, so the mean Dice is 0.67. Mean precision and mean recall are both 0.75, and the F1 of those two means is 0.75: a different number.](anim/dice.webm)

MCC incorporates all four confusion-matrix counts; zero indicates no correlation and one perfect agreement. Kalasanty's MCC of −0.624 is strongly negative as reported; it should not be read as a generic near-chance result. Table 1 gives point estimates without uncertainty intervals, so it does not quantify the stability of the rankings.

## Coverage changes how to read the distance metric
page: 5
quote: only calculated for proteins that yield predictions
tag: Caveat
topic: Metrics

DCC is averaged only over proteins that get a prediction, so always read it together with coverage. A model that stays silent on its hard cases gets a better DCC for it.

DCC measures how close the predicted region's center is to the experimental region's center. It does not measure residue overlap: a region can have a plausible center while labeling the wrong residues.

Table 1 reports DCC of **4.48 Å for CAPSIF:V** and **5.85 Å for CAPSIF:G**, with prediction coverage of **94.4%** and **83.2%**, respectively. FTMap has 10.56 Å DCC at 100% coverage; Kalasanty has 14.62 Å at 90%.

## The Discussion misquotes the success rates
page: 8
quote: predicted region to the center of the experimentally determined region (DCC) within 4 Å
tag: Caveat
topic: Metrics

This paragraph pairs the success rates with the wrong criteria; use the Results on page 5 instead. There, CAPSIF:V succeeds on **62.7% at Dice > 0.6** and **56.5% at DCC < 4 Å**, and CAPSIF:G on 55.2% by Dice and **46.0%** by DCC.

Here the Discussion attaches 62.7% to the distance criterion, and the graph model's 55.2% to it too. Page 5 has its own slip: it says “less than 0.6 Dice” for the graph's 55.2%, conflicting with the stated success definition. Avoid treating these conflicting sentences as interchangeable evidence.

## Stronger baselines on this task, not a universal leaderboard
page: 8
quote: Although these datasets differ from ours
tag: Caveat
topic: Baselines

FTMap and Kalasanty are directly evaluated on the CAPSIF test set, but are **surrogate small-molecule site predictors**, whereas CAPSIF is trained specifically for this label space. The comparison supports a task-specific improvement; it does not isolate architecture from training distribution or establish superiority to carbohydrate-fine-tuned versions of those methods.

The older carbohydrate-specific methods are compared across different datasets: reported MCC is 0.45 for Tsai et al. on 108 proteins, 0.45 for SPOT-Struc on 14, and 0.27 for SPRINT-CBH on 158, versus 0.599 for CAPSIF:V on 162. These are useful historical context, not a controlled head-to-head ranking. Even in the direct comparison, FTMap beats CAPSIF:V by more than 0.15 Dice in 10.9% of cases.

## Why the voxel win does not settle the architecture question
page: 8
quote: CAPSIF:V has 102 M parameters, and CAPSIF:G has 236K parameters
tag: Caveat
topic: Architecture

The parameter counts differ by roughly **430 times**. The implementations also use different orientation encodings and different spatial processing. This is a comparison of complete models, not a capacity-matched ablation of voxels versus graphs.

The authors suggest that explicit empty-space representation helps the UNet recognize pocket geometry. That is a plausible hypothesis, not a demonstrated mechanism: the reported experiment does not separately vary access to empty space. The graph model's much smaller parameter count is likewise not, by itself, a measured comparison of runtime or memory use.

## The AF2 test: same proteins, predicted structures
page: 6
quote: We reconstructed the test protein structure dataset
tag: Method
topic: Robustness

This test asks whether CAPSIF:V still works without an experimental structure. Every test protein so far came from the **PDB**: an experimentally solved structure, crystallized *with the sugar bound* and the sugar then deleted. In real use you usually don't have that. You have a sequence and a structure **predicted by AlphaFold2 (AF2)**, with no sugar involved.

So the authors re-predicted each test protein with AF2 and ran CAPSIF:V on both versions. Same proteins, same true labels, only the input structure differs. These are paired inputs for the existing test proteins, not a new independent test population. The results are in [the next note](#predicted-structures-similar-dice-more-missing-predictions).

## Predicted structures: similar Dice, more missing predictions
page: 6
quote: Metrics for CAPSIF:Voxel inputting PDB or AF2 structures.
tag: Result
topic: Robustness

On AF2 structures, CAPSIF:V's mean Dice barely moves, but it more often predicts nothing at all. Mean Dice changes from **0.597 to 0.586**, and MCC from **0.599 to 0.598**. Those averages support some robustness to the tested structural changes.

The trade-off is visible in the other metrics: precision falls from **0.598 to 0.508**, recall rises from **0.647 to 0.744**, and coverage falls from **94.4% to 85.0%**. DCC improves from **4.48 to 3.76 Å**, but is conditional on producing a prediction. A lower conditional distance alongside more complete failures is not uniformly better performance.

Why the averages hide failures is [the next note](#small-backbone-errors-can-erase-the-pocket).

## Small backbone errors can erase the pocket
page: 7
quote: removed for some of the small backbone errors produced by AF2
tag: Caveat
topic: Robustness

On AF2 structures CAPSIF:V finds *no* binding site three times as often: on **15%** of them, against **5%** of PDB structures, "suggesting that the signal about sugar binding is removed for some of the small backbone errors produced by AF2."

In plainer words: the **backbone** is the protein's main chain, which sets its overall shape. AF2 usually gets it right to within about an ångström, but small shifts in the wrong place can flatten or close the pocket. CAPSIF:V reads pocket *shape* from the voxel grid, so with the pocket gone it predicts nothing at all, rather than a slightly worse site.

## Pairwise, the AF2 differences cut both ways
page: 7
quote: predicts a Dice coefficient of at least 0.15 units higher for PDB structures
tag: Result
topic: Robustness

The near-identical mean Dice hides large per-protein swings in both directions. Comparing each protein's two inputs, PDB beats AF2 by at least 0.15 Dice on **14.9%** of proteins, and AF2 beats PDB by that margin on **8.7%**. The rest are within 0.15.

So the similar means come from a mostly-similar majority plus failures on *both* sides that partly cancel.

## The pocket-error explanation is untested
page: 7
quote: in most of the test cases, AF2 captures the structures with angstrom level accuracy
tag: Caveat
topic: Robustness

The paper suggests why AF2 inputs fail but doesn't show it:

- The "backbone errors" explanation is the authors' hypothesis. The paper doesn't measure the pocket error in the failed cases.
- The PDB inputs have an advantage built in: they were solved with the sugar present, so the pocket is already in its bound shape. An AF2 model has no sugar, so it may show the unbound shape. *(My inference; the paper doesn't separate this from AF2 error.)*
- AF2's own confidence score (pLDDT) doesn't predict which proteins fail ([see the confidence note](#confidence-is-not-an-established-failure-detector)), so you can't screen the failures out in advance.

## Confidence is not an established failure detector
page: 8
quote: may exist in the AF2 training set
tag: Caveat
topic: Generalization

The authors explicitly acknowledge that the proteins used to test predicted structures may have been present in the structure predictor's training data. That limits the claim of transfer to previously unseen proteins, even though CAPSIF itself was evaluated on its held-out split.

They also report that structure-prediction confidence (pLDDT) does not correlate with CAPSIF accuracy in this evaluation. High structural confidence is therefore not validated here as a reliable indicator of correct downstream residue labels.

Finally, the benchmark contains known carbohydrate-binding proteins. It does not establish specificity on proteins that do not bind carbohydrates, and its single-chain construction does not cover interfaces that require multiple chains. Keep those population and structural limits attached to the headline Dice score.