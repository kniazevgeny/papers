Notes for CAPSIF2 / PiCAP (Canner, Schnaar and Gray, PNAS 2026). Format is described at the top of lib.js;
run `node tools/check.mjs capsif2` after editing to check tags, anchors, and links.

## Building on the architecture that lost
page: 2
quote: CAPSIF:V slightly outperformed CAPSIF:G
tag: Context
topic: Lineage

[In the 2023 paper](capsif/) the voxel U-Net beat the equivariant graph network on every metric. This follow-up builds on the graph model anyway.

The reason is given plainly on the next page: the EGNN "is scalable to proteins of any size, while CAPSIF:V is limited by the size of the underlying convolutional voxels". A 3D grid has to be big enough for the largest input and is paid for in memory either way; a graph just has more nodes. Once the dataset grows from ~800 structures to thousands, and once whole multi-chain structures are included rather than single chains, the voxel model's ceiling becomes the binding constraint rather than its accuracy advantage.

Table 2 shows what that ceiling costs: on the new, larger DR test set CAPSIF:V scores 0.226 Dice against CAPSIF2's 0.573, a collapse compared with its 0.608 on the old TS-90 set. The paper does not isolate the cause, so read it as "the voxel model does not transfer to this evaluation" rather than as a measured statement about voxels versus graphs.

## Two questions, two models
page: 1
quote: PiCAP achieves 90% balanced accuracy on protein-level predictions
tag: Core idea
topic: Framing

The paper ships two networks on one backbone, answering different questions:

- **CAPSIF2** — *where* on this protein does a carbohydrate bind? One label per residue, the same task as CAPSIF.
- **PiCAP** — *does* this protein bind carbohydrates at all? One label per protein.

