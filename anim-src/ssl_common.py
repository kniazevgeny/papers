# Shared by the self-supervised clips (simclr, moco, mocov2, byol, simsiam): one look and one toy.
# Embeddings are points on a circle, since all five methods L2-normalize them. Each image has one hue, and its two
# views share it. No Scene classes here, so render.py only renders the scenes of the paper it is given.
import numpy as np
from manim import *

INK, MUTED, LINE = "#1d1d1f", "#6e6b63", "#d9d6ce"
AMBER, TEAL, GREEN, INDIGO, ROSE, VIOLET = "#e0b000", "#22a39f", "#3fae4f", "#5b66f1", "#e15c75", "#8a63c7"
HUES = [INDIGO, AMBER, TEAL, ROSE, GREEN, VIOLET]  # one per toy image
FONT = "Helvetica Neue"


def text(s, size=32, color=INK, **kw):
    return Text(s, font=FONT, font_size=size, color=color, **kw)


def captioner(scene, first, y=-3.35):
    """Adds a caption line; the returned say(s) cross-fades it, so one caption's letters never morph into the next one's."""
    caption = [text(first).move_to([0, y, 0])]
    scene.add(caption[0])

    def say(s):
        old, caption[0] = caption[0], text(s).move_to([0, y, 0])
        return AnimationGroup(FadeOut(old), FadeIn(caption[0]))
    return say


def ring(center, r=1.9):
    return Circle(r, color=LINE, stroke_width=4).move_to(center)


def on_ring(center, z, r=1.9):
    """Where the embedding z (2D, any length) sits on a ring: its direction, which is all the normalized loss sees."""
    return np.asarray(center) + r * np.array([*(z / np.linalg.norm(z)), 0])


def dot(at, color, hollow=False):
    d = Dot(at, radius=0.13, color=color)
    return d.set_fill(opacity=0).set_stroke(color, 4) if hollow else d


def encoder(label, at, color=INK, width=1.0):
    """The encoder icon: a trapezoid narrowing left to right, its name inside."""
    box = Polygon([-width / 2, 0.55, 0], [width / 2, 0.3, 0], [width / 2, -0.3, 0], [-width / 2, -0.55, 0], color=color, stroke_width=4)
    return VGroup(box, text(label, 30, color)).move_to(at)


def arrow(a, b, color=MUTED):
    return Arrow(a, b, buff=0.12, color=color, stroke_width=4, max_tip_length_to_length_ratio=0.2, max_stroke_width_to_length_ratio=10)


def picture(at, hue, size=1.4, crop=False, recolor=False):
    """A schematic photo, a sun over a hill, framed in its image's hue. crop zooms in on the hill, recolor shifts the colors."""
    s = size / 2
    sun = Circle(0.42 * s).move_to([0.4 * s, 0.4 * s, 0])
    hill = Polygon([-1.2 * s, -s, 0], [-0.2 * s, 0.25 * s, 0], [1.2 * s, -s, 0])
    if crop:
        VGroup(sun, hill).scale(1.9, about_point=[-0.3 * s, -0.5 * s, 0])
    frame = Square(size)
    fills = ("#9db4d6", "#c58bb0") if recolor else ("#f2a65a", "#86a98a")
    parts = [Intersection(m, frame).set_fill(c, 1).set_stroke(width=0) for m, c in zip((sun, hill), fills)]
    return VGroup(*parts, frame.set_stroke(hue, 6)).shift(at)


# ---- The toy: six "images" on a circle in a 2D input space, a linear encoder z = W [x, y, 1] into 2D ----
# Views are the image plus Gaussian noise (standing in for augmentation). Training runs real gradient steps,
# taken by central differences on the actual loss, so stop-gradient is literally "this input is held fixed".
N_IMG, NOISE, LR = 6, 0.3, 0.1
_a = np.arange(N_IMG) * TAU / N_IMG + 0.3
X = np.stack([np.cos(_a), np.sin(_a), np.ones(N_IMG)], 1)
W0 = np.array([[0.8, -0.08, 0.59], [0.12, 0.8, 0.25]])  # a lopsided start: the bias tilts every point toward one side


