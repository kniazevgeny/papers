# Clips for the SimCLR notes. Re-render with: python anim-src/render.py simclr
# TwoViews trains the shared toy (ssl_common.py: six made-up images, a 2D linear encoder, noise for augmentation)
# with real gradient steps on NT-Xent. Temperature computes the loss's softmax weights for fixed made-up points.
from ssl_common import *

RING = np.array([3.2, 0.3, 0])


class TwoViews(Scene):
    """The clip in full. The note's caption keeps only what a reader needs not to be misled; the rest is recorded here.

    A toy, shared by the clips in this series: six made-up images, a linear map into 2D as the encoder, and Gaussian
    noise in place of augmentation (the photo, crop and color views are only schematic). Every embedding is a
    direction, a point on the circle, and an image's two views share its hue. The dots move by real gradient steps
    on NT-Xent at τ = 0.2, with the rest of the batch as the only negatives. The toy cannot undo noise in its own
    input, so siblings end up neighbors rather than one point, while the six images spread evenly round the circle.
    """
    def construct(self):
        img = picture([-4.7, 0.3, 0], HUES[0])
        self.add(img, ring(RING))
        say = captioner(self, "one image, two random views")
        self.wait(0.6)

        crop, color = picture([-2.6, 1.45, 0], HUES[0], 1.2, crop=True), picture([-2.6, -0.85, 0], HUES[0], 1.2, recolor=True)
        names = VGroup(text("crop", 28, MUTED).next_to(crop, UP, 0.15), text("color", 28, MUTED).next_to(color, DOWN, 0.15))
        splits = VGroup(*[arrow(img.get_right(), v.get_left()) for v in (crop, color)])
        self.play(*[FadeIn(m) for m in (crop, color, names, splits)], run_time=0.8)

        f = encoder("f", [-0.4, 0.3, 0])
        steps = train("ntxent", 150)
        first = view_dots(RING, W0)
        ins = VGroup(*[arrow(v.get_right(), f.get_left()) for v in (crop, color)], arrow(f.get_right(), RING + [-2.0, 0, 0]))
        self.play(say("one encoder: two points of one hue"), FadeIn(f), FadeIn(ins), FadeIn(first[0]), FadeIn(first[N_IMG]), run_time=0.8)
        self.wait(0.5)
        others = VGroup(*[d for k, d in enumerate(first) if k % N_IMG])
        self.play(say("the other images in the batch"), FadeIn(others), run_time=0.6)
        self.wait(0.3)

        k = ValueTracker(0)
        moving = always_redraw(lambda: view_dots(RING, steps[int(k.get_value())][0]))
        self.remove(others, *first)
        self.add(moving)
        assert spread(steps[-1][0]) > 0.69, spread(steps[-1][0])  # evenly round the circle (0.71)
        self.play(say("siblings stay close, the batch spreads out"), k.animate.set_value(len(steps) - 1), run_time=2.4)
        self.wait(1.2)
        # Back to the first frame.
        self.play(say("one image, two random views"), *[FadeOut(m) for m in (crop, color, names, splits, f, ins, moving)], run_time=0.6)


class Temperature(Scene):
    """The clip in full. The note's caption keeps only what a reader needs not to be misled; the rest is recorded here.

    Made-up positions: an anchor view, its sibling, and the six views of three other images (N = 4, so 2(N − 1) = 6
    negatives). Line width is each negative's softmax weight as a share of all six, which sets how hard the gradient
    pushes the anchor away from it. The closest negative takes 47% of the push at τ = 0.5 and 93% at τ = 0.1. The
    numbers belong to these positions, not to a trained model.
    """
    def construct(self):
        c, r = np.array([-2.6, 0.25, 0]), 2.3
        at = lambda deg: c + r * np.array([np.cos(np.radians(deg)), np.sin(np.radians(deg)), 0])
        # One anchor view, its sibling, and the six views of three other images: the 2(N - 1) negatives for N = 4.
        anchor, sibling = 90, 68
        negs = [(124, HUES[1]), (146, HUES[1]), (18, HUES[2]), (-14, HUES[2]), (-105, HUES[3]), (-140, HUES[3])]

        def shares(temp):
            """Each negative's softmax weight in the anchor's loss, as a share of all the negatives' weight. The gradient pushes
            the anchor away from each negative in proportion to this weight."""
            sims = np.cos(np.radians([d - anchor for d, _ in negs]))
            w = np.exp(sims / temp)
            return w / w.sum()

        hot, cold = shares(0.5), shares(0.1)
        assert np.argmax(cold) == 0 and (round(100 * hot[0]), round(100 * cold[0])) == (47, 93), (hot[0], cold[0])
        temp = ValueTracker(np.log(0.5))  # morph tau on a log scale
        tau = lambda: np.exp(temp.get_value())
        lines = always_redraw(lambda: VGroup(*[Line(at(anchor), at(d), color=h, stroke_width=2 + 16 * s)
                                               for (d, h), s in zip(negs, shares(tau()))]).set_z_index(-1))
        self.add(ring(c, r), lines, dot(at(anchor), HUES[0]).scale(1.3), dot(at(sibling), HUES[0]),
                 *[dot(at(d), h) for d, h in negs], text("anchor", 28, HUES[0]).next_to(at(anchor), UP, 0.2))
        self.add(always_redraw(lambda: text(f"τ = {tau():.2f}", 44, weight=BOLD).move_to([3.4, 1.4, 0])),
                 text("share of the push from", 30, MUTED).move_to([3.4, 0.4, 0]), text("the closest negative", 30, MUTED).move_to([3.4, -0.1, 0]),
                 always_redraw(lambda: text(f"{100 * shares(tau())[0]:.0f}%", 44, HUES[1], weight=BOLD).move_to([3.4, -0.9, 0])))
        say = captioner(self, "line width: how hard each negative pushes")
        self.wait(1.0)
        self.play(temp.animate.set_value(np.log(0.1)), run_time=2.0)
        self.play(say("small τ: the closest negatives dominate"), run_time=0.5)
        self.wait(1.8)
        self.play(temp.animate.set_value(np.log(0.5)), say("line width: how hard each negative pushes"), run_time=1.4)
        self.wait(0.6)
