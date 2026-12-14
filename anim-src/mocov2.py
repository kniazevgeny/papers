# Clip for the MoCo v2 notes. Re-render with: python anim-src/render.py mocov2
# A diagram, not a simulation: MoCo's pipeline with SimCLR's two recipe changes dropped in.
from ssl_common import *

Y = 0.6  # the pipeline's row


def box(lines, x, width, color=INK):
    label = VGroup(*[text(s, 28, color) for s in lines]).arrange(DOWN, buff=0.08)
    return VGroup(RoundedRectangle(corner_radius=0.15, width=width, height=1.25, color=color, stroke_width=4), label).move_to([x, Y, 0])


class Recipe(Scene):
    """The clip in full. The note's caption keeps only what a reader needs not to be misled; the rest is recorded here.

    A diagram, not a simulation. MoCo's pipeline with SimCLR's two recipe changes dropped in: Gaussian blur joins
    the augmentations and an MLP head replaces the linear one. The mechanism stays as it was. The key branch, a
    momentum copy of the encoder and head that fills the queue, is drawn only as the queue.
    """
    def construct(self):
        img = picture([-5.3, Y, 0], HUES[0], 0.9)
        aug, f = box(["crop, color", "gray, flip"], -3.0, 2.0), encoder("f", [-0.95, Y, 0])
        linear, loss = box(["linear", "head"], 0.75, 1.3), box(["InfoNCE"], 3.6, 1.9)
        queue = VGroup(*[Square(0.3, color=TEAL, stroke_width=3) for _ in range(6)]).arrange(RIGHT, buff=0).move_to([3.6, -1.15, 0])
        under = text("queue of keys", 28, TEAL).next_to(queue, DOWN, 0.15)
        flow = VGroup(*[arrow(a.get_right(), b.get_left()) for a, b in ((img, aug), (aug, f), (f, linear), (linear, loss))],
                      arrow(queue.get_top(), loss.get_bottom(), TEAL))
        title = text("MoCo", 38, weight=BOLD).move_to([0, 3.3, 0])
        self.add(img, aug, f, linear, loss, queue, under, flow, title)
        say = captioner(self, "MoCo: a queue of negatives, a linear head")
        self.wait(0.9)

        # SimCLR's two recipe changes (in amber) drop in from above.
        blur = VGroup(text("+ blur", 28, AMBER)).move_to([-3.0, 2.3, 0])
        mlp = box(["MLP", "head"], 0.75, 1.3, AMBER).scale(0.8).move_to([0.75, 2.3, 0])
        self.play(say("take SimCLR's recipe: blur, an MLP head"), FadeIn(blur), FadeIn(mlp), run_time=0.6)
        self.wait(0.3)
        grown = box(["crop, color", "gray, flip"], -3.0, 2.0)
        grown[0].stretch_to_fit_height(1.6)
        grown[1].shift(0.17 * UP)
        self.play(Transform(aug, grown), blur.animate.move_to([-3.0, Y - 0.52, 0]), run_time=0.7)
        self.play(FadeOut(linear), mlp.animate.scale(1.25).move_to(linear), run_time=0.7)
        v2 = text("MoCo v2", 38, weight=BOLD).move_to(title)
        self.play(say("keep MoCo's queue: no big batch needed"), FadeOut(title), FadeIn(v2),
                  Indicate(queue, color=TEAL, scale_factor=1.15), run_time=0.9)
        self.wait(1.6)
        # Back to the first frame.
        self.play(say("MoCo: a queue of negatives, a linear head"), FadeOut(blur), FadeOut(mlp), FadeIn(linear),
                  Transform(aug, box(["crop, color", "gray, flip"], -3.0, 2.0)), FadeOut(v2), FadeIn(title), run_time=0.6)