The second is the new capability, and it is what makes the proteome-scale claims possible: you cannot screen 85,000 proteins by asking a site predictor where the site is, because a site predictor always answers somewhere. [That exact gap was flagged in the CAPSIF notes](capsif/#what-counts-as-a-positive-label) — the first model's benchmark consisted only of known carbohydrate binders, so it could never establish specificity on proteins that do not bind sugar.

PiCAP is also what carries the headline that ~35–40% of proteins in six proteomes bind carbohydrates, against a prior estimate of under 5%. Hold the two parts of the paper apart when reading: CAPSIF2's claim is a modest benchmark improvement, PiCAP's is a large biological extrapolation.

## The dataset is the real contribution
page: 2
quote: NoCAP contains 30,429 structures, with 9,509 carbohydrate binding proteins and 21,339 putative nonbinders
tag: Method
topic: Data

CAPSIF had **808** structures. NoCAP has **30,429**, assembled from DIONYSUS, UniLectin, SAbDab antibodies, PDB-Bind small-molecule complexes, DNA-binding proteins, designed proteins and hand-picked families. The residue-level subset with an actual bound carbohydrate (DR) has ~6,263.

Two bookkeeping discrepancies to note rather than reconcile: the Results say 21,339 putative nonbinders, which does not add up with 9,509 binders to the stated 30,429 total, while Methods give 20,920 nonbinders, which does ($9{,}509 + 20{,}920 = 30{,}429$). Methods also say 6,262 structures have a bound carbohydrate where Results say 6,263. Use the Methods numbers, and treat the Results figures as a reporting slip of the same kind [the first CAPSIF paper had with its 521/512 split](capsif/#a-small-curated-dataset-with-a-narrow-scope).

Of the nonbinders, 17,191 are PDB-Bind entries with some *other* small molecule bound, leaving 3,729 with nothing bound. That composition matters: the model is largely being taught to tell carbohydrates apart from other ligands, which is a more useful discrimination than carbohydrate versus empty surface — and also an easier one to assemble than true negatives.

## You cannot prove a protein never binds sugar
page: 8
quote: it is not possible to prove that a protein does not bind to a carbohydrate of any kind
tag: Caveat
topic: Labels

This is the sentence the whole paper rests on, and the authors put it in the open. There is no experimental dataset of carbohydrate **nonbinders**, so one was constructed from biophysical intuition: transcription factors, cytoskeletal components, ribosomal proteins, flippases, ion transporters, fatty acyl synthases, DNA-binding proteins, plus small-molecule binders from PDB-Bind.

The consequences run in both directions and neither is small:

- The negative class is **assumed, not observed**. The authors expect it is "likely mildly contaminated" with real carbohydrate binders. Any such protein that PiCAP correctly identifies is scored as an error, so the reported accuracy is a measurement against intuition, not against ground truth.
- The 90% balanced accuracy therefore quantifies agreement with the curator's biophysical reasoning. When PiCAP later predicts that 35% of a proteome binds carbohydrates — far above every prior estimate — the natural question is whether the model learned biology or learned the curation rule, and this evaluation design cannot separate those.

A smaller item in the same table: the footnote to Table 3 defines $\text{TPR} = TP/(TP+FP)$ and $\text{TNR} = TN/(TN+FN)$. Those are the standard formulas for precision and negative predictive value; true/false positive *rates* are normally taken over actual positives and negatives. Which of the two was computed changes how the 96.3% and 82.8% should be read.

## Labels, chains and the clustering threshold
page: 9
quote: within 4.2 Å of a noncovalently bound carbohydrate
tag: Method
topic: Data

The positive label is unchanged from CAPSIF: a residue counts as binding if any heavy atom comes within **4.2 Å** of a carbohydrate heavy atom. So everything in [the earlier note on what that label is](capsif/#what-counts-as-a-positive-label) still applies — it is a geometric contact in an observed structure, not affinity, and not a statement about carbohydrate preference.

Two things did change, and they pull in opposite directions:

**Better.** Structures are preprocessed with **all chains** present, not single chains. The earlier dataset's single-chain construction could not represent interfaces that need more than one chain; this one can.

**Weaker, in one specific respect.** Redundancy is handled by clustering sequences with MMseqs at **60% identity** and splitting the clusters 80/5/15 (24,576 / 1,473 / 4,380 structures). CAPSIF had removed structures above **30%** identity. Clustering at 60% permits more sequence similarity to persist across the train/test boundary than a 30% filter would, so the headline Dice is measured under a more permissive homology regime on a much larger and more varied dataset. Those two differences are not separable from the reported numbers, and [the domain-homology caveat from the first paper](capsif/#low-sequence-identity-is-not-a-family-held-out-test) is untouched by either.

## Pretrain on all ligands, then fine-tune on sugars
page: 9
quote: We trained both models using two cycles
tag: Method
topic: Training

The training schedule is the quiet reason the small dataset problem becomes tractable:

1. **Cycle one** trains the CAPSIF2 base network to predict *any* small-molecule binding residue — using the 17,191 PDB-Bind structures that were otherwise only serving as negatives. Learning rate $2\times10^{-6}$, Adam, batch size 1, loss $L = 1-d$ with $d$ the Dice coefficient, up to 1,000 epochs with early stopping after 35.
2. **Cycle two** fine-tunes on carbohydrate-specific data only, at a learning rate ten times larger.

This is transfer learning with a deliberately chosen pretext task: "is this residue part of *a* ligand pocket?" is a question with abundant labels, and it shares most of its structure with the question actually wanted. PiCAP starts from CAPSIF2's cycle-one weights and randomizes only its own pooling head.

Two details worth carrying away. Each epoch samples one protein per sequence cluster, so large families cannot dominate the gradient. And an AF2-predicted structure is substituted for the crystal structure 60% of the time — deliberate noise injection, continuing the robustness question [the first paper tested with AF2 inputs](capsif/#predicted-structures-similar-dice-more-missing-predictions). The loss is still Dice, for [the same class-imbalance reason as before](capsif/#dice-avoids-the-easy-majority-class-answer): ~95% of residues are negative.

## The architecture: a plain EGNN stack with a good edge featurization
page: 9
quote: CAPSIF2 contains 1,600,387 parameters
tag: Method
topic: Architecture

CAPSIF2 is **12 residual equivariant graph convolutional layers** at embedding dimension 128, a fixed neighbourhood of the **16 nearest residues**, and a two-layer dense decoder emitting a per-residue binding probability. Nodes are residues positioned at $C\beta$ ($C\alpha$ for glycine) and carry a 1,280-dimensional ESM2 sequence embedding. Edge attributes are a radial basis function of distance plus relative orientation and direction, following Ingraham et al.

That is [the EGNN layer](egnn/#coordinates-move-along-the-lines-between-nodes) almost verbatim, used in its [invariant mode](egnn/#on-invariant-tasks-egnn-is-a-gnn-that-eats-distances): the output is a per-residue label on a fixed structure, so nothing needs to move. The equivariant construction is there to let 3D geometry into the model without picking a coordinate frame — and the 16-nearest-neighbour window is the [fix for EGNN's fully connected default](egnn/#no-adjacency-matrix-infer-one), which would be $O(M^2)$ on a protein.

PiCAP shares the stack but **grows its receptive field with depth** — 10 nearest neighbours in layers 1–3, then 20, then 40, then 60 — before an adaptive pool squeezes any protein to a fixed length of 150 and two convolutions plus three dense layers produce one number. 1,798,895 parameters. Compare the scale across the family: CAPSIF:G 236K, CAPSIF2 1.6M, PeSTo-Carbs 1.1M, CAPSIF:V 102M.

## "Outcompetes all previous models" depends on the test set
page: 3
quote: PesTo-Carbs outcompetes our model on this test set
tag: Caveat
topic: Evaluation

The section heading says CAPSIF2 outcompetes all previous models. Table 2 says it depends which test set you read: the ranking flips between its two halves.

On **TS-90** — a 90-protein subset of the original CAPSIF test set, and the set PeSTo-Carbs was built against — PeSTo-Carbs wins on both metrics (0.638 Dice against CAPSIF2's 0.616), and CAPSIF:V is within 0.01 Dice of CAPSIF2 while leading it on MCC (0.622 vs 0.607). On the larger, more sequence-diverse **DR** set, CAPSIF2 leads by 0.08 Dice (0.573 vs 0.493), and CAPSIF:V falls to 0.226.

The defensible claim is the one the Discussion actually makes: CAPSIF2 "excels the most at a larger dataset containing ~1k structures with substantially larger sequence variability". The abstract's "outperforming previous models" and the section heading are stronger than the table. Also note that DR is this paper's own dataset, constructed here and split here, while TS-90 is the externally established benchmark — so the win is on home ground and the loss is on away ground. That does not make the DR result uninformative; it makes it a claim about breadth rather than a leaderboard victory.

For what aggregate Dice on either set cannot catch, see [the same lab's later docking evaluation](protein-sugar-eval/#picap-then-capsif2-then-af3-the-pipeline-tried-once): on the receptor FZD1 it reports CAPSIF2 placing the carbohydrate pocket on the intracellular side, against AF3, CAPSIF:V and the experimental pull-downs.

## Averages hide a bimodal outcome
page: 3
quote: CAPSIF2 performs greater than 0.15 Dice better than PesTo-Carbs on 40% of targets
tag: Result
topic: Evaluation

The per-target comparison is more informative than the means. CAPSIF2 beats PeSTo-Carbs by more than 0.15 Dice on **40%** of targets; PeSTo-Carbs beats CAPSIF2 by that margin on **15%**. So on a majority of proteins the two models differ substantially, in both directions — the 0.08 gap in mean Dice is the residue of a wide, two-sided spread, not a uniform small edge.

Practically, that argues for running both and comparing, which is how the authors frame it in the Discussion when they suggest either model as a hypothesis generator for docking. It also means a single average Dice is a poor summary statistic for choosing a predictor for one protein of interest.

Figure 1C is honest about a shared failure: on *E. coli* poly-β-1,6-N-acetyl-D-glucosamine N-deacetylase both models confidently label a prominent central pocket that is *not* where the oligosaccharide sits — it binds proximal to it. Both models are drawn to the most pocket-like geometry, which is exactly the prior you would expect them to have learned, and exactly the one a surrogate small-molecule site predictor would have.

## The authors' own verdict: it's the data, not the architecture
page: 7
quote: We believe that the differences in performance are primarily not attributable to the architectures themselves, but rather the datasets
tag: Caveat
topic: Architecture

Worth quoting at a reader who wants to conclude "equivariant graphs beat voxels" or "atom-level attention beats residue-level message passing". All the compared models land in an MCC band of roughly 0.55–0.63, and the authors attribute the differences to **stochastic training and dataset composition** rather than to architecture.

This is the same conclusion [the first paper's architecture comparison could not escape](capsif/#why-the-voxel-win-does-not-settle-the-architecture-question), now stated by the authors themselves across four models and two test sets. It also matches what the EGNN paper's own results suggest about [the limits of what a symmetry prior buys](egnn/#what-equivariance-does-not-buy).

Their diagnosis of the real bottleneck is specific and does not involve architectures at all: structural protein–carbohydrate datasets are capped by what the PDB contains, and the PDB only contains interactions strong and stable enough to crystallize, whereas physiological carbohydrate recognition often works through avidity and enzymatic turnover instead of tight single-site affinity. The proposed fix is better and more carefully curated data, not a better network.

## Where PiCAP breaks, and why it is interesting
page: 3
quote: PiCAP achieves poor accuracy on computationally designed nonbinder proteins
tag: Caveat
topic: Generalization

The subset breakdown in Table 3 is the most informative part of the PiCAP evaluation, because the failures are structured rather than random. Against 0.896 balanced accuracy on all of NoCAP, and 0.84–0.90 on the held-out families and designed lysozymes, two rows drop: Rosetta-designed nonbinders (0.608, 186 proteins) and antibodies (0.562 balanced, 50 proteins).

The two weak rows share a property: both are proteins whose binding site differs from their evolutionary background — designed pockets grafted into natural scaffolds, and antibodies whose specificity lives in hypervariable loops. PiCAP's input is an ESM2 embedding, which encodes evolutionary sequence context, so a locally engineered or hypermutated site is plausibly washed out by the conserved remainder. On antibodies, 33% TPR at 79% TNR is near-useless discrimination.

Two further limits on the designed-nonbinder row: those proteins were labelled nonbinding by positive Rosetta binding-energy scores and were **never expressed or tested**, so 60.8% is agreement with a computational label, not with an experiment. And the ribosome row is 7 proteins — it is a sanity check, not a measurement.

## The proteome numbers
page: 6
quote: predicts 7,029 (35%) proteins as carbohydrate binders
tag: Result
topic: Proteomics

Run across AF2 reference proteomes, keeping only residues with pLDDT above 70, PiCAP calls 35–39% of every proteome a carbohydrate binder: 39% of *E. coli* K12, 38% of mouse, and 7,029 of 20,067 human proteins (35%).

For scale: LectomeXplore identifies 230 human lectins (1.1%), CAZY 349 (1.7%), and the ganglioside pull-down experiments 873 (4.2%). This prediction is roughly 8–30× larger than any of those.

The internal consistency checks are the part that makes the number worth taking seriously. By compartment, the predicted binders concentrate exactly where glycobiology says they should: 75% of extracellular and cell-surface proteins, 50% of ER/Golgi, against 85–97% *non*-binding in nucleus and cytoplasm. Against GO annotations, 94% of known carbohydrate-binding proteins are called binders and 91.5% of DNA/RNA-binding proteins are called nonbinders. Cofactor usage separates sensibly too (58% of calcium-binding proteins, 22% of zinc-binding). The sharpest check is *C. elegans* at a 0.9 probability cutoff: 97% of C-type lectins, 100% of galectins, 86% of glycosyltransferases — and 3% of ribonucleoproteins. Agreement with LectomeXplore on proteins it does call lectins is 225/225 in mouse and 229/230 in human, though that tests only the positive direction.

## What the 35% is, and is not
page: 8
quote: Most predicted carbohydrate binding interactions, however, have limited to no experimental evidence
tag: Caveat
topic: Interpretation

The authors say it themselves, so take it literally. Three things constrain what the headline number means:

**"Carbohydrate" means what the training data contained.** From the Discussion: "No effort is made here to define or represent the breadth of carbohydrates" (p. 7). The datasets are nearly all pyranoses, dominated by around nine animal monosaccharides — in DIONYSUS, 57% glucose, 12% galactose, 9% mannose. Glucose metabolism and cell-surface glycan recognition are pooled into one positive class, which the paper flags as a one-size-fits-all approach that "cannot distinguish metabolic from cell surface carbohydrates". A protein called a binder is not thereby a lectin, nor assigned any particular sugar.

**A predicted contact is not a functional interaction.** Carbohydrate site affinities are typically micromolar with binding half-lives of seconds; biology recovers useful affinity through multivalency. The paper's own example: Siglec-8 has ~300 μM affinity at the site but 60 pM for its native multivalent ligand, and its optimal ligand is a rare di-sulfated trisaccharide nobody would guess. Predicting that a surface can accommodate a pyranose says little about whether that happens, with what, or to what effect.

**The disagreements are real.** Against the ganglioside pull-downs, PiCAP calls 60% of the 848 matched candidates binders — and also calls 28% of the putative *non*-binders binders. The defence offered is a correlation (more experiments identifying a protein → higher predicted probability) plus a four-protein case study in which one disagreement is attributed to likely experimental error. That is a plausible reading, not a resolution, and the four proteins were chosen after seeing the predictions. The authors call the proteome predictions "likely noisy" and invite refinement; the most defensible summary is that this bounds the scope of the problem rather than measuring it.
