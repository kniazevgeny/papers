# Clips for the MoCo notes. Re-render with: python anim-src/render.py moco
# Queue: a toy queue of 6 batches x 4 keys (the paper: 65,536 keys at batch 256), at made-up places on the circle.
# Momentum: encoder weights drawn as a 2D point. The query encoder's path is made up (a slow drift plus step-to-step
# noise); the key encoder is its moving average, computed with each m.
from ssl_common import *

GRAY = "#b5b1a7"  # keys of images we don't follow


class Queue(Scene):
    """The clip in full. The note's caption keeps only what a reader needs not to be misled; the rest is recorded here.

    A toy queue of 6 batches with 4 keys each (the paper: 65,536 keys at batch 256, so 256 batches), at made-up
    places on the circle. One image per batch is followed in its own hue; the rest are gray. Each step the key
    encoder's outputs for the new batch go in and the oldest batch comes out. The query, the followed image's other
    view, is contrasted with its own key and with the queued keys, so this step's positive key is a negative for the
    next six steps' queries.
    """
    def construct(self):
        n, b, cw = 6, 4, 1.45  # batches in the queue, keys per batch, cell width
        angles = np.random.default_rng(2).uniform(0, 360, (n, b))
        ring_c, r = np.array([0, -0.75, 0]), 1.6
        at = lambda deg: ring_c + r * np.array([np.cos(np.radians(deg)), np.sin(np.radians(deg)), 0])
        slot = lambda j: np.array([(j - (n - 1) / 2) * cw, 2.15, 0])  # j = 0 oldest ... n - 1 newest

        def batch(s):
            """Batch s (mod n): one followed image, in its hue, and three others in gray. Its cell and its keys on the ring."""
            hues = [HUES[s % n]] + [GRAY] * (b - 1)
            cell = VGroup(RoundedRectangle(corner_radius=0.12, width=cw - 0.15, height=0.62, color=LINE, stroke_width=3),
                          VGroup(*[dot(ORIGIN, h) for h in hues]).arrange(RIGHT, buff=0.14))
            return cell, VGroup(*[dot(at(a), h) for a, h in zip(angles[s % n], hues)])

        def query(s):  # the followed image's other view, encoded by the query encoder, next to its positive key
            a = angles[s % n][0] + 14
            out = ring_c + (r + 0.62) * np.array([np.cos(np.radians(a)), np.sin(np.radians(a)), 0])
            return VGroup(dot(at(a), HUES[s % n]).scale(1.25).set_stroke(INK, 3), text("query", 26).move_to(out))

        f = encoder("f", [4.3, -0.75, 0], TEAL, 0.9)
        self.add(ring(ring_c, r), f, text("key encoder", 26, TEAL).next_to(f, DOWN, 0.15),
                 arrow(f.get_top(), slot(n - 1) + [0.4, -0.38, 0], TEAL), text("queue", 32, weight=BOLD).move_to([0, 3.25, 0]),
                 text("oldest", 26, MUTED).move_to(slot(0) + [0, 0.62, 0]), text("newest", 26, MUTED).move_to(slot(n - 1) + [0, 0.62, 0]))
        cells, keys = [], []
        for s in range(n):  # the queue as it stands after step n - 1, which is also where the loop ends
            c, k = batch(s)
            cells.append(c.move_to(slot(s)))
            keys.append(k)
        q = query(n - 1)
        self.add(*cells, *keys, q)
        say = captioner(self, "each step, this batch's keys go in")
        for s in range(n, 2 * n):
            c, k = batch(s)
            c.move_to(slot(n - 1))
            new_q = query(s)
            anims = [FadeOut(cells[0], shift=cw * LEFT), FadeOut(keys[0]), *[m.animate.move_to(slot(j)) for j, m in enumerate(cells[1:])],
                     FadeIn(c, shift=cw * LEFT), FadeIn(k), FadeOut(q), FadeIn(new_q)]
            if s == n + 2:
                anims.append(say("and the oldest batch's keys come out"))
            if s == n + 4:
                anims.append(say("the query is compared with all of them"))
            self.play(*anims, run_time=0.7)
            cells, keys, q = cells[1:] + [c], keys[1:] + [k], new_q
            self.wait(0.6)
        self.play(say("each step, this batch's keys go in"), run_time=0.3)


