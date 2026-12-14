Notes for EGNN (Satorras, Hoogeboom and Welling, 2021). Format is described at the top of lib.js;
run `node tools/check.mjs egnn` after editing to check tags, anchors, and links.

## Symmetry as an inductive bias
page: 1
quote: An effective method to restrict neural networks to relevant functions is to exploit the symmetry of problems
tag: Context
topic: Background

The lineage this paper belongs to starts from one observation: the two most successful architectures in deep learning are both **symmetry machines**.

- A convolution is the general form of a translation-equivariant linear map on a grid. Shift the image, the feature map shifts with it — not because the network learned that, but because it cannot do otherwise.
- A graph neural network is permutation equivariant. Renumber the nodes and the outputs are renumbered to match.

## For molecules, the symmetry is the Euclidean group
page: 1
quote: The group corresponding to these symmetries is named the Euclidean group
tag: Context
topic: Background

Hard-wiring a symmetry removes a whole family of functions the network no longer has to learn, and removes the corresponding need for training data that teaches it. For molecules, point clouds and protein structures the relevant symmetry group is the Euclidean group: rotations, translations and (if you include reflections) $E(3)$. A property such as energy or binding does not change when you rotate the molecule, so a model that can't help respecting that is working with a correct prior rather than an approximate one.

## The message-passing frame
page: 2
quote: Graph Neural Networks are permutation equivariant networks that operate on graph structured data
tag: Context
topic: Message passing

Everything in this paper is written in the message-passing notation of Gilmer et al. (2017), which is worth holding in your head before reading Section 3. A graph convolution layer is three steps:

$$
m_{ij} = \phi_e\!\left(h_i^l,\, h_j^l,\, a_{ij}\right),\qquad
m_i = \sum_{j\in\mathcal{N}(i)} m_{ij},\qquad
h_i^{l+1} = \phi_h\!\left(h_i^l,\, m_i\right)
$$

Each node $i$ carries an embedding $h_i^l$. For every edge, a small MLP $\phi_e$ turns the two endpoint embeddings (plus any edge attributes $a_{ij}$) into a **message**; every node sums the messages from its neighbours; a second MLP $\phi_h$ updates the node from its old state and that sum.

## The sum buys permutation equivariance, and nothing spatial
page: 2
quote: edge and node operations respectively which are commonly
tag: Context
topic: Message passing

