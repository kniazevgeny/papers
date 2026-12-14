# Clip for the EGNN notes. Re-render with: python anim-src/render.py egnn
# One toy layer (eqs. 3-6) on four 2D points, updating node i only. The functions phi_e, phi_x and phi_h
# are made up, not trained networks; only the structure (what each one reads) follows the paper.
import numpy as np
from manim import *

INK, MUTED, LINE = "#1d1d1f", "#6e6b63", "#d9d6ce"
AMBER, TEAL, INDIGO = "#e0b000", "#22a39f", "#5b66f1"  # Core idea, Method, Context
FONT = "Helvetica Neue"

CENTER = np.array([0, 0.4, 0])
X = np.array([(-0.3, -0.2), (-2.3, 1.1), (1.7, 1.5), (0.6, -2.0)])  # node i first, then its three neighbors j
X = 1.15 * (X - X.mean(0))  # centered, so the turn stays in frame
H = np.array([0.15, 0.9, 0.35, 0.6])  # one scalar feature per node, drawn as a fill shade
C = 1 / (len(X) - 1)  # the paper's C = 1/(M - 1)


def text(s, size=32, color=INK, **kw):
    return Text(s, font=FONT, font_size=size, color=color, **kw)


def layer(x):
    """Toy EGCL for node i = 0: messages from features and squared distance, coordinates along x_i - x_j."""
    d2 = ((x[0] - x[1:]) ** 2).sum(1)
    m = (0.1 * H[0] + H[1:]) * np.exp(-d2 / 8)  # phi_e(h_i, h_j, d2)
    steps = C * (x[0] - x[1:]) * (9 * m - 1.8)[:, None]  # phi_x(m): positive pushes away, negative pulls in
    h = min(1, 0.3 * H[0] + m.sum())  # phi_h(h_i, m_i)
    return steps, x[0] + steps.sum(0), h


def rot(a):
    return np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]])  # row vectors times this turn by a


_, out0, h0 = layer(X)
for a in (1.0, 2.5):  # the claim the clip makes: the feature is unchanged and x_i' turns with the input
    _, out, h = layer(X @ rot(a))
    assert np.isclose(h, h0) and np.allclose(out, out0 @ rot(a))


def p3(p):
    return np.array([*p, 0]) + CENTER


def shade(h):
    return interpolate_color(ManimColor("#eef0fe"), ManimColor(INDIGO), h)


def node(p, h, label):
    dot = Circle(0.34, color=INK, stroke_width=3).set_fill(shade(h), 1).move_to(p3(p))
    return VGroup(dot, text(label, 30, INK).move_to(dot))


class MessagePassing(Scene):
    """The clip in full. The note's caption keeps only what a reader needs not to be misled; the rest is recorded here.

    One layer on four made-up 2D nodes, shown for node i only (in the layer every node updates at once). Each
    neighbor's message is computed from both nodes' features and their squared distance; the summed messages and i's
    old feature give its new one (its shade). Then i moves by a weighted sum of steps along xᵢ − xⱼ (teal, the sum
    in black). The three learned functions are made-up stand-ins. Rotating the input leaves the new feature
    unchanged and turns i's update with it.
    """
    def construct(self):
        angle = ValueTracker(0)
        x = lambda: X @ rot(angle.get_value())
        edges = always_redraw(lambda: VGroup(*[Line(p3(x()[0]), p3(p), color=LINE, stroke_width=4) for p in x()[1:]]).set_z_index(-2))
        js = always_redraw(lambda: VGroup(*[node(p, h, "j") for p, h in zip(x()[1:], H[1:])]))
        ghost = always_redraw(lambda: DashedVMobject(Circle(0.34, color=MUTED, stroke_width=3), num_dashes=12).move_to(p3(x()[0])))
        i_node = node(X[0], H[0], "i")
        caption = [text("one layer, seen from node i", 34).move_to([0, -3.3, 0])]
        self.add(edges, js, i_node, caption[0])
        self.wait(0.6)

        def say(s):  # cross-fade the caption; a Transform would morph one string's letters into the other's
            old, caption[0] = caption[0], text(s, 34).move_to(caption[0])
            return AnimationGroup(FadeOut(old), FadeIn(caption[0]))

        # Messages: each neighbor sends one, computed from both features and the squared distance.
        pulses = [Dot(p3(p), radius=0.11, color=AMBER).set_z_index(-1) for p in X[1:]]
        self.play(say("messages: features + distance²"), *[MoveAlongPath(d, Line(p3(p), p3(X[0]))) for d, p in zip(pulses, X[1:])],
                  rate_func=linear, run_time=1.1)
        self.remove(*pulses)
        self.play(say("summed: new feature for i"), i_node[0].animate.set_fill(shade(h0), 1), run_time=0.5)

        # Coordinates: one step along each x_i - x_j, scaled by phi_x(m_ij), then their sum.
        def arrows():
            steps, out, _ = layer(x())
            parts = VGroup(*[Arrow(p3(x()[0]), p3(x()[0] + s), buff=0, color=TEAL, stroke_width=4, max_tip_length_to_length_ratio=0.3) for s in steps]).set_z_index(1)
            return VGroup(parts, Arrow(p3(x()[0]), p3(out), buff=0, color=INK, stroke_width=7, max_tip_length_to_length_ratio=0.25).set_z_index(-1))  # i lands on its tip
        moves = arrows()
        self.add(ghost)
        self.play(say("i moves along the lines to its neighbors"), LaggedStart(*[GrowArrow(a) for a in moves[0]], lag_ratio=0.3), run_time=0.8)
        self.play(GrowArrow(moves[1]), i_node.animate.move_to(p3(out0)), run_time=0.7)
        self.wait(0.5)

        # Rotate the input and recompute the layer from scratch every frame.
        self.remove(*moves[0], moves[1])  # GrowArrow added each arrow on its own
        moves = always_redraw(arrows)
        i_node.add_updater(lambda m: m.move_to(p3(layer(x())[1])))
        self.add(moves, i_node)
        self.play(say("rotate input: same feature, i turns with it"), angle.animate.set_value(TAU), rate_func=smooth, run_time=3.2)
        i_node.clear_updaters()
        # Back to the first frame, so the loop has no jump.
        self.play(FadeOut(moves), FadeOut(ghost), Transform(i_node, node(X[0], H[0], "i")), say("one layer, seen from node i"), run_time=0.6)