def unit(z):
    return z / np.linalg.norm(z, axis=-1, keepdims=True)


def view_pair(rng):
    v = np.repeat(X[None], 2, 0)
    v[..., :2] += NOISE * rng.standard_normal((2, N_IMG, 2))
    return v


SHOWN = view_pair(np.random.default_rng(7))  # the two views drawn for each image: fixed, so the dots don't flicker


def grad(f, p, eps=1e-6):
    g = np.zeros_like(p)
    for i in np.ndindex(p.shape):
        d = np.zeros_like(p)
        d[i] = eps
        g[i] = (f(p + d) - f(p - d)) / (2 * eps)
    return g


def cos_loss(p, t):
    """|unit(p) - unit(t)|^2 = 2 - 2 cos, averaged over images: BYOL's loss, and SimSiam's up to a constant and a factor."""
    return ((unit(p) - unit(t)) ** 2).sum(-1).mean()


def nt_xent(z, temp):
    """SimCLR's loss over 2N views (rows 0..N-1 view one, N..2N-1 view two): each view picks its sibling from the rest."""
    u = unit(z)
    s = u @ u.T / temp
    np.fill_diagonal(s, -np.inf)
    n = len(z) // 2
    pos = np.r_[np.arange(n, 2 * n), np.arange(n)]
    return (np.log(np.exp(s).sum(1)) - s[np.arange(2 * n), pos]).mean()


# The clips use one seed. Over seeds 0-9 (240 steps, NT-Xent 150): "naive" and "nostop" reach one point (std < 0.02)
# in 7 of 10 and stay spread otherwise; "byol" and "simsiam" never fall below std 0.23, but end bunched to one side
# (std < 0.4) in 1 and 5 of 10; "ntxent" ends evenly spread in 9 of 10. Seed 5 shows each method's usual outcome.
SEED = 5


def train(kind, steps, seed=SEED, tau=0.99, temp=0.2):
    """Encoder weights after every step, and the target's for "byol". kind: "ntxent", "naive" (positives only, gradient
    through both views), "byol" (predictor + EMA target, stop-grad), "simsiam" (predictor + stop-grad), "nostop" (predictor, no stop-grad)."""
    rng = np.random.default_rng(seed)
    W, P, Wt = W0.copy(), np.eye(2), W0.copy()
    out = [(W.copy(), Wt.copy())]
    for _ in range(steps):
        v = view_pair(rng)
        if kind == "ntxent":
            W = W - LR * grad(lambda w: nt_xent(np.concatenate(v) @ w.T, temp), W)
        elif kind == "naive":
            W = W - LR * grad(lambda w: 2 * cos_loss(v[0] @ w.T, v[1] @ w.T), W)
        else:
            def loss(w, p, wt):  # symmetrized: each view takes a turn on the predictor side
                return sum(cos_loss(a @ w.T @ p.T, b @ wt.T) for a, b in ((v[0], v[1]), (v[1], v[0])))
            fixed = Wt if kind == "byol" else W  # the target branch's weights, held constant (stop-gradient)
            gW = grad(lambda w: loss(w, P, w if kind == "nostop" else fixed), W)
            P = P - LR * grad(lambda p: loss(W, p, fixed), P)
            W = W - LR * gW
            Wt = tau * Wt + (1 - tau) * W
        out.append((W.copy(), Wt.copy()))
    return out


def view_dots(center, W):
    """Both drawn views of every image, on a ring centered at center: image i's two dots in HUES[i]."""
    return VGroup(*[dot(on_ring(center, SHOWN[v, i] @ W.T), HUES[i]) for v in (0, 1) for i in range(N_IMG)])


def outcomes(kind, steps=240):
    """The final spread for seeds 0-9: what the captions' seed counts are asserted against."""
    return np.array([spread(train(kind, steps, seed=s)[-1][0]) for s in range(10)])


def spread(W):
    """Standard deviation of the normalized outputs over the six images, averaged over the two coordinates (SimSiam's
    collapse diagnostic). Points spread evenly round a circle give 0.71, one shared point gives 0."""
    return unit(X @ W.T).std(0).mean()