The sum in the message-passing layer is what buys permutation equivariance — addition does not care about ordering. That single design choice is the ancestor of GCN, MPNN, GraphSAGE and GAT, and the layer that [CAPSIF:G and CAPSIF2](capsif/#shared-residue-abstraction-different-geometric-biases) use with residues as nodes. Note what is missing: nothing in these three equations knows anything about 3D space.

## What the paper takes away
page: 1
quote: our work does not require computationally expensive higher-order representations in intermediate layers
tag: Core idea
topic: Architecture

Like [SimCLR](simclr/), this is a paper whose contribution is mostly *subtraction*.

The existing route to $E(3)$ equivariance (Tensor Field Networks, SE(3)-Transformer) was to let intermediate activations be higher-order geometric objects — type-1 vectors, type-2 tensors — and to build the maps between them from **spherical harmonics** and Clebsch-Gordan coefficients. That is mathematically the full story, but the coefficients are expensive to compute, the implementation is heavy, and the construction is tied to three dimensions. [What EGNN keeps instead](#only-scalars-and-coordinates).

## Only scalars and coordinates
page: 1
quote: In this work we present a new architecture that is translation
tag: Core idea
topic: Architecture

EGNN keeps only two kinds of quantity per node: a scalar feature vector $h_i$ that is $E(n)$-*invariant*, and a coordinate $x_i$ that is $E(n)$-*equivariant*. Nothing higher. SchNet had already shown that feeding relative distances into the edge function gives an invariant network; EGNN's addition is the coordinate update that makes the geometry itself part of what the layer computes, while staying this cheap. Because the construction never mentions dimension 3, it works in any $n$ — the graph autoencoder experiment uses $n=8$.

## Equivariance, formally
page: 2
quote: equivariant to g if there exists an equivalent transformation
tag: Math
topic: Equivariance

The definition to anchor on. For a group element $g$ with action $T_g$ on the input space and $S_g$ on the output space, a function $\phi$ is equivariant when

$$
\phi\big(T_g(x)\big) = S_g\big(\phi(x)\big).
$$

"Transform the input, then run the network" equals "run the network, then transform the output". **Invariance is the special case $S_g = \text{id}$**: the output does not move at all. Keeping these apart is the single most useful thing when reading this literature — a predicted energy should be invariant, a predicted force or velocity should be equivariant, and a paper claiming "equivariance" is usually claiming the second about coordinates and the first about features.

## The three symmetries, and a test with velocities
page: 2
quote: In this work we explore the following three types
tag: Math
topic: Equivariance

The three symmetries the paper handles, on a set of points $x = (x_1,\dots,x_M)$:

1. **Translation**: $\phi(x+g) = \phi(x)+g$ for $g\in\mathbb{R}^n$.
2. **Rotation and reflection**: $\phi(Qx) = Q\phi(x)$ for any orthogonal $Q\in\mathbb{R}^{n\times n}$.
3. **Permutation**: $\phi(P(x)) = P(\phi(x))$.

Velocities are a good test of whether you have the distinction straight: they are unaffected by translation (a shift changes positions, not their differences) but they do rotate with $Q$.

## Distances go in, so features come out invariant
page: 2
quote: we now input the relative squared distance between two coordinates
tag: Method
topic: Architecture

The first of the two changes to the message-passing layer:

$$
m_{ij} = \phi_e\!\left(h_i^l,\, h_j^l,\, \left\lVert x_i^l - x_j^l \right\rVert^2,\, a_{ij}\right)
$$

The edge MLP now sees how far apart the two nodes are. Since a squared distance is unchanged by any rotation, reflection or translation, and $h$ is invariant by assumption, the message $m_{ij}$ is invariant too — and therefore so is every $h^{l+1}$ computed from it. Geometry has entered the network without any orientation-dependent quantity entering with it.

## Downstream, the distance goes in through radial basis functions
page: 2
quote: but they can also include additional edge information
tag: Method
topic: Architecture

In practice the raw squared distance is a poor input to an MLP (it is unbounded and badly scaled), so downstream work expands it first: CAPSIF2 and DeepGlycanSite both feed a **radial basis function** of the distance plus relative orientation features, following Ingraham et al. Same slot in the equation, better conditioned.

## Coordinates move along the lines between nodes
page: 3
quote: as a vector field in a radial direction
tag: Core idea
topic: Architecture

The second change, and the one that makes this an equivariant rather than merely invariant network:

$$
x_i^{l+1} = x_i^l + C\sum_{j\neq i}\left(x_i^l - x_j^l\right)\phi_x(m_{ij}),\qquad C = \frac{1}{M-1}
$$

Read it mechanically: for every other node $j$, take the **direction** from $j$ to $i$, scale it by a single scalar $\phi_x(m_{ij})$ that a small MLP reads off the (invariant) message, and add up. Positive weight pushes $i$ away from $j$, negative pulls it closer.

![One layer on four made-up 2D nodes, shown for node i only (in the layer every node updates at once). Each neighbor's message is computed from both nodes' features and their squared distance; the summed messages and i's old feature give its new one (its shade). Then i moves by a weighted sum of steps along xᵢ − xⱼ (teal, the sum in black). The three learned functions are made-up stand-ins. Rotating the input leaves the new feature unchanged and turns i's update with it.](anim/message-passing.webm)

## The layer can only use directions already in the data
page: 3
quote: Despite its simplicity, this equivariant operation is very flexible
tag: Core idea
topic: Architecture

The restriction is that the only directions the layer can use are the ones already present in the data — the pairwise difference vectors. The network never gets to invent a direction of its own, because it has no way to name one that would survive a rotation. That is the whole mechanism, and it is why no spherical harmonics are needed. Despite the narrowness, the *amount* each node moves is set by $m_{ij}$, which after a few layers carries information from across the graph.

## A velocity variant for physical systems
page: 3
quote: we explicitly keep track of the particle
tag: Math
topic: Architecture

For physical systems there is a variant (eq. 7) of [the coordinate update](#coordinates-move-along-the-lines-between-nodes) that keeps an explicit velocity, $v_i^{l+1} = \phi_v(h_i^l)\,v_i^{\text{init}} + C\sum_{j\neq i}(x_i^l-x_j^l)\phi_x(m_{ij})$ and $x_i^{l+1} = x_i^l + v_i^{l+1}$, which reduces to the equation above when the initial velocity is zero.

## The proof is two lines of cancellation
page: 11
quote: the distance between two particles is invariant to translations
tag: Math
topic: Equivariance

Appendix A is short enough to follow in full, and worth doing once — the result looks like it should need machinery, and it doesn't.

**Messages are invariant.** Apply $x \mapsto Qx + g$ to the edge input. The translations cancel in the difference, and $Q$ cancels against itself:

$$
\left\lVert Qx_i + g - \left[Qx_j + g\right] \right\rVert^2
= (x_i-x_j)^\top Q^\top Q (x_i-x_j)
= \left\lVert x_i - x_j \right\rVert^2
$$

using $Q^\top Q = I$. So $m_{ij}$, and hence $h^{l+1}$, see nothing. The coordinate half is [the next note](#coordinates-are-equivariant-factor-q-out-of-the-sum).

## Coordinates are equivariant: factor Q out of the sum
page: 11
quote: The second equation of our model (eq. 4) that updates the coordinates x is E(n) equivariant
tag: Math
topic: Equivariance

With $m_{ij}$ already known to be unchanged, factor $Q$ out of the sum:

$$
Qx_i^l + g + C\sum_{j\neq i}\left(Qx_i^l + g - Qx_j^l - g\right)\phi_x(m_{ij})
= Q\left(x_i^l + C\sum_{j\neq i}(x_i^l-x_j^l)\phi_x(m_{ij})\right) + g = Qx_i^{l+1} + g
$$

The translation $g$ survives only in the standalone term because it cancels inside every difference — which is exactly why the update had to be written in terms of differences. Equivariance composes, so stacking layers preserves it.

## Distances lose nothing about the geometry
page: 8
quote: In Appendix E we
tag: Math
topic: Equivariance

Appendix E adds a result that explains why so little is lost by working only with distances: for a set of points, the pairwise distance norms are a **unique identifier of the geometry** up to an $E(n)$ transformation. If positions are all you are given, distances throw nothing away.

## No adjacency matrix? Infer one
page: 3
quote: we can assume a fully connected graph where all nodes exchange messages with each other
tag: Method
topic: Graph construction

A point cloud or a molecule arrives without edges. The default here is to connect everything to everything, which is clean but costs $O(M^2)$ messages per layer — fine for 5 particles or a 29-atom QM9 molecule, not fine for a protein with thousands of residues.

Two escapes, both used downstream. **Restrict to a neighbourhood**: replace $\sum_{j\neq i}$ with $\sum_{j\in\mathcal{N}(i)}$. CAPSIF2 fixes $\mathcal{N}(i)$ at the 16 nearest residues; PiCAP widens it layer by layer (10, then 20, 40, 60 neighbours) so that later layers see more context. **Or learn the edges**: approximate $e_{ij}\approx\phi_{\text{inf}}(m_{ij})$ with a linear layer and a sigmoid, giving a soft gate on each message. Because $\phi_{\text{inf}}$ only reads the already-invariant message, this changes nothing about the symmetry properties.

## N-body: better and still fast
page: 5
quote: It reduces the error with respect to the second best performing method by a 32%
tag: Result
topic: Evaluation

Predicting where 5 charged particles end up after 1,000 timesteps; Table 2 gives MSE and forward time for a batch of 100.

Two things to take from the table. The accuracy claim — 0.0071 MSE, 32% below Radial Field's 0.0104 — and the timing column, where EGNN (0.0062 s) sits within 2× of a plain GNN (0.0032 s) while the spherical-harmonic models, Tensor Field Network and SE(3) Transformer, are 5× to 20× slower. The headline is as much "equivariance this cheap" as "equivariance this accurate".

## Where the bias pays: small data
page: 6
quote: our EGNN benefits from both the high bias of E(n) methods and the flexibility of GNNs
tag: Result
topic: Data efficiency

Sweeping training set size from 100 to 50,000 N-body trajectories (Figure 2) separates three behaviours cleanly:

- **Radial Field**, the most constrained model, is strong when data is scarce and then flattens — its bias is too high to absorb more data.
- **The plain GNN**, the least constrained, is poor at 100 samples because it must learn rotation and translation behaviour from examples, and improves steadily.
- **EGNN** is at or near the top everywhere.

This is the clearest statement of what the symmetry prior buys: not a fixed number of accuracy points, but the removal of a learning task — generalizing over rotations and translations — that the unconstrained model has to spend data on.

## The graph autoencoder makes the same point
page: 7
quote: will remain translation and rotation equivariant to this sampled noise
tag: Result
topic: Data efficiency

The graph autoencoder experiment makes the data-efficiency point from another direction: EGNN reconstructs edges with 0.06% error against the GNN's 1.29% on Community Small, because it is equivariant to the symmetry-breaking noise rather than having to generalize over it.

## What equivariance does not buy
page: 6
quote: the Radial Field algorithm performs well when data is scarce but it is unable to learn the subtleties of the dataset
tag: Caveat
topic: Inductive bias

Equivariance is a **constraint on the hypothesis space**, and the Radial Field row is the cautionary half of that: more symmetry structure is not monotonically better. A constrained model that cannot express the function you need will plateau no matter how much data arrives, and in this paper's own sweep the heavily constrained equivariant baseline ends up worse than an unconstrained GNN once data is plentiful.

Nor does equivariance give you [accuracy by itself](#equivariance-does-not-pick-the-features), [a correct symmetry assumption](#reflection-symmetry-is-a-claim-about-the-problem), or [a measurement of its own contribution](#a-win-does-not-measure-the-symmetry-s-share).

## Equivariance does not pick the features
page: 8
quote: DimeNet++ uses slightly different
tag: Caveat
topic: Inductive bias

On QM9, EGNN beats the higher-order equivariant models (TFN, SE(3)-Transformer) but loses to DimeNet++ on 10 of the 12 properties. DimeNet++'s advantage comes from angular and directional features, not from a stronger symmetry group.

Equivariance fixes how a model behaves under transformations; it says nothing about whether the features are the right ones.

## Reflection symmetry is a claim about the problem
page: 1
quote: SE(3) or when reflections are included E(3)
tag: Caveat
topic: Inductive bias

Baking in reflection symmetry is a claim about the problem, not a free extra. For chiral molecules, where mirror images are genuinely different, full $E(3)$ (reflections included) is the wrong group and $SE(3)$ is right.

## A win does not measure the symmetry's share
page: 8
quote: we outperform other equivariant networks that consider higher order representations
tag: Caveat
topic: Inductive bias

When a complete model wins, the symmetry prior is only one of the things that changed. [The CAPSIF comparison is the cleanest reminder](capsif/#why-the-voxel-win-does-not-settle-the-architecture-question): the equivariant graph model and the rotation-augmented voxel model differ by 430× in parameters as well as in symmetry handling, so neither result isolates equivariance. Augmentation remains a real alternative — it approximates the same invariance at the cost of data and without a guarantee.

## On invariant tasks, EGNN is a GNN that eats distances
page: 8
quote: there is no need to update the particle
tag: Caveat
topic: Scope

On QM9 the coordinate update (eq. 4) is simply **switched off**, which changes how you read those results. Chemical properties are invariant and the atom positions are static; the authors tried it both ways and saw no improvement from keeping it.

What is left, in their own words, is "analogous to a standard GNN where all relative squared norms between pairs of points are inputted to the edge operation". In other words, on the benchmark that gets quoted most often, the paper's signature mechanism is not running, and the model is an invariant message-passing network of the SchNet family. The coordinate update earns its place in the N-body experiment, where the target genuinely is a position.

## The protein papers use EGNN in invariant mode
page: 8
quote: These properties are invariant to translations, rotations and reflections on the atom positions
tag: Context
topic: Scope

The [switched-off coordinate update](#on-invariant-tasks-egnn-is-a-gnn-that-eats-distances) matters when reading the protein papers: [CAPSIF2](capsif2/) predicts a per-residue label, an invariant output on a fixed structure, and DeepGlycanSite does the same. Those are EGNNs used in the invariant mode — the equivariant machinery is there to let 3D geometry into an invariant prediction without choosing a coordinate frame, not to move anything around.
