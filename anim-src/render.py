# python anim-src/render.py <slug> — renders every Scene in anim-src/<slug>.py into <slug>/anim/ as
# <scene-name>.webm, .mp4 (fallback) and .png (first frame, the poster). Embed one in a note with
# ![caption](anim/<scene-name>.webm). Needs `pip install manim` and ffmpeg; no LaTeX (scenes use Text).
import importlib
import inspect
import pathlib
import re
import subprocess
import sys

from manim import Scene, tempconfig

root = pathlib.Path(__file__).resolve().parent.parent
slug = sys.argv[1]
sys.path.insert(0, str(root / "anim-src"))
out = root / slug / "anim"
out.mkdir(exist_ok=True)

# One look for every paper: a 3:2 frame (12 x 8 scene units) on the note card's white.
look = {
    "pixel_width": 960, "pixel_height": 640, "frame_width": 12, "frame_height": 8, "frame_rate": 30,
    "background_color": "#ffffff", "media_dir": str(root / ".context" / "manim"), "disable_caching": True,
    "verbosity": "WARNING", "progress_bar": "none",
}
is_scene = lambda c: inspect.isclass(c) and issubclass(c, Scene) and c.__module__ == slug
for name, cls in inspect.getmembers(importlib.import_module(slug), is_scene):
    stem = re.sub(r"(?<!^)(?=[A-Z])", "-", name).lower()  # VoxelVsGraph -> voxel-vs-graph
    with tempconfig(look):
        scene = cls()
        scene.render()
        ffmpeg = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(scene.renderer.file_writer.movie_file_path), "-an"]
    yuv = ["-pix_fmt", "yuv420p"]
    for args in (
        ["-c:v", "libvpx-vp9", "-crf", "40", "-b:v", "0", "-g", "300", *yuv, f"{stem}.webm"],
        ["-c:v", "libx264", "-crf", "26", "-preset", "slow", "-movflags", "+faststart", *yuv, f"{stem}.mp4"],
        # flat colors: a small palette keeps the poster a few tens of KB
        ["-frames:v", "1", "-update", "1", "-vf", "split[a][b];[a]palettegen=max_colors=64[p];[b][p]paletteuse=dither=none", f"{stem}.png"],
    ):
        subprocess.run([*ffmpeg, *args[:-1], str(out / args[-1])], check=True)
        print(f"{slug}/anim/{args[-1]}  {(out / args[-1]).stat().st_size / 1000:.0f} KB")
