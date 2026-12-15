"""Geometrie veřejné mapy MENDELU → SVG pro vložení a kontrolní PNG.

Neobsahuje odhad umístění provozního vybavení. Lokální metrická projekce
zachovává tvar podlaží; 320 míst k sezení není kapacita výdejní linky.
"""
import json
import math
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main():
    source = json.loads((ROOT / "viz/data/mendelu_x_floorplan.json").read_text())
    shapes = source["shapes"]
    all_points = [point for shape in shapes for point in shape["vertices"]]
    lon0 = sum(p[0] for p in all_points) / len(all_points)
    lat0 = sum(p[1] for p in all_points) / len(all_points)
    cosine = math.cos(math.radians(lat0))
    projected = [(shape, [((lon-lon0)*cosine*111320, -(lat-lat0)*111320)
                         for lon, lat in shape["vertices"]]) for shape in shapes]
    xs = [x for _, points in projected for x, _ in points]
    ys = [y for _, points in projected for _, y in points]
    left, top, right, bottom = min(xs), min(ys), max(xs), max(ys)
    scale = 960 / (right-left)
    height = (bottom-top)*scale+40
    order = {"base": 0, "floor": 1, "dining_room": 3, "food_serving": 4,
             "wall": 7, "window_frame": 8, "door": 9}
    projected.sort(key=lambda item: order.get(item[0]["type"], 2))
    palette = {
        "base": ("color-mix(in srgb,var(--foreground) 5%,var(--background))", "#f3f4f3"),
        "floor": ("var(--background)", "#ffffff"),
        "dining_room": ("color-mix(in srgb,var(--viz-series-1) 18%,var(--background))", "#dbecef"),
        "food_serving": ("color-mix(in srgb,var(--green) 38%,var(--background))", "#adc956"),
        "wall": ("color-mix(in srgb,var(--foreground) 55%,var(--background))", "#727b77"),
        "window_frame": ("color-mix(in srgb,var(--viz-series-1) 50%,var(--background))", "#80b3be"),
        "door": ("color-mix(in srgb,var(--foreground) 20%,var(--background))", "#bec5c1"),
    }
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" class="source-map" viewBox="0 0 1000 {height:.2f}" role="img" aria-label="Skutečná geometrie podlaží objektu X z veřejné mapy MENDELU, zvýrazněná výdejna a jídelna.">',
           '<title>Objekt X: výdejna a jídelna podle mapy MENDELU</title>']
    os.environ.setdefault("MPLCONFIGDIR", str(ROOT / ".mplconfig"))
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon
    fig, ax = plt.subplots(figsize=(10, 6.5))
    for shape, points in projected:
        color, png_color = palette.get(shape["type"], ("color-mix(in srgb,var(--foreground) 9%,var(--background))", "#e7eae7"))
        coordinates = " ".join(f"{20+(x-left)*scale:.2f},{20+(y-top)*scale:.2f}" for x, y in points)
        svg.append(f'<polygon points="{coordinates}" fill="{color}" stroke="color-mix(in srgb,var(--foreground) 18%,var(--background))" stroke-width=".7" vector-effect="non-scaling-stroke"/>')
        ax.add_patch(Polygon(points, closed=True, facecolor=png_color, edgecolor="#b6bcb8", linewidth=.35))
    svg.append('</svg><div class="legend text-small"><span class="key"><span class="key-mark" style="background:var(--green)"></span>Výdejna</span><span class="key"><span class="key-mark"></span>Jídelna</span></div>')
    (ROOT / "viz/src/pudorys-fragment.html").write_text("\n".join(svg), encoding="utf-8")
    ax.set_xlim(left-1, right+1)
    ax.set_ylim(bottom+1, top-1)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title("MENDELU · objekt X · výdejna a jídelna", fontsize=15)
    fig.text(.5, .025, "Veřejná mapa MENDELU | zeleně výdejna, modře jídelna | bez umístění provozního vybavení", ha="center", fontsize=9)
    fig.tight_layout(rect=(0,.04,1,1))
    fig.savefig(ROOT / "viz/qa/pudorys-mendelu.png", dpi=160)
    plt.close(fig)
    print(f"Půdorys: {len(shapes)} objektů, {right-left:.1f} × {bottom-top:.1f} m v lokální projekci.")


if __name__ == "__main__":
    main()
