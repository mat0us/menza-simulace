"""Okolí budovy X jako jednoduchý 3D model odvozený z otevřených dat ČÚZK.

Vstupy jsou uložené v `data/podklady/` (stažení: `viz/tools/stahni_okoli.py`); sestavení se nepřipojuje k síti
a neimportuje balíček `menza`.

* budovy: půdorys ze ZABAGED, výška = medián platných hodnot DMP 1G − DMR 5G uvnitř půdorysu (kvádr, bez střech),
* stromy: koruny ručně označené na ortofotu (`stromy_x.json`: poloha, poloměr); výška = 95. percentil DMP − DMR
  v koruně mimo budovy, jinde medián ostatních stromů (odhad),
* barvy: střechy z ortofota (medián); koruny stromů mají barvu z palety scény, protože koruny na snímku
  jsou vlivem převýšení vůči DMP posunuté.

Terén se zploští na rovinu fotografie: výšky se měří od terénu pod objektem. Výsledek je ilustrační okolí, ne zaměření.
"""
import json
import math
from pathlib import Path

import numpy as np
from matplotlib.path import Path as Outline
from PIL import Image, ImageDraw
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[1]
PODKLADY = ROOT / "data/podklady"

MIN_BUILDING_AREA = 20.0        # m², menší půdorysy (trafostanice, kiosky) se vynechají
MIN_ROOF_HEIGHT = 2.5           # m, níže DMP 1G považujeme za terén
DEFAULT_LOW_HEIGHT = 3.0        # m, výška, pokud DMP 1G budovu nezachytil (odhad)
MIN_TREE_HEIGHT = 3.0           # m
DEFAULT_TREE_HEIGHT = 8.0       # m, odhad, pokud DMP nezachytil výšku žádného označeného stromu
TREE_RADIUS = (1.2, 6.0)        # m, omezení poloměru koruny
BUILDING_MARGIN = 2.0           # m, odstup od budov při měření výšky stromů (hrana střechy v DMP je rozmazaná)


def _clip_rect(poly, rect):
    """Ořez polygonu obdélníkem (Sutherland–Hodgman); polygon může být nekonvexní."""
    x0, x1, z0, z1 = rect
    for axis, bound, keep_below in ((0, x1, True), (0, x0, False), (1, z1, True), (1, z0, False)):
        def inside(p):
            return p[axis] <= bound if keep_below else p[axis] >= bound
        out = []
        for i, p in enumerate(poly):
            q = poly[(i+1) % len(poly)]
            if inside(p):
                out.append(p)
            if inside(p) != inside(q):
                t = (bound-p[axis])/(q[axis]-p[axis])
                cut = [p[0]+t*(q[0]-p[0]), p[1]+t*(q[1]-p[1])]
                cut[axis] = bound
                out.append(cut)
        poly = out
        if not poly:
            break
    return poly


def _area(poly):
    p = np.asarray(poly)
    return 0.5*abs(np.dot(p[:, 0], np.roll(p[:, 1], -1))-np.dot(p[:, 1], np.roll(p[:, 0], -1)))


def _simplify(poly, tolerance):
    """Douglas–Peucker pro uzavřený polygon (rozdělený na dvě větve v nejvzdálenějším bodě od prvního)."""
    ring = np.asarray(poly, float)
    if len(ring) < 5:
        return ring.tolist()
    pts = np.vstack([ring, ring[:1]])

    def chain(a, b):
        """Indexy ponechaných bodů z úseku [a, b), bod b se přidá volajícím."""
        if b-a < 2:
            return [a]
        seg = pts[b]-pts[a]
        length = float(np.hypot(*seg)) or 1.0
        d = np.abs(seg[0]*(pts[a+1:b, 1]-pts[a, 1])-seg[1]*(pts[a+1:b, 0]-pts[a, 0]))/length
        k = int(np.argmax(d))
        if d[k] <= tolerance:
            return [a]
        m = a+1+k
        return chain(a, m)+chain(m, b)

    far = int(np.argmax(np.hypot(*(ring-ring[0]).T)))
    return pts[chain(0, far)+chain(far, len(ring))].tolist()


def _to_local(lonlat, frame):
    origin, metric, rotation = frame
    return ((np.asarray(lonlat, float)-origin)*metric) @ rotation


