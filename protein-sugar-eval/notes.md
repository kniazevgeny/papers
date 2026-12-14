Notes for the BCAPIN / DockQC evaluation (Canner, Lu, Takeshita and Gray, bioRxiv 2025). Format is
described at the top of lib.js; run `node tools/check.mjs protein-sugar-eval` after editing to check
tags, anchors, and links.

## A different question: not which residues, but where the sugar sits
page: 2
quote: structural docking of noncovalent protein-carbohydrate complexes
tag: Context
topic: Framing

The three earlier papers in this set all answer questions with *labels*. This one asks for **coordinates**.

**Docking** means predicting the three-dimensional arrangement of two molecules that bind each other: not just which parts touch, but where every atom of the ligand ends up. The output is a **pose**: a full set of xyz coordinates for the sugar, sitting in or on the protein. **De novo** here means starting from sequence alone, with no experimental structure of either partner supplied.

## Four papers, three kinds of output
page: 2
quote: to predict which residues a protein uses to bind to carbohydrates
tag: Context
topic: Framing

Put the four papers side by side on what they actually emit:

| Model | Question | Output | Scored by |
|---|---|---|---|
| PiCAP | does this protein bind any carbohydrate? | one label per protein | balanced accuracy |
| CAPSIF2, DeepGlycanSite, PeSTo-Carbs | which residues bind? | one label per residue | Dice, MCC |
| AF3 and friends, here | where do the sugar's atoms go? | 3D coordinates | DockQC (new, below) |

