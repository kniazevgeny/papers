# Clips for the CAPSIF notes. Re-render all three with: python anim-src/render.py capsif
# Everything here is a toy: a made-up 2D pocket and made-up predictions, not a real structure and
# not data from the paper. Colors are the note kinds in lib.js.
import numpy as np
from manim import *

INK, MUTED, LINE = "#1d1d1f", "#6e6b63", "#d9d6ce"
AMBER, TEAL, GREEN, INDIGO = "#e0b000", "#22a39f", "#3fae4f", "#5b66f1"  # Core idea, Method, Result, Context
FONT = "Helvetica Neue"

CELL, SIDE = 0.55, 8  # the grid: cell size in scene units, cells per side
CUTOFF = 1.3  # graph edges join residues closer than this
LEFT_C, RIGHT_C = np.array([-3, 0.45, 0]), np.array([3, 0.45, 0])  # panel centers
POCKET = np.array([  # one point per residue, around an open cavity
    (-1.55, 0.95), (-0.75, 1.50), (0.20, 1.62), (1.10, 1.25), (1.68, 0.42),
    (-1.72, -0.05), (-1.30, -0.95), (-0.45, -1.58), (0.55, -1.50), (1.35, -0.85),
    (-0.60, 0.35), (-0.15, -0.60), (0.75, -0.40),
])
EDGES = [(i, j) for i in range(len(POCKET)) for j in range(i) if np.linalg.norm(POCKET[i] - POCKET[j]) < CUTOFF]


def text(s, size=32, color=INK, **kw):
    return Text(s, font=FONT, font_size=size, color=color, **kw)


def residues(center):
    return VGroup(*[Dot([x, y, 0], radius=0.13, color=INK) for x, y in POCKET]).shift(center)


def grid(center):
    cells = VGroup(*[Square(CELL, stroke_color=LINE, stroke_width=1.5) for _ in range(SIDE * SIDE)])
    return cells.arrange_in_grid(SIDE, SIDE, buff=0).move_to(center).set_z_index(-1)


def cell_of(cells, point):
    """The grid cell that holds a point (points stay inside the grid in these scenes)."""
    col, row = np.floor((point - cells.get_corner(UL))[:2] / [CELL, -CELL]).astype(int)
    return cells[row * SIDE + col]


def edges(dots):
    return VGroup(*[Line(dots[i].get_center(), dots[j].get_center(), color=INK, stroke_width=2.5) for i, j in EDGES]).set_z_index(-1)


def headers():
    return VGroup(text("Voxel grid", 34, weight=BOLD).move_to([-3, 3.4, 0]), text("Graph", 34, weight=BOLD).move_to([3, 3.4, 0]))


class VoxelVsGraph(Scene):
    """The clip in full. The note's caption keeps only what a reader needs not to be misled; the rest is recorded here.

    The same made-up 2D pocket, seen both ways. CAPSIF:V places each residue, by its Cβ atom (Cα for glycine), in a
    2 Å voxel of a 3D grid; CAPSIF:G links residues within 12 Å of each other. Sizes here are schematic.
    """
    def construct(self):
        mid = (LEFT_C + RIGHT_C) / 2
        left, right = residues(mid), residues(mid)
        caption = text("A toy pocket: one point per residue").move_to([0, -3.0, 0])
        self.add(left, right, caption)
        self.wait(0.8)

        cells, heads = grid(LEFT_C), headers()
        self.play(left.animate.move_to(LEFT_C), right.animate.move_to(RIGHT_C), FadeOut(caption), FadeIn(heads), run_time=0.9)
        self.play(FadeIn(cells), run_time=0.6)

        homes = [cell_of(cells, d.get_center()) for d in left]
        assert len({id(c) for c in homes}) == len(left), "two toy residues share a cell"
        snapped = text("position rounded to a cell").move_to([-3, -2.55, 0])
        self.play(
            *[d.animate.move_to(c) for d, c in zip(left, homes)],
            *[c.animate.set_fill(AMBER, 0.45) for c in homes], FadeIn(snapped), run_time=0.9)

        lines = edges(right)
        linked = text("edges to nearby residues").move_to([3, -2.55, 0])
        self.play(LaggedStart(*[Create(l) for l in lines], lag_ratio=0.05), FadeIn(linked), run_time=1.0)
        self.wait(2.6)

        # Back to the first frame, so the loop has no jump.
        self.play(
            FadeOut(cells), FadeOut(heads), FadeOut(snapped), FadeOut(linked), FadeOut(lines), FadeIn(caption),
            *[d.animate.move_to([x, y, 0] + mid) for g in (left, right) for d, (x, y) in zip(g, POCKET)], run_time=0.9)