class Momentum(Scene):
    """The clip in full. The note's caption keeps only what a reader needs not to be misled; the rest is recorded here.

    Encoder weights drawn as a 2D point. The query encoder's path is made up: a slow drift plus step-to-step noise
    standing in for SGD's jitter. The key encoder is computed from it with the update above. Amber marks are where
    the key encoder was when each batch now in the queue was encoded, one mark per 32 of the last 256 steps. At m =
    0 the key encoder is the query encoder, so the queued keys come from encoders scattered by the noise. At m =
    0.999 it trails about 1,000 steps behind and the noise averages out, so the marks sit on one short, smooth
    stretch. How much that matters in a real network depends on how noisy its weights are, which this drawing does
    not know.
    """
    def construct(self):
        rng = np.random.default_rng(4)
        t0, T = 4000, 600  # steps run before the clip starts (so the moving average has caught up), steps shown
        t = np.arange(-t0, T)
        drift = np.stack([1.75 + 0.0026 * (t - T), 0.5 * np.sin(TAU * t / 1500) - 0.2], 1)  # the moving average trails it by ~1/(1 - m) steps
        noise = np.zeros_like(drift)
        for i in range(1, len(noise)):  # step-to-step noise around the drift
            noise[i] = 0.8 * noise[i - 1] + 0.15 * rng.standard_normal(2)
        theta_q = drift + noise

        def ema(m):
            out = theta_q.copy()
            for i in range(1, len(out)):
                out[i] = m * out[i - 1] + (1 - m) * theta_q[i]
            return out[t0:]

        queue = np.arange(0, 256, 32)  # one mark per 32 steps: the encoders behind the last 256 steps' keys
        panels = [(-3.0, "m = 0", ema(0.0)), (3.0, "m = 0.999", ema(0.999))]
        spread_of = lambda k, t: k[t - queue].std(0).sum()
        assert spread_of(panels[0][2], T - 1) > 2 * spread_of(panels[1][2], T - 1), [spread_of(p[2], T - 1) for p in panels]

        k = ValueTracker(256)
        now = lambda: int(k.get_value())
        pt = lambda x, p: np.array([x + p[0], 0.4 + p[1], 0])  # panel x, weights -> scene
        for x, name, key in panels:
            trail = always_redraw(lambda x=x: VMobject(color=MUTED, stroke_width=2.5).set_points_as_corners(
                [pt(x, p) for p in theta_q[t0 + now() - 40:t0 + now() + 1]]))
            marks = always_redraw(lambda x=x, key=key: VGroup(*[dot(pt(x, key[now() - j]), AMBER).scale(0.8) for j in queue]))
            self.add(trail, marks, always_redraw(lambda x=x: dot(pt(x, theta_q[t0 + now()]), INK)),
                     always_redraw(lambda x=x, key=key: dot(pt(x, key[now()]), TEAL).scale(1.3)),
                     RoundedRectangle(corner_radius=0.25, width=5.6, height=4.6, color=LINE, stroke_width=3).move_to([x, 0.55, 0]),
                     text(name, 36, weight=BOLD).move_to([x, 3.3, 0]))
        legend = VGroup(*[VGroup(dot(ORIGIN, c), text(s, 26, MUTED)).arrange(RIGHT, buff=0.12)
                          for c, s in [(INK, "query encoder"), (TEAL, "key encoder"), (AMBER, "made the queued keys")]]).arrange(RIGHT, buff=0.5)
        self.add(legend.move_to([0, -2.6, 0]))
        say = captioner(self, "key encoder: a moving average of the query encoder")
        self.wait(0.6)
        self.play(k.animate.set_value(256 + 120), rate_func=linear, run_time=1.6)
        self.play(say("m = 0: the queued keys come from scattered encoders"), k.animate.set_value(256 + 240), rate_func=linear, run_time=1.6)
        self.play(say("m = 0.999: it lags and smooths, its keys agree"), k.animate.set_value(T - 1), rate_func=linear, run_time=1.4)
        self.wait(1.2)
        self.play(say("key encoder: a moving average of the query encoder"), k.animate.set_value(256), run_time=0.6)
        self.wait(0.2)  # end exactly on the first frame