([Residue](capsif/#residue-means-amino-acid-not-residual) means one amino acid in the chain, and a residue label is a yes/no per amino acid; see [PiCAP and CAPSIF2's two questions](capsif2/#two-questions-two-models).) A pose is strictly more information than a residue set: you can read the contacting residues off a pose, but not the reverse.

## "No benchmark exists" is nearly right
page: 2
quote: no benchmark or evaluation exists specifically for
tag: Caveat
topic: Framing

The paper opens by claiming nobody had measured sugar docking: "no benchmark or evaluation exists specifically for noncovalent protein-carbohydrate docking". That is *nearly* right.

[DeepGlycanSite ran four docking programs](deepglycansite/#the-docking-baselines-answer-a-harder-question), including DiffDock, which is tested again here, on carbohydrate targets. But it scored their top-1 poses by *which residues the pose contacted*, converting docking output into the residue-label task. So docking methods had been compared on sugars; the quality of the pose itself had not been scored. That is the gap this paper fills, and it is a real one.

Worth knowing while reading, though: DeepGlycanSite appears nowhere in the 40 references, and its comparison is the nearest prior art to the claim being staked.

## Five models, and a ligand none of them was tuned for
page: 3
quote: the leap in the most recent generation of de novo
tag: Context
topic: Models

The five systems on trial split into end-to-end models and one docking tool:

- **AlphaFold3** (DeepMind), **Boltz-1** (Jaakkola lab, MIT) and **Chai-1** (Chai Discovery, proprietary) are *end-to-end all-atom* models. "All-atom" means they place every atom of protein *and* ligand, not only a protein backbone; "end-to-end" means one network takes sequence plus a ligand description and emits the complex, with no separate docking step.
- **RoseTTAFold All-Atom** (Baker lab) is the same kind of model, the first of them.
- **DiffDock** (Jaakkola lab) is *not* end-to-end. It is a diffusion model that places a ligand into a protein structure you give it, so it needs a structure from somewhere; that becomes [its own result](#diffdock-measures-what-a-solved-structure-is-worth).

## All five were validated on drug-like ligands
page: 3
quote: when benchmarked against a dataset called Posebusters
tag: Context
topic: Models

All five were validated on protein–*small molecule* complexes, and four of them on **PoseBusters** specifically: a benchmark scored by whether the ligand lands within 2 Å RMSD of the crystal pose.

The numbers the paper quotes are Chai-1 77%, AF3 76%, DiffDock and RFAA 42% each. No PoseBusters success rate was ever reported for Boltz-1. None of that says how they do on sugars, which [differ from drug-like ligands](#why-sugars-are-not-drug-like-ligands) in ways that all push the same way.

## Why sugars are not drug-like ligands
page: 3
quote: binding affinity of protein-carbohydrate complexes are commonly weak
tag: Context
topic: Chemistry

Carbohydrates bind differently from the small molecules these models were tuned on:

- **Weak but multivalent.** Single-site affinities are micromolar to millimolar; biology gets useful strength from avidity (many sites, or many copies of the epitope), reaching nanomolar. This is [the same point CAPSIF2 makes with Siglec-8](capsif2/#what-the-35-is-and-is-not): ~300 μM at the site, 60 pM for the real multivalent ligand.
- **Less specific.** One protein often has several sugar sites, and a long glycan carries repeated epitopes, so "the" pose may not be well defined.
- **Held by unusual forces.** Hydrogen bonds and electrostatics, but also water-mediated contacts and **CH–π** stacking: a sugar's C–H bonds laid flat on an aromatic ring. PoseBusters-style scoring never had to reward getting those right.

## BCAPIN: 5,461 structures down to 20
page: 16
quote: Of the 5,461 identified structures by DIONYSUS
tag: Method
topic: Data

The benchmark is small, and the funnel that produces it is the most informative part of the Methods:

1. **5,461** noncovalent protein–carbohydrate complexes in DIONYSUS, the same database [CAPSIF2 drew on](capsif2/#the-dataset-is-the-real-contribution). That is 2.5% of the PDB.
2. **614** of them were deposited after September 2021, the training cutoff.
3. Cluster all 5,461 at 50% sequence identity with MMseqs, then drop any post-cutoff protein that shares a cluster with a pre-cutoff one → **105**.
4. One structure per cluster, choosing the complex with the longest sugar → **35**.
5. Keep only structures whose bound ligand has **RSCC ≥ 0.9** → **20**. [What RSCC is](#rscc-filters-on-whether-the-answer-is-trustworthy).

## RSCC filters on whether the answer is trustworthy
page: 17
quote: We define the set of high-quality structures with an RSCC greater than 0.9
tag: Method
topic: Data

RSCC is the real-space correlation coefficient: how well the electron density you would compute from the fitted ligand matches the density actually measured. A low RSCC means the atoms were placed where the crystallographer thought they should be rather than where the data demands.

Filtering on it is unusual and good: it is a filter on whether the *answer* is trustworthy. None of the three residue-level papers applied one; they filtered on a structure's overall resolution where they filtered at all, not on whether the bound sugar itself is supported by density (see [what counts as a positive label](capsif/#what-counts-as-a-positive-label)).

## Twenty targets: one structure is five points
page: 4
quote: test set consists of 20 structures
tag: Method
topic: Data

The surviving 20 are 9 monosaccharide, 3 disaccharide, 5 longer-polymer and 3 sugar-plus-nucleotide targets. Counting Table 1's ligand strings by hand reproduces that split exactly, which is reassuring after the arithmetic slips in [the CAPSIF2 dataset](capsif2/#nocap-s-counts-don-t-add-up-in-the-results).

Twenty is the number to keep in mind for everything that follows. One structure is five percentage points.

## The homology filter is stricter than a date, and still not airtight
page: 16
quote: removed any post-cutoff proteins with sequence homology
tag: Caveat
topic: Leakage

Step 3 of the funnel deserves credit before criticism. The usual leakage control for a co-folding model is a date: use structures released after training stopped. That is weak, because a 2023 deposition can be a close homologue of a 2019 one the model memorised.

Here, post-cutoff structures are also thrown out if any pre-cutoff protein falls in their 50%-identity cluster. 614 candidates become 105, so **83% of the post-cutoff structures were discarded as homologous to training data**. Most docking benchmarks do not pay that price. It compares well with [DeepGlycanSite's temporal split](deepglycansite/#the-test-sets-are-split-by-time-as-well-as-identity), which used 95%/30%/25% thresholds on its own test sets rather than against every model's training corpus.

## One cutoff date stands in for five models
page: 16
quote: protein-carbohydrate complexes after the September 2021 training cutoff date used by all models
tag: Caveat
topic: Leakage

The Methods say only "the September 2021 training cutoff date used by all models", without listing any model's cutoff separately. That date is AF3's published PDB cutoff, which Boltz-1 also adopted. RFAA and DiffDock come from other groups and other training corpora, and the paper states no cutoff for either. Whether one line is the right line for all five is asserted, not shown.

**Chai-1 cannot be audited.** The paper itself calls it "(proprietary)" (p. 3) and ran it on the vendor's servers (p. 17). Its training set is not public, so no filter applied here can be verified against it.

## Sequence identity is not pocket identity
page: 4
quote: We removed clusters with structures solved before the latest
tag: Caveat
topic: Leakage

50% chain identity says nothing about whether a *binding site* was seen before. The paper's own Discussion supplies the damning number: the whole of DIONYSUS contains only [258 distinct binding-pocket clusters](#the-real-ceiling-is-258-binding-pockets).

The same gap was flagged for [CAPSIF's chain-level filter](capsif/#low-sequence-identity-is-not-a-family-held-out-test), and it is what DeepGlycanSite's Foldseek structural check was there to catch.

## DockQ, the score DockQC starts from
page: 18
quote: inspired by the foundational DockQ metric for measuring protein-protein docking
tag: Math
topic: Metric

Protein–protein docking has a standard score, **DockQ**, averaging three things: the fraction of true contacts recovered, the RMSD of the interface, and the RMSD of the ligand. RMSD is root-mean-square deviation: the typical distance between an atom in the prediction and the same atom in the experiment, after superimposing the residues within 10 Å of the sugar.

$$\text{DockQ} = \tfrac{1}{3}\left[f_\text{nat} + S(\text{iRMS}; 1.5\,\text{Å}) + S(\text{LRMS}; 8.5\,\text{Å})\right], \qquad S(x; d) = \frac{1}{1 + (x/d)^2}$$

$S$ is a soft pass/fail: it equals 1 at perfect agreement, $\tfrac12$ at $x = d$, and decays toward 0.

## Why DockQ does not transfer to sugars
page: 19
quote: DockQ does not allow the ligands to differ in size
tag: Math
topic: Metric

Two reasons. DockQ "does not allow the ligands to differ in size between the crystal and predicted structure", but here the input sugar is sometimes *longer* than the crystallised one.

And on small molecules DockQ reports only LRMS, which the authors found overrates sugar poses, giving medium-to-high scores to ligands in the wrong place. [DockQC](#dockqc-term-by-term) keeps DockQ's shape and changes all three terms.

## DockQC, term by term
page: 19
quote: based on the metrics as follows
tag: Math
topic: Metric

DockQC averages three terms that grade coarse placement, ring-level placement and atomic detail separately:

$$\text{DockQC} = \tfrac{1}{3}\left[\tfrac{1}{2}\left(f_\text{nat,res} + f_\text{nat,lig}\right) + S(\text{rRMS}; 2.0\,\text{Å}) + S(\text{LRMS}; 4.0\,\text{Å})\right]$$

- $f_\text{nat}$ is the fraction of true residue–residue contacts recovered, a contact being any heavy atom within 5 Å of any other. It is computed with each sugar ring as its own residue ($f_\text{nat,res}$) and with the whole glycan as one unit ($f_\text{nat,lig}$), then averaged. The second is lenient about *which* ring touches what.
- **rRMS** is new: the RMSD between the centres of mass of the sugar rings, matched *greedily and without identity*. A chain docked into the right groove but threaded backwards scores well here.

## LRMS and its 4 Å scale make DockQC strict
page: 18
quote: For LRMS, we use the RDKit implementation that
tag: Math
topic: Metric

**LRMS** is the RMSD over all ligand heavy atoms, matched by RDKit's maximal common substructure. It is the only DockQC term that punishes the backwards chain, the wrong chirality or a flipped ring.

The constants are the quiet part. DockQ gives LRMS a half-point at 8.5 Å; DockQC gives it a half-point at **4.0 Å**. So DockQC is far harsher on ligand geometry than DockQ.

The released implementation (`graylab/dockqc`) uses exactly these constants. It is worth confirming against, because the subscripts in the typeset formula are easy to misread.

## The quality bands, the metric and the benchmark all come from one lab
page: 5
quote: Thresholds were chosen after inspecting many predictions
tag: Caveat
topic: Metric

Every headline in this paper is a count of structures above a line, and the line was drawn by the people reporting the count. Results say thresholds "were chosen after inspecting many predictions and tuning metric weights", and Methods: "We tuned the scaling factors of … to fit the DockQC into the four different categories" (p. 19).

So the cutoffs at 0.25 / 0.50 / 0.80, which turn a continuous score into *incorrect / acceptable / medium / high*, were fitted to make the authors' visual judgements of these very predictions come out right. That is a defensible way to calibrate a new metric. It is not a way to get an independent success rate.

## The band edges were never stress-tested
page: 6
quote: In total, our DockQC quality thresholds chosen to be incorrect
tag: Caveat
topic: Metric

The paper reports no sensitivity analysis on these cutoffs: nothing on how "85% at least acceptable" moves if the acceptable boundary sits at 0.30 instead of 0.25.

With 20 targets, one structure crossing a line is five points.

## The calibration examples are not in the benchmark
page: 6
quote: which binds a disaccharide heparin analog
tag: Caveat
topic: Metric

Figure 1 illustrates the four bands with 7PGK (DockQC 0.11), 7EQR (0.26), 8AXS (0.65) and 7JWF (0.96). Only the last two are among BCAPIN's 20.

7PGK and 7EQR are from the discarded low-quality set (Table S2; p. 15 writes 7PUG where pp. 6 and 17 write 7PGK). And 7PGK is a heparin binder, a class the Discussion says BCAPIN excludes outright. So the bands are anchored partly on structures judged too poor to score.

## The ruler is the Gray lab's
page: 14
quote: which are useful for refinement but not full de
tag: Caveat
topic: Metric

BCAPIN, DockQC and its thresholds are the Gray lab's, and so, in the human-proteome section, are the reference annotations, which come from the lab's own PiCAP and CAPSIF2.

The conflict is unusual in shape: none of the five *evaluated* models belongs to the authors, so this is not a leaderboard they win. What is theirs is the ruler. The one competing method they do own, their energy-based GlycanDock, is set aside in a single clause as "useful for refinement but not full de novo docking", with no numbers on BCAPIN at all. That is the one head-to-head a reader would most want, and the one that could have been run.

## Five models, one band
page: 7
quote: its top-1 predictions yielded 10% acceptable, 40% medium, and 35% high
tag: Result
topic: Evaluation

The main finding is a non-difference: all the end-to-end models land in the same place.

AF3 is called the best, and its top-1 numbers are 10% acceptable, 40% medium, 35% high: 85% at least acceptable, and 15% (3 of 20) outright incorrect. Figure 2 is where to look; every other end-to-end model clears 80% at least acceptable.

## Twenty targets cannot separate the models
page: 7
quote: Across methods, we found comparable results for all end-to-end
tag: Caveat
topic: Evaluation

"Comparable" is the strongest claim 20 targets will carry. 85% is 17 of 20, whose exact 95% confidence interval is 62–97%; 80% is 16 of 20, interval 56–94% (Clopper–Pearson, mine not the paper's). Those overlap almost entirely.

The paper's conclusion that the models are comparable is well supported. But a true 20-point gap between two of them would be just as consistent with these counts, and nothing here could tell the two situations apart.

## Top-5 is an oracle
page: 7
quote: Expanding scoring to include the most accurate of each model
tag: Caveat
topic: Evaluation

The second number for each model takes "the most accurate of each model's top 5", scored against the answer, not picked by the model's own confidence. It is an upper bound on what better ranking could buy, not a usable mode.

And it buys almost nothing: AF3 goes from 85% to 90%, one structure. Given [how weakly confidence tracks quality](#confidence-does-not-do-the-job-asked-of-it), that is consistent.

## The heading overstates its own table
page: 7
quote: DL Methods achieve medium or high accuracy on over 80% of
tag: Caveat
topic: Evaluation

The section heading reads "DL Methods achieve medium or high accuracy on over 80% of cases". For AF3, the best model, medium-or-high is 40 + 35 = 75%. The 80%+ figure in the body is for "at least acceptable quality", a band lower.

The abstract's "85% success rate", likewise, is the best model's number offered for all of them. The body is careful; the heading and abstract are not.

## DiffDock measures what a solved structure is worth
page: 7
quote: achieved only 60% acceptable or better quality
tag: Result
topic: Evaluation

Because DiffDock needs a protein structure handed to it, running it twice turns it into an experiment about inputs rather than about DiffDock.

- **DiffDock-holo**, given the experimentally solved bound structure: 85% at least acceptable on top-1, matching the best end-to-end model.
- **DiffDock-AF3**, given AF3's prediction of the *unbound* protein: 60% on top-1, recovering to 85% only with oracle top-5 selection.

"Holo" means the structure as solved with the ligand in place; "apo" means without it. The gap is 25 points, or five structures, from nothing but the input conformation.

## A holo pocket is already shaped to the answer
page: 7
quote: performed equivalently to the end-to-end models
tag: Caveat
topic: Evaluation

The authors' conclusion, "Thus, DiffDock is sensitive to the initial input structure", understates what is on display. A real pocket is partly *made* by the ligand: side chains swing, loops close. DiffDock-holo is given a cavity already shaped to the answer. That is not training leakage, but it is not a de novo setting either.

So its 85% is not comparable with AF3's 85%. The honest reading is that the end-to-end models' achievement is predicting the protein and the sugar together, which DiffDock-holo never has to do.

## DiffDock's confidence breaks on predicted inputs too
page: 12
quote: use the same scoring, DiffDock-AF3's provides a
tag: Result
topic: Confidence

The sensitivity shows up in the confidence score too: DiffDock-AF3's confidence correlates with DockQC significantly worse than DiffDock-holo's.

This is the same fragility [CAPSIF showed on predicted structures](capsif/#small-backbone-errors-can-erase-the-pocket), small backbone error and erased pocket, arriving at the docking stage.

## Where it breaks: length, several ligands at once, helical pockets
page: 9
quote: simultaneous binding of multiple ligands, and docking longer saccharides
tag: Result
topic: Generalization

The paper names three weak spots: α-helical pockets, several ligands bound at once, and longer sugars. The evidence is four targets, each a case study of n = 1: [two that every model gets wrong](#two-targets-every-model-gets-wrong), plus 8IC1 and [7RFT](#7rft-marked-down-for-a-ring-the-protein-barely-holds) here, and [a trend by length](#performance-falls-with-sugar-length).

**8IC1** is an arabinanase with a DP-4 arabinofuranose chain along a β-sheet. AF3 and Boltz-1 pick the wrong β-sheet; DiffDock and RFAA get the sheet but the wrong sugar conformation.

## Two targets every model gets wrong
page: 8
quote: While most models (except Chai-1) accurately predict
tag: Result
topic: Generalization

- **8DZD**, an all-α-helical secreted protein with a fructose–glucose disaccharide: most models get the backbone and *none* docks the ligand; RFAA buries it inside the protein.
- **7ZON**, a glycosidase with three independent glucoses: most models find two sites and put the third on the opposite face.

## 7RFT: marked down for a ring the protein barely holds
page: 9
quote: which experimentally makes minimal contact with the β-strand
tag: Caveat
topic: Generalization

**7RFT** has a DP-3 glucose chain. Every method finds the pocket; none reproduces the terminal ring's orientation, and experimentally that ring barely touches the protein.

This is the instructive case. A terminal sugar making minimal contact is under-determined by the structure itself; the model is being marked down for failing to reproduce a position the protein does not strongly impose. At least this "failure" is partly the metric asking for detail the physics does not fix, which is the flip side of [DockQC's tight 4 Å LRMS scaling](#lrms-and-its-4-scale-make-dockqc-strict).

## Performance falls with sugar length
page: 10
quote: Thus, we observed a decline in performance as complexity increased
tag: Result
topic: Generalization

The abstract's second finding is a monotone trend by sugar length. Degree of polymerization (DP) is the number of sugar rings in the chain: DP 1 a monosaccharide, DP 2 a disaccharide, DP 3+ an oligosaccharide.

Figure 5 plots top-1 DockQC against that, and all six systems trace the same curve: medium quality at DP 1, medium-to-high at DP 2, dropping to merely acceptable at DP 3+ and for the glycosyltransferases, enzymes that must coordinate a sugar *and* a nucleotide at once.

## The long sugars were made longer than the crystal
page: 17
quote: In the case of homogenous polymers, we extended the length of
tag: Caveat
topic: Generalization

For homogeneous polymers, the input sugar was extended "by a DP of 2 to provide additional biological context". 7RFT's crystal holds DP 3, and Table 1 lists five glucoses for it. So at the long end the models are asked to place *more* sugar than the structure contains, with the extra rings having no experimental position to match.

For 8IC1, p. 9 says DP 4 while Table 1 lists seven rings, which does not fit a +2 rule; note the discrepancy rather than reconcile it. Either way, the regime where performance falls is also the regime where the question was made harder than the crystal.

## Confidence does not do the job asked of it
page: 12
quote: with RFAA demonstrating the strongest predictive reliability
tag: Caveat
topic: Confidence

If a model could say when it is wrong, 85% would be enough for real use. The paper checks whether the standard self-assessment scores track DockQC, and the answer is: weakly ([the numbers](#how-strongly-each-score-tracks-dockqc)).

The model whose confidence is most informative, RFAA, is not the model you would use. So "RFAA demonstrating the strongest predictive reliability" is reliability about a weaker set of predictions. A well-calibrated poor model is not a substitute for a good one.

## pLDDT, ipTM and PAE in plain terms
page: 11
quote: We therefore assessed whether models can reliably self-assess the accuracy of their
tag: Context
topic: Confidence

The three scores come free with a prediction:

- **pLDDT** (predicted local distance difference test) is a per-atom self-estimate of local accuracy, averaged here over the ligand only.
- **ipTM** (interface predicted TM-score) estimates how well the *interface* between protein and ligand is modelled.
- **PAE** estimates the error in one part's position given another part as reference. The paper expands it as "predicted absolute error", though AlphaFold's quantity is the predicted *aligned* error.

## How strongly each score tracks DockQC
page: 11
quote: For average ligand pLDDT, AF3 and Boltz-1 show moderate correlations with DockQC
tag: Result
topic: Confidence

Against DockQC on the 20 targets: ligand pLDDT correlates moderately for AF3 and Boltz-1, strongly for Chai-1 and RFAA. ipTM correlates moderately for all three models that report it. PAE ranges from Boltz-1's weak $-0.26$ to RFAA's strong $-0.7$. Figure 6 holds the plots.

Read that with care: a correlation over 20 points, with no coefficients tabulated in the main text and no confidence intervals, cannot distinguish "moderate" from "noise". The same reservation applies as to [DeepGlycanSite's per-protein spread](deepglycansite/#read-the-error-bars-before-the-means).

## The figure cross-references are off
page: 11
quote: whereas Chai-1 and RFAA produce strong correlations (Figure 4)
tag: Caveat
topic: Confidence

The ligand-pLDDT discussion cites "Figure 4" where Figure 6A is meant. And ipTM and PAE are referred to Supplemental Figures S3 and S4, although Figure 6C and 6D are captioned as showing exactly those.

Read the captions, not the cross-references.

## PiCAP, then CAPSIF2, then AF3: the pipeline tried once
page: 14
quote: at sites outside of the CAPSIF2 predicted pockets
tag: Result
topic: Proteomics

The last section is where this paper meets the other three. The envisaged pipeline: PiCAP says *whether* a protein binds a sugar, CAPSIF2 says *which residues*, AF3 says *what the complex looks like*. Nine human proteins, six that PiCAP calls binders and three non-binders, each docked against one of two glycans.

For the six binders, AF3 and CAPSIF2 agree about three times and disagree about three:

- **TM164**, a ganglioside binder in the pull-down data: AF3 puts GM1 in the CAPSIF2 pocket, ipTM 0.85. The clean success.
- **PTPRS** and **FZD1**: AF3 binds outside CAPSIF2's pockets; [FZD1 is the telling one](#fzd1-capsif2-s-pocket-faces-the-cytoplasm).
- **SHH**, **SCRG** and **IL31**: [confidence runs the wrong way](#confidence-runs-opposite-to-agreement).

## Confidence runs opposite to agreement
page: 14
quote: AF3 predicted the glycan to bind at an unstructured region of
tag: Caveat
topic: Proteomics

Where AF3 and CAPSIF2 agree, AF3 is least sure; where they disagree, it is confident.

- **SHH** and **SCRG**: AF3 docks the N-glycan at CAPSIF2's residues, but at ipTM 0.49, the lowest confidences in the set.
- **IL31**: CAPSIF2 predicts *no* binding residues at all, and AF3 nonetheless binds the glycan "at an unstructured region of the protein" with ipTM 0.81, the second-highest of the six binders. A glycan wrapped by a disordered loop is exactly the geometry a confident-looking interface score should be distrusted on.

## FZD1: CAPSIF2's pocket faces the cytoplasm
page: 14
quote: predicts on intracellular binding pocket for FZD1
tag: Caveat
topic: Proteomics

FZD1 is the most interesting line in the paper, because it is the authors marking their own model wrong. CAPSIF2 puts the pocket on the *intracellular* side, while AF3, the experimental pull-downs and the older CAPSIF:V all place it extracellularly.

A membrane receptor's sugar site facing the cytoplasm is not a subtle error. It is a concrete instance of the hazard [CAPSIF2's own evaluation could not catch](capsif2/#outcompetes-all-previous-models-depends-on-the-test-set): aggregate Dice on a benchmark of soluble complexes says nothing about whether a prediction respects which side of a membrane a residue is on.

## The docked glycans are not what the experiment used
page: 12
quote: common covalent modification on membrane and secreted proteins
tag: Caveat
topic: Proteomics

Only the glycan head of GM1 was docked: the pentasaccharide, with no ceramide lipid tail and no membrane. The experiment that identified these proteins used whole gangliosides in live cells.

The other proteins were docked against a hybrid N-glycan because it "is a common covalent modification on membrane and secreted proteins": a sugar normally *attached* to a protein, used here as a free, noncovalent ligand. Both earlier residue-level papers deliberately excluded glycosylation from scope ([DeepGlycanSite removed glycosylated carbohydrates](deepglycansite/#what-counts-as-a-carbohydrate-here-is-broader)), so this is a different question again.

## ipTM says yes to the non-binders too
page: 14
quote: may not be sufficient to distinguish between physiologic and non-physiologic interactions
tag: Caveat
topic: Interpretation

The three controls are the sharpest result here, and they are negative. SMAD4, ULA1 and TDR10 are PiCAP non-binders; SMAD4 was specifically identified as a putative GM1 **non**-binder in the pull-down experiments.

AF3 returns ipTM 0.82 for SMAD4 with GM1, 0.79 for TDR10 and 0.61 for ULA1, the SMAD4 figure sitting between the two confident binder predictions. The authors draw the conclusion themselves: ipTM alone cannot separate physiological from non-physiological interactions.

## A pose score is not a binding decision
page: 15
quote: the models lack robust confidence metrics for protein-carbohydrate complexes
tag: Caveat
topic: Interpretation

The ipTM result is unsurprising once stated. ipTM estimates *how well the interface is modelled*, conditioned on there being one; the model was asked for a complex and gives its best complex.

Nothing in training or in the benchmark asks it to output "this does not bind". BCAPIN contains 20 true complexes and no negatives at all, so the one quantity needed for screening is the one quantity never measured. A pose score and a binding decision are different predictions, and the first does not reduce to the second.

## Three negatives, and not proven ones
page: 14
quote: identified as a putative non-binder of GM1
tag: Caveat
topic: Interpretation

- **n = 3 negatives**, each a single docking run. This rules out "ipTM works as a screen"; it establishes nothing about how often it fails.
- **"Non-binder" is a label of the kind CAPSIF2 warned about.** A pull-down that did not capture SMAD4 is not proof it never binds GM1. [The authors' own argument](capsif2/#you-cannot-prove-a-protein-never-binds-sugar) that carbohydrate non-binding cannot be demonstrated applies in full to their controls here. If SMAD4 does bind GM1, AF3's 0.82 is not an error, and the experiment cannot tell.

## The probe glycans sit where the benchmark is weakest
page: 19
quote: for ganglioside binding proteins and a hybrid N-glycan for the remaining proteins
tag: Caveat
topic: Interpretation

The glycans are DP 5 and DP 10, the regime where [the benchmark just showed every model drop to merely acceptable quality](#performance-falls-with-sugar-length).

The N-glycan matches BCAPIN's longest ligand for length and is branched, where BCAPIN's polymers are almost all linear chains. And all nine proteins here are AF3 models, not solved structures.

## Every level answers, none says no
page: 15
quote: Although our study does not demonstrate that AF3 is yet ready to
tag: Caveat
topic: Interpretation

Stacked up, the proteome section is best read as the paper reads it: a proof of concept that returns a clear negative on high-throughput use.

The pattern should look familiar after [PiCAP's 35%](capsif2/#the-proteome-numbers): at every level of this stack, the model will answer, confidently, whatever it is asked, and no level supplies a rejection signal.

## The real ceiling is 258 binding pockets
page: 15
quote: data science and machine learning approaches are restricted
tag: Caveat
topic: Data

The Discussion arrives at the same diagnosis as every other paper in this set, with the best numbers yet attached. DIONYSUS has 5,461 protein–carbohydrate complexes; collapse them at 95% sequence similarity and 1,842 unique structures remain; cluster their *binding pockets* and there are **258** distinct ones. Roughly 1,800 structures and 250 binding mechanisms is the entire experimental foundation under this whole literature.

That number explains why BCAPIN is 20 targets rather than 200, and why a 50%-identity sequence filter cannot guarantee an unseen pocket: with 258 pocket classes, a model that has seen the PDB has probably seen something close to yours.

## Every paper in this set hits the same wall
page: 16
quote: these current models rely on the fundamental work of thousands of
tag: Context
topic: Data

The 258 is the quantitative version of [CAPSIF2's verdict that the data, not the architecture, is the bottleneck](capsif2/#the-authors-own-verdict-it-s-the-data-not-the-architecture), of [DeepGlycanSite's point that sugar sites are hard to resolve experimentally at all](deepglycansite/#why-sugar-sites-are-hard-to-see-experimentally), and of why [cross-paper comparison keeps failing](deepglycansite/#every-paper-brings-its-own-benchmark).

Everyone is drawing test sets from the same few hundred pockets.

## The way out is new data, not a better network
page: 15
quote: liquid glycan arrays and photoaffinity labeling experiments
tag: Context
topic: Data

The proposed way out is new data of a different kind: liquid glycan arrays and diazirine photoaffinity labelling, which find protein–sugar interactions proteome-wide in live cells but produce no structures.

The role the paper claims for AF3 is to supply the missing structural hypothesis for those hits, "on a case-by-case basis" (p. 16) rather than at scale. Given the 20-target benchmark, the hand-tuned metric and the three controls that all came back positive, case-by-case is the right size of claim, and the paper is better for ending on it.