class Rotation(Scene):
    """The clip in full. The note's caption keeps only what a reader needs not to be misled; the rest is recorded here.

    The same made-up pocket, turning. The grid stays axis-aligned, so different voxels fill; CAPSIF:V trains on
    random rotations to cope. The graph keeps its edges and distances, so an equivariant network's per-residue
    output (circled, also made up) turns with the input by construction: a symmetry prior, not a guarantee of
    accuracy.
    """
    def construct(self):
        cells, left, right = grid(LEFT_C), residues(LEFT_C), residues(RIGHT_C)
        graph = VGroup(edges(right), right)
        predicted = VGroup(*[Circle(0.23, color=TEAL, stroke_width=5).move_to(right[i]) for i in (4, 9, 12)])
        self.add(cells, left, graph, predicted, headers())
        for x, color, lines in [(-3, INK, ["occupied cells change", "fix: train on rotated copies"]),
                                (3, TEAL, ["same edges, same distances", "prediction turns with it"])]:
            self.add(text(lines[0], 31).move_to([x, -2.5, 0]), text(lines[1], 31, color).move_to([x, -3.2, 0]))

        def occupy(cells):  # the grid stays put: recolor whichever cells hold a residue right now
            cells.set_fill(TEAL, 0)
            for d in left:
                cell_of(cells, d.get_center()).set_fill(TEAL, 0.45)

        occupy(cells)
        cells.add_updater(occupy)
        turn = 8  # seconds per full turn: the last frame meets the first
        left.add_updater(lambda m, dt: m.rotate(dt * TAU / turn, about_point=LEFT_C))
        for m in (graph, predicted):
            m.add_updater(lambda m, dt: m.rotate(dt * TAU / turn, about_point=RIGHT_C))
        self.wait(turn)


class Dice(Scene):
    """The clip in full. The note's caption keeps only what a reader needs not to be misled; the rest is recorded here.

    Two made-up proteins. A predicts half of the true site and nothing else; B predicts the whole site and as many
    extra residues. Each scores Dice 0.67, so the mean Dice is 0.67. Mean precision and mean recall are both 0.75,
    and the F1 of those two means is 0.75: a different number.
    """
    def construct(self):
        formula = text("Dice = 2|P∩T| / (|P| + |T|)", 36, weight=BOLD).move_to([0, 3.4, 0])
        legend = VGroup(text("T: true binding residues", 29, GREEN), text("P: predicted", 29, INDIGO)).arrange(RIGHT, buff=0.6).move_to([0, 2.7, 0])
        self.add(formula, legend)

        # Two toy proteins, 12 residues each. A predicts half of the true site; B predicts the whole site and as many extra.
        scores = []
        for x, name, n_true, n_pred in [(-3, "protein A", 8, 4), (3, "protein B", 4, 8)]:
            dots = VGroup(*[Dot(radius=0.13, color=INK) for _ in range(12)]).arrange_in_grid(2, 6, buff=0.42).move_to([x, 1.0, 0])
            for n, color in [(n_true, GREEN), (n_pred, INDIGO)]:
                a, b = (1, 5) if n == 8 else (2, 4)  # 8 residues: four columns of two; 4 residues: the two columns inside them
                box = SurroundingRectangle(VGroup(*dots[a:b], *dots[6 + a:6 + b]), color=color, buff=0.3 if n == 8 else 0.14,
                                           corner_radius=0.2, stroke_width=4, fill_opacity=0.14)
                self.add(box.set_z_index(-1))
            self.add(dots, text(name, 27, MUTED).move_to([x, 2.0, 0]))
            both = min(n_true, n_pred)  # nested sets: the overlap is the smaller one
            scores.append(dict(x=x, both=both, pred=n_pred, true=n_true, dice=2 * both / (n_pred + n_true),
                               precision=both / n_pred, recall=both / n_true))
        self.wait(0.6)

        dice = [text("Dice = 2·{both} / ({pred} + {true}) = {dice:.2f}".format(**s)).move_to([s["x"], -0.15, 0]) for s in scores]
        self.play(*[FadeIn(m, shift=0.2 * UP) for m in dice], run_time=0.6)
        self.wait(0.8)
        pr = [text("precision {precision:.2f}, recall {recall:.2f}".format(**s), 30, MUTED).move_to([s["x"], -0.85, 0]) for s in scores]
        self.play(*[FadeIn(m, shift=0.2 * UP) for m in pr], run_time=0.6)
        self.wait(0.8)

        mean = lambda k: sum(s[k] for s in scores) / len(scores)
        f1 = 2 * mean("precision") * mean("recall") / (mean("precision") + mean("recall"))
        assert (round(mean("dice"), 2), round(f1, 2)) == (0.67, 0.75), "the note's caption quotes these two numbers"
        rule = Line([-5.4, -1.45, 0], [5.4, -1.45, 0], color=LINE, stroke_width=2)
        mean_dice = text(f"mean of the two Dice scores = {mean("dice"):.2f}", 34, weight=BOLD).move_to([0, -2.15, 0])
        naive = text(f"F1 of mean precision and mean recall = {f1:.2f}", 34, "#c23a55", weight=BOLD).move_to([0, -3.0, 0])
        self.play(FadeIn(rule), FadeIn(mean_dice, shift=0.2 * UP), run_time=0.6)
        self.wait(0.6)
        self.play(FadeIn(naive, shift=0.2 * UP), run_time=0.6)
        self.wait(2.2)
        self.play(*[FadeOut(m) for m in (*dice, *pr, rule, mean_dice, naive)], run_time=0.6)
