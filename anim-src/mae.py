# Clip for the MAE notes. Re-render with: python anim-src/render.py mae
# A made-up abstract image in 8 x 8 flat-colored patches (the paper: 14 x 14 of a 224-pixel photo).
# The "reconstruction" is a smoothing of the visible patches' colors, not the output of a model.
import numpy as np
from manim import *

INK, MUTED, LINE = "#1d1d1f", "#6e6b63", "#d9d6ce"
AMBER, TEAL, GREEN, INDIGO = "#e0b000", "#22a39f", "#3fae4f", "#5b66f1"  # Core idea, Method, Result, Context
MASK = "#e4e2dc"  # the one shared, learned mask token
FONT = "Helvetica Neue"

G, P = 8, 0.46  # patches per side, patch pitch in scene units
cy, cx = np.mgrid[:G, :G] + 0.5
sky = [interpolate_color(ManimColor(INDIGO), ManimColor(TEAL), y / G) for y in cy.flatten()]
sun = np.hypot(cx - 5.2, cy - 2.8).flatten() < 1.9
hill = (cy > 6.2 - 0.35 * cx).flatten()
COLORS = [AMBER if s else GREEN if h else c for s, h, c in zip(sun, hill, sky)]
VISIBLE = np.sort(np.random.default_rng(3).permutation(G * G)[: G * G // 4])  # keep a random 25%


def guess():
    """Each patch: a Gaussian-weighted mean of the visible patches' colors."""
    rgb = np.array([ManimColor(c).to_rgb() for c in COLORS])
    pos = np.stack([cx.flatten(), cy.flatten()], 1)
    w = np.exp(-((pos[:, None] - pos[VISIBLE][None]) ** 2).sum(-1) / 2.0)
    return [ManimColor.from_rgb(w[k] @ rgb[VISIBLE] / w[k].sum()) for k in range(G * G)]


def text(s, size=34, color=INK, **kw):
    return Text(s, font=FONT, font_size=size, color=color, **kw)


def patch(color):
    return Square(P * 0.9, stroke_width=0).set_fill(color, 1)


def spot(k, at):  # center of patch k in a grid centered at `at`
    return at + P * np.array([cx.flat[k] - G / 2, G / 2 - cy.flat[k], 0])


IMG, ENC, DEC = np.array([-3.8, 0.6, 0]), np.array([0, 0.6, 0]), np.array([3.8, 0.6, 0])


class Masking(Scene):
    """The clip in full. The note's caption keeps only what a reader needs not to be misled; the rest is recorded here.

    A made-up abstract image in 64 patches, not 196. A random 75% are hidden, and the encoder gets only the visible
    16, with no mask tokens. The decoder puts the encoded tokens back in place, adds the shared mask token at each
    hidden position, and predicts pixels there. The prediction drawn here is just a smoothing of the visible colors,
    not a model's output, and the position embeddings are not shown.
    """
    def construct(self):
        image = VGroup(*[patch(c).move_to(spot(k, IMG)) for k, c in enumerate(COLORS)])
        heads = VGroup(*[text(s, 32, MUTED).move_to(at + 2.35 * UP) for s, at in [("image", IMG), ("encoder", ENC), ("decoder", DEC)]])
        enc_box = RoundedRectangle(corner_radius=0.2, width=2.25, height=2.25, color=TEAL, stroke_width=4).move_to(ENC)
        dec_box = RoundedRectangle(corner_radius=0.2, width=G * P + 0.3, height=G * P + 0.3, color=TEAL, stroke_width=4).move_to(DEC)
        caption = [text("a made-up image in 64 patches").move_to([0, -2.7, 0])]
        self.add(image, heads[0], caption[0])
        self.wait(0.8)

        def say(s):  # cross-fade, so one caption's letters never morph into the next one's
            old, caption[0] = caption[0], text(s).move_to(caption[0])
            return AnimationGroup(FadeOut(old), FadeIn(caption[0]))

        hidden = [k for k in range(G * G) if k not in VISIBLE]
        self.play(say("hide 75% of them at random"), *[image[k].animate.set_fill(MASK, 1) for k in hidden], run_time=0.9)
        self.wait(0.3)

        # The visible quarter, packed into a 4 x 4 block: all the encoder ever gets.
        tokens = VGroup(*[image[k].copy() for k in VISIBLE])
        packed = VGroup(*[patch(COLORS[k]) for k in VISIBLE]).arrange_in_grid(4, 4, buff=0.05).move_to(ENC)
        self.play(say("the encoder sees only the visible 16"), FadeIn(heads[1]), Create(enc_box),
                  *[t.animate.move_to(q) for t, q in zip(tokens, packed)], run_time=1.0)
        self.wait(0.4)

        masks = VGroup(*[patch(MASK).move_to(spot(k, DEC)) for k in hidden])
        self.play(say("decoder: tokens back in place, plus mask tokens"), FadeIn(heads[2]), Create(dec_box), FadeIn(masks),
                  *[t.animate.move_to(spot(k, DEC)) for t, k in zip(tokens, VISIBLE)], run_time=1.0)
        self.wait(0.3)

        fill = guess()
        self.play(say("it predicts the pixels of the hidden 75%"), *[m.animate.set_fill(fill[k], 1) for m, k in zip(masks, hidden)], run_time=0.9)
        self.wait(1.6)
        # Back to the first frame, so the loop has no jump.
        self.play(say("a made-up image in 64 patches"), *[image[k].animate.set_fill(COLORS[k], 1) for k in hidden],
                  *[FadeOut(m) for m in (heads[1], heads[2], enc_box, dec_box, masks, tokens)], run_time=0.6)