def surroundings(frame, rect, x_outline):
    """Slovník `{buildings, trees, source}` v místních metrech; `x_outline` = obrys budovy X (její model je zvlášť)."""
    meta = json.loads((PODKLADY/"okoli_x.json").read_text())
    ortho_meta = json.loads((PODKLADY/"ortofoto_x.json").read_text())
    lon0, lat0, lon1, lat1 = meta["bbox_lonlat"]
    rasters = np.load(PODKLADY/"okoli_x.npz")
    zab = json.loads((PODKLADY/"okoli_x_zabaged.json").read_text())
    photo = np.asarray(Image.open(PODKLADY/"ortofoto_x.jpg").convert("RGB"))
    ph, pw = photo.shape[:2]
    assert ortho_meta["bbox_lonlat"] == meta["bbox_lonlat"]
    n = rasters["dmr5g"].shape[0]
    terrain = rasters["dmr5g"]
    roofs = rasters["dmp1g"]-terrain
    canopy = rasters["dmp_ok"]-terrain
    lon = lon0+(np.arange(n)+.5)/n*(lon1-lon0)
    lat = lat1-(np.arange(n)+.5)/n*(lat1-lat0)
    grid = np.stack(np.meshgrid(lon, lat), -1).reshape(-1, 2)
    local = _to_local(grid, frame).reshape(n, n, 2)
    cell = float(np.hypot(*(local[0, 1]-local[0, 0])))          # m na pixel rastru

    def photo_xy(ll):
        return (ll[0]-lon0)/(lon1-lon0)*pw, (lat1-ll[1])/(lat1-lat0)*ph

    def mask_of(ring_lonlat):
        return Outline(ring_lonlat).contains_points(grid).reshape(n, n)

    def photo_mask(ring_lonlat):
        img = Image.new("L", (pw, ph), 0)
        ImageDraw.Draw(img).polygon([photo_xy(p) for p in ring_lonlat], fill=1)
        return np.asarray(img, bool)

    x_points = np.asarray(x_outline, float)
    buildings, taken = [], np.zeros((n, n), bool)
    for feature in zab["budova"]+zab["pristresek"]:
        ring = feature["geometry"]["coordinates"][0]
        poly = _to_local(ring, frame)
        covers_x = Outline(poly).contains_points(x_points).mean()
        mask = mask_of(ring)
        taken |= mask
        if covers_x > .5 or _area(poly) < MIN_BUILDING_AREA:
            continue                                            # budova X má vlastní model
        valid = roofs[mask]
        valid = valid[valid > MIN_ROOF_HEIGHT]
        if valid.size >= max(8, .05*mask.sum()):
            height, estimated = float(np.median(valid)), False
        else:
            height, estimated = DEFAULT_LOW_HEIGHT, True
        clipped = _clip_rect(poly.tolist(), rect)
        if len(clipped) < 3 or _area(clipped) < 4:
            continue
        pm = photo_mask(ring)
        color = np.median(photo[pm], axis=0) if pm.any() else np.array([150, 150, 150.0])
        buildings.append({"poly": [[round(x, 2), round(z, 2)] for x, z in _simplify(clipped, .12)],
                          "h": round(height, 1), "estimated": estimated, "color": [int(c) for c in color]})

    # Stromy: koruny ručně označené na ortofotu (stromy_x.json); z DMP se bere jen výška. Automatická detekce
    # z DMP dávala stromy na cestách, střechách a parkovištích, protože DMP a snímek nejsou přesně souměrné.
    marks = json.loads((PODKLADY/"stromy_x.json").read_text())
    assert marks["image_size_px"] == [pw, ph], "Anotace stromů neodpovídá rozměru ortofota"
    leafy = (roofs < 1.5) & (canopy > 0) & ~ndimage.binary_dilation(taken, iterations=max(1, int(round(BUILDING_MARGIN/cell))))
    trees, unmeasured = [], []
    for mark in marks["trees"]:
        lonlat = (lon0+mark["cx"]/pw*(lon1-lon0), lat1-mark["cy"]/ph*(lat1-lat0))
        cx, cz = _to_local([lonlat], frame)[0]
        if not (rect[0] <= cx <= rect[1] and rect[2] <= cz <= rect[3]):
            continue                                            # mimo plochu terénu scény
        # Snímek má v osách x a y různé měřítko (pixely nejsou čtvercové), proto se box převádí na metry zvlášť.
        extent = np.array([mark["w"]/pw*(lon1-lon0), mark["h"]/ph*(lat1-lat0)])*frame[1]
        radius = float(np.clip(math.sqrt(extent[0]*extent[1])/2, *TREE_RADIUS))
        cells = leafy & (np.hypot(local[..., 0]-cx, local[..., 1]-cz) <= radius)
        height = float(np.percentile(canopy[cells], 95)) if cells.sum() >= 3 else 0.0
        tree = {"x": round(float(cx), 2), "z": round(float(cz), 2), "r": round(radius, 1), "h": round(height, 1)}
        (trees if height >= MIN_TREE_HEIGHT else unmeasured).append(tree)
    # Kde DMP výšku nezachytil (stín, okraj rastru), použije se medián ostatních stromů; je to odhad.
    fallback = round(float(np.median([t["h"] for t in trees])), 1) if trees else DEFAULT_TREE_HEIGHT
    trees += [{**t, "h": fallback} for t in unmeasured]
    trees.sort(key=lambda t: (t["x"], t["z"]))
    buildings.sort(key=lambda b: b["poly"][0])
    return {"buildings": buildings, "trees": trees,
            "attribution": meta["attribution"], "retrieved": meta["retrieved"], "licence": meta["licence"],
            "note": meta["note"]}
