Notes for DeepGlycanSite (He, Zhao, Tian et al., Nature Communications 2024). Format is described at
the top of lib.js; run `node tools/check.mjs deepglycansite` after editing to check tags, anchors, and links.

## Why sugar sites are hard to see experimentally
page: 2
quote: the carbohydrate-binding residues of proteins cannot be clearly defined from a structural perspective
tag: Context
topic: Background

The motivation is a measurement problem, not a modelling one. The two workhorse techniques fail at opposite ends of the size range:

- **Small sugars** like glucose (under 200 Da) have too few atoms to localize confidently in a density map.
- **Long branched oligosaccharides** (over 1000 Da) are flexible, occupy many conformations at once, and smear into heterogeneity.

So even when a complex is solved, which residues "bind" is often unclear. That is the gap a predictor fills — and it also explains why the training labels for every paper in this set are geometric contacts in the subset of complexes that *did* crystallize cleanly, with all the selection that implies. The same bias is noted [in the CAPSIF2 discussion](capsif2/#the-bottleneck-is-what-the-pdb-can-hold): the PDB holds the interactions strong and stable enough to be captured, while much physiological glycan recognition is weak and multivalent.

## Generic pocket finders are solving a different problem
page: 2
quote: carbohydrate-binding sites vary substantially in their size and shape
tag: Context
topic: Baselines

Why not just use an established ligand-site predictor? Because they were tuned for drug-like small molecules, and the pruning heuristics inside them actively discard what carbohydrate sites look like.

The Discussion spells out the mechanism: pocket finders routinely drop candidate sites that are small or highly polar, on the reasoning that such sites are unlikely to host a small-molecule ligand. But **monosaccharide and disaccharide sites are mostly small and polar** — shallow, solvent-exposed patches held together by hydrogen-bond networks around a CH–π stack, not deep hydrophobic cavities. The tools are therefore mis-specified for this task by construction, which is the honest explanation for a good part of their measured gap here. It is the same argument [the CAPSIF notes made about FTMap and Kalasanty](capsif/#stronger-baselines-on-this-task-not-a-universal-leaderboard) as surrogate baselines.

## An EGNN with a transformer on top
page: 1
quote: Incorporating geometric and evolutionary features of proteins into a deep equivariant graph neural network with the transformer architecture
tag: Core idea
topic: Architecture

Three ingredients, and the paper's ablations say the first two both matter:

1. **An equivariant graph network** (ReceptorNet), built on ViSNet-style *vector–scalar interactive* updating units: a Scalar2Vec module updates per-node and per-edge vectors from scalar features, a Vec2Scalar module updates the scalars back from the vectors, with an equivariant gate between stages. Compared with [the bare EGNN layer](egnn/#coordinates-move-along-the-lines-between-nodes), the extra machinery is that **edge** features are updated too, not only node features — the stated difference from PeSTo.
2. **Evolutionary features**: a 1,280-dimensional ESM-2 embedding per residue, the same input [CAPSIF2 uses](capsif2/#the-architecture-a-plain-egnn-stack-with-a-good-edge-featurization).
3. **A transformer readout** that pools the output graph into a per-residue binding probability, with self-attention letting distant residues inform each other beyond the message-passing radius.

The ablation table reports that deleting the vector–scalar interaction *or* the evolutionary features each degrades performance markedly, so neither the geometry branch nor the sequence branch is carrying the model alone. Note what is absent: no coordinate update is needed, because the output is a per-residue label on a fixed structure — this is [an EGNN used in invariant mode](egnn/#on-invariant-tasks-egnn-is-a-gnn-that-eats-distances), as all three protein papers here are.

## The graph: residues, 8 Å edges, dihedrals
page: 9
quote: an edge connecting two neighboring residues within an 8-Å massive-atomic distance threshold
tag: Method
topic: Representation

Concretely: one node per residue, positioned at the residue's centre of mass; an edge wherever any two residues come within 8 Å of each other by closest-atom distance. Node features are residue type, the ESM-2 embedding, and intra-residue geometry (distances and nine dihedral angles). Edge features are connectivity plus inter-residue geometry — the relative distance and orientation of the neighbour pair.

Compare the three graph models on this one design axis, since it is where they differ most:

| Model | Nodes | Neighbourhood |
|---|---|---|
| CAPSIF:G / CAPSIF2 | residues ($C\beta$) | 16 nearest residues |
| PiCAP | residues ($C\beta$) | grows 10 → 60 with depth |
| DeepGlycanSite | residues (centre of mass) | all within 8 Å |

A distance cutoff and a $k$-nearest cutoff are not the same prior: $k$-nearest gives every residue the same degree regardless of local packing, while a radius makes buried residues high-degree and surface residues low-degree. For a task about surface pockets that is a real difference, and none of these papers ablates it. PeSTo-Carbs goes further still and keeps *atoms* as nodes, pooling to residues only near the output.

## The de-duplication rule is unusual, and deliberate
page: 3
quote: we only excluded any instance of the same site binding to the same carbohydrate for the training set
tag: Method
topic: Data

Most structural datasets de-duplicate by clustering sequences and keeping one representative — [CAPSIF2 clusters at 60% identity](capsif2/#clustering-at-60-identity-is-looser-than-capsif-s-30), the original CAPSIF filtered above 30%. This paper deliberately does the opposite inside the training set, removing only the exact repeat of *the same site binding the same carbohydrate*.

The reasoning is biological and worth taking seriously: carbohydrate specificity often turns on a few residue changes within a shared fold, and the same domain can bind different sugars. Clustering homologues away would delete precisely the comparisons that teach specificity. The result is ~8,100 proteins, more than 1,700 distinct carbohydrates, 12,507 training complexes.

Separation is pushed into the test sets instead, and it is done by **time as well as identity**: complexes from 2020 or earlier train, complexes released from 2021 with resolution better than 3 Å test. Then T145 excludes anything above 95% identity to training and is internally capped at 30% identity; T59 is the stricter cut at 25% homology; TM175 was additionally checked with Foldseek so no test site resembles a training site above 80%. A temporal split is a genuinely stronger design than a random one — it mimics the real use case of a newly solved structure — and it is the most rigorous evaluation setup among the papers in this set.

## What counts as a carbohydrate here is broader
page: 8
quote: only residues within 4-Å distance from carbohydrates are labeled as carbohydrate-binding sites
tag: Caveat
topic: Labels

Three definitional choices that make the numbers non-comparable with the CAPSIF line, even though the task sounds identical:

- **4 Å**, by closest-atom distance, against [CAPSIF's 4.2 Å](capsif/#what-counts-as-a-positive-label). A tighter shell means fewer positive residues per site, so Dice/MCC values are computed over a slightly different label set.
- **Glycosylated carbohydrates were removed** from the complexes. Covalently attached glycans are not the target; like CAPSIF, this is about noncovalent recognition.
- **Sugar nucleotides and glycolipids are in scope.** The site classes evaluated include nucleotide-binding sites, and the showcase prediction is for GDP-fucose. [CAPSIF2 flags exactly this difference](capsif2/#carbohydrate-means-what-the-training-data-contained), noting that DeepGlycanSite "focuses on binding to nucleotide structures as compared to carbohydrate-only polymers". Broader scope is a legitimate choice — GDP-sugars are central to glycosyltransferase biology — but a model scored partly on nucleotide pockets is being measured on an easier, better-represented class of site than a bare monosaccharide patch.

So "state of the art on carbohydrate-binding site prediction" is a claim within this dataset and this definition. A head-to-head against CAPSIF2 or PeSTo-Carbs on a shared benchmark with a shared label rule does not exist in either paper.

## The main benchmark
page: 4
quote: DeepGlycanSite remarkably outperformed the alternative methods in all measures
tag: Result
topic: Evaluation

Table 1 averages over the 145 proteins of T145. DeepGlycanSite reaches 0.625 MCC and 0.631 precision, against 0.336 MCC for the best alternative (PeSTo) and 0.292 precision for the most precise one (DeepPocket). Balanced accuracy is much closer, 0.829 against PeSTo's 0.815: the gain is mostly fewer false positives, which balanced accuracy barely registers when binding residues are a small minority.

The MCC and precision margins are large — roughly double the best alternative — and hold up across site classes: above 0.600 MCC on mono-, di- and oligosaccharide sites, and better than the baselines on nucleotide sites. Two instructive weak spots are reported rather than hidden: **every** method does poorly on glycolipid sites, suggesting glycoconjugate interfaces are qualitatively different, and traditional SVM/XGBoost models trained on the same 1,309-dimensional features reach under 0.200 MCC, which is the paper's argument that the graph representation rather than the feature set is doing the work.

Multi-site proteins are the strongest result: 0.688 MCC on TM29, where a carbohydrate binds several pockets of one protein. That is worth noting because multivalent, multi-site engagement is how weak glycan interactions become functionally strong.

## Read the error bars before the means
page: 4
quote: All alternative methods have small average MCC (less than 0.350) and precision (less than 0.300)
tag: Caveat
topic: Evaluation

Three things the averages in Table 1 hide.

**The spread is enormous.** DeepGlycanSite's MCC is $0.625 \pm 0.292$. On a quantity capped at 1, a standard deviation of 0.29 means a long tail of proteins where the model does poorly or fails outright — the per-protein experience is nothing like "0.625". Every method in the table has a standard deviation comparable to or larger than its mean.

**One margin is not significant.** The table marks significance against each baseline, and PeSTo's balanced accuracy — 0.815 against 0.829 — carries *no* asterisk, i.e. $P \ge 0.05$ by the two-tailed Mann-Whitney test used throughout. DeepGlycanSite is decisively ahead on MCC and precision, not on balanced accuracy against the strongest deep-learning baseline. Since balanced accuracy averages sensitivity and specificity while MCC and precision punish false positives on a heavily imbalanced label, the honest summary is that the real improvement is in **precision**: far fewer residues wrongly called binding, rather than broadly better discrimination.

**The thirty-fold comparison is against a collapsed baseline.** StackCBPred's 0.018 MCC and 0.052 precision are near chance — its precision is about the positive base rate. Saying DeepGlycanSite's MCC is "more than thirty-fold" StackCBPred's is arithmetically true and informationally empty; the only sequence-based carbohydrate predictor still runnable simply does not transfer to this test set. The meaningful comparison in the table is PeSTo.

## Conditioning on the query sugar
page: 5
quote: DeepGlycanSite+Ligand significantly outperformed the alternative methods regarding all metrics
tag: Core idea
topic: Architecture

The second model answers a sharper question: not "where do sugars bind?" but "where does *this* sugar bind?" A LigandNet branch encodes the query carbohydrate's 2D chemical structure (atoms as nodes, bonds as edges) plus a 512-dimensional Uni-Mol global descriptor, and ReceptorNet is conditioned on the resulting ligand vector.

This matters because 15–20% of the proteins in these datasets have more than one carbohydrate site, sometimes binding different ligands at each. An unconditioned predictor marks all of them. On TM175, where each protein binds distinct carbohydrates at different sites, the conditioned model gets 0.538 MCC / 0.504 precision / 0.806 balanced accuracy, and the standout case is telling apart a **disaccharide** site from a **nucleotide** site on the same protein — where all four docking baselines put sucrose in the nucleotide pocket of RNA ligase RtcB and only this model got it right.

One framing caveat on that comparison: the baselines are molecular docking programs (GlycoTorch Vina, AutoDock Vina, DiffDock, EquiBind), scored by taking the top-1 pose and reading off its contacts. Docking is solving a strictly harder problem — a full 3D pose, not a residue set — and top-1 is its least favourable summary. The result shows a site predictor is the better tool for the site question; it is not evidence that these docking methods are generally weak.

## A new agonist, found by looking where the model pointed
page: 6
quote: activates human P2Y14 with the half-maximal effective concentration
tag: Result
topic: Validation

The prospective experiment is the most interesting part of the paper, and the only wet-lab validation in this whole reading set.

P2Y14 is a GPCR with no experimental structure, implicated in immune response, asthma, kidney injury and lung inflammation. The authors first show in a calcium-mobilization assay that **GDP-fucose activates it**, EC50 $0.49 \pm 0.04$ μM — a previously unreported activity for a sugar nucleotide that matters in tumour growth and metastasis. Since GDP alone is also an agonist, they could then isolate the *fucose* contribution by differencing two conditioned predictions: run the model with GDP and with GDP-Fuc on the AF2 model of the receptor, and keep the residues whose predicted binding probability is below 0.2 for GDP but above 0.5 for GDP-Fuc.

That differencing trick is a genuinely clever use of a ligand-conditioned predictor — it converts a site predictor into a hypothesis about which residues read a specific chemical moiety, which is a much more targeted claim than "this pocket binds sugar".

## What the mutagenesis did and did not establish
page: 7
quote: significantly reduced the GDP-Fuc-induced receptor activities
tag: Caveat
topic: Validation

The prediction nominated **eight** candidate fucose-reading residues (G80, D81, N90, V93, Q169, I170, A285, N287); four surrounding residues were mutated as controls. The scorecard:

- **Four of eight** (G80, D81, N90, V93) significantly reduced GDP-Fuc-induced activity.
- **Three** (G80R, D81A, V93M) shifted GDP-Fuc potency 5–10× while leaving the GDP response largely intact — these are the clean, specific hits, and the strongest claim in the paper.
- **N287A** knocked down responses to *both* GDP-Fuc and GDP, so it is not fucose-specific.
- The remaining predictions showed no great effect.

So the honest hit rate is 3–4 of 8 nominated residues, which is a useful enrichment over guessing on a GPCR surface but is not "the model identified the site". Further limits worth attaching: the receptor structure is an **AlphaFold2 model**, not experimental, so the pocket itself is predicted; a loss-of-function mutation shows a residue is needed for signalling, not that it contacts fucose — a mutation can act through folding, expression or allostery; and the final GDP-Fuc-bound complex model comes from MD refinement of a hand-placed ligand, making it a consistent hypothesis rather than a measurement. The paper is appropriately careful to note that docking programs failed here where it succeeded, and that its advantage is being **less sensitive to local sidechain accuracy** than docking — which is a claim about robustness on predicted structures, closely related to [the pLDDT finding in CAPSIF](capsif/#confidence-is-not-an-established-failure-detector).

## Most of the historical comparison cannot be rerun
page: 8
quote: are no longer available, we cannot directly compare them
tag: Caveat
topic: Baselines

The predecessors quoted in the Discussion — SBRP (MCC 0.200), SPRING-CBH (0.270), Tsai et al. (0.45 on 108 proteins), SPOT-Struc (0.51 on 59 proteins) — could not be run, so those figures are **literature numbers on different test sets**, exactly like [the cross-dataset table in the first CAPSIF paper](capsif/#stronger-baselines-on-this-task-not-a-universal-leaderboard). They establish historical context, not a controlled ranking against the 0.625 reported here.

This is the recurring structural problem of the field as you finish these four papers: every method arrives with its own dataset, label radius, split policy and metric, and the only directly comparable numbers are the ones each paper computes itself on its own benchmark. [CAPSIF2 inherits the identical issue](capsif2/#outcompetes-all-previous-models-depends-on-the-test-set) — it leads on the set it built and trails PeSTo-Carbs on the one it did not. Both papers are more trustworthy for saying so plainly, and the useful reading of all of it is that four or five architectures now cluster in a similar accuracy band, where data curation and evaluation design move the numbers at least as much as the networks do.
