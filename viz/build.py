"""Sestaví vizualizaci z datového kontraktu `vysledky/prubehy.json` (schéma verze 1).

Spuštění z kořene projektu: python viz/build.py [--contract vysledky/prubehy.json]
Vstup: kontrakt + geometrie budovy z `data/` + šablony ze `viz/src/`. Výstup (GENEROVANÉ, needitovat):
`viz/dist/menza-3d.html` (fragment) a `viz/dist/menza-3d-preview.html` (samostatná offline stránka).
Tento modul NEIMPORTUJE balíček `menza`; jediné spojení se simulací je soubor kontraktu.
"""
import argparse
import base64
import gzip
import io
import json
import math
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

from surroundings import surroundings

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "viz/src"
DIST = ROOT / "viz/dist"
BUILD = ROOT / "viz/.build"
SUPPORTED_SCHEMA = 1
# Sloupce, které přehrávač (replay_data.js) očekává na pevných pozicích; kontrakt je nese pojmenované.
UPSTREAM_COLUMNS = ["arrival", "line_start", "line_end", "food_index", "tray_end", "food_start", "food_end",
                    "salad_start", "salad_end", "drink_start", "drink_end", "tray_id"]
PAYMENT_COLUMNS = ["checkout_wait", "checkout_duration", "checkout_index"]
WAIT_PART_COLUMNS = ["tray", "food", "salad", "drink", "checkout"]


def local_frame():
    """Tvary z mapy a přepočet zeměpisných souřadnic na místní metry (osa podél delší hrany výdejní místnosti)."""
    shapes = json.loads((ROOT / "data/mendelu_x_floorplan.json").read_text())["shapes"]
    serving = np.asarray(next(s["vertices"] for s in shapes if s["type"] == "food_serving"))
    origin = serving.mean(axis=0)
    metric = np.array([math.cos(math.radians(origin[1])), 1.0]) * 111320
    local = (serving-origin)*metric
    edges = np.roll(local, -1, axis=0)-local
    axis = edges[np.argmax(np.linalg.norm(edges, axis=1))]
    axis /= np.linalg.norm(axis)
    rotation = np.stack([[-axis[1], axis[0]], axis], axis=1)
    return shapes, origin, metric, rotation


def projected_shapes():
    """Lokální souřadnice budovy, otočené podél delší hrany výdejní místnosti."""
    shapes, origin, metric, rotation = local_frame()
    return [{**s, "vertices": np.round(((np.asarray(s["vertices"])-origin)*metric) @ rotation, 4).tolist()} for s in shapes]


# Obdélník terénu v místních metrech (x0, x1, z0, z1) a rozlišení podlahové textury.
GROUND_RECT = (-53.0, 45.0, -42.0, 36.0)
GROUND_RESOLUTION = 0.125
GROUND_JPEG_QUALITY = 82


def ground_texture():
    """Letecké ortofoto přepočtené do místní soustavy scény jako podlaha terénu (nebo None, chybí-li podklad).

    Snímek je z WMS ČÚZK v CRS:84 (rovnoúhlé válcové zobrazení), místní soustava je s ním svázaná afinně,
    takže stačí jediná afinní transformace (PIL). Původ, licence a atribuce jsou v `data/podklady/ortofoto_x.json`.
    """
    meta_path = ROOT / "data/podklady/ortofoto_x.json"
    if not meta_path.exists():
        return None
    from PIL import Image  # Pillow je závislost matplotlibu; zde se používá přímo (requirements.txt)
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    source = Image.open(ROOT / "data/podklady" / meta["file"]).convert("RGB")
    assert list(source.size) == meta["size_px"], "Rozměr ortofota neodpovídá metadatům"
    lon0, lat0, lon1, lat1 = meta["bbox_lonlat"]
    _, origin, metric, rotation = local_frame()
    x0, x1, z0, z1 = GROUND_RECT
    width, height = round((x1-x0)/GROUND_RESOLUTION), round((z1-z0)/GROUND_RESOLUTION)

    def source_pixel(x, z):
        lon, lat = origin + (np.array([x, z]) @ rotation.T)/metric
        return ((lon-lon0)/(lon1-lon0)*source.width-.5, (lat1-lat)/(lat1-lat0)*source.height-.5)

    o, px, pz = source_pixel(x0, z0), source_pixel(x0+GROUND_RESOLUTION, z0), source_pixel(x0, z0+GROUND_RESOLUTION)
    corners = [source_pixel(x, z) for x in (x0, x1) for z in (z0, z1)]
    assert all(-1 <= u <= source.width and -1 <= v <= source.height for u, v in corners), "Terén přesahuje stažené ortofoto"
    texture = source.transform((width, height), Image.AFFINE,
                               (px[0]-o[0], pz[0]-o[0], o[0], px[1]-o[1], pz[1]-o[1], o[1]), resample=Image.BICUBIC)
    buffer = io.BytesIO()
    texture.save(buffer, "JPEG", quality=GROUND_JPEG_QUALITY)
    return {"image": "data:image/jpeg;base64," + base64.b64encode(buffer.getvalue()).decode("ascii"),
            "rect": list(GROUND_RECT), "pixels": [width, height],
            "attribution": meta["attribution"], "licence": meta["licence_url"], "licenceName": meta["licence_short"], "retrieved": meta["retrieved"],
            "note": "Letecké ortofoto jako podlaha terénu; georeference ověřena překrytím mapového obrysu budovy. Ilustrační podklad."}


def spatial_rooms():
    special = {479935: "entry_stairs", 479936: "entry_lobby"}
    shapes = projected_shapes()
    return {special.get(s["id"], s["type"]): s["vertices"]
            for s in shapes if s["type"] in {"food_serving", "dining_room"} or s["id"] in special}


def architecture():
    """Obvod a zázemí ze stejného mapového podlaží. Výšky a okolí jsou rekonstrukce."""
    shapes = projected_shapes()
    base = next(s["vertices"] for s in shapes if s["type"] == "base")
    # Uzavřený Douglas–Peucker zachová profil s odchylkou nejvýše 0,12 m.
    def simplify(points, tolerance=0.12):
        if len(points) <= 2:
            return points
        a, b = np.array(points[0]), np.array(points[-1])
        v = b-a
        norms = [np.linalg.norm(np.array(p)-(a+np.clip(np.dot(np.array(p)-a, v)/np.dot(v, v), 0, 1)*v))
                 if np.dot(v, v) else np.linalg.norm(np.array(p)-a) for p in points]
        i = int(np.argmax(norms))
        return simplify(points[:i+1], tolerance)[:-1]+simplify(points[i:], tolerance) if norms[i] > tolerance else [points[0], points[-1]]
    base = simplify(base + [base[0]])[:-1]
    # Vstupní schodiště je celé venkovní. Mapový obvod patra ale zahrnuje jeho obdélník,
    # proto ho z obvodu vyřízneme: budova zůstane s předsíní a zdí jídelny (z = 4,7 m).
    stairs = json.loads((ROOT / "data/mendelu_x_layout.json").read_text(encoding="utf-8"))["stairs"]
    lobby = spatial_rooms()["entry_lobby"]
    sx0, sx1 = min(l["x0"] for l in stairs["landings"]), max(l["x1"] for l in stairs["landings"])
    lx0, lx1 = min(p[0] for p in lobby), max(p[0] for p in lobby)
    lz0, lz1 = min(p[1] for p in lobby), max(p[1] for p in lobby)
    wall_z = lz0-0.1
    inside = [sx0-0.1 <= p[0] <= sx1+0.1 and p[1] >= lz1-0.1 for p in base]
    assert any(inside) and not all(inside), "Schodiště v obvodu nenalezeno"
    start = next(i for i in range(len(base)) if inside[i] and not inside[i-1])
    ordered = base[start:]+base[:start]
    count = sum(inside)
    assert all(inside[(start+i) % len(base)] for i in range(count)), "Vrcholy schodiště nejsou souvislé"
    exterior_z = max(p[1] for p in ordered[:count])
    base = [[lx1, lz1], [lx0, lz1], [lx0, wall_z], [sx0, wall_z], [sx0, exterior_z]]+ordered[count:]
    return {"outline": base,
            "stairsExterior": {"x0": sx0, "x1": sx1, "wallZ": wall_z, "lobby": [lx0, lx1, lz0, lz1]},
            "serviceRooms": [s["vertices"] for s in shapes if s["type"] in {"kitchen", "dish_washing_room", "food_storage", "storage", "toilet"}],
            "floorHeight": 3.4, "upperHeight": 3.3,
            "note": "Obvod 2NP a zázemí: mapa MENDELU. Sklo a dřevěné lamely: fotografie a projektanti. Výšky, přízemí, terén, cesty a zeleň jsou přibližná vizuální rekonstrukce, ne zaměřený stav.",
            "sources": ["https://www.archdesign.cz/projekty/skolstvi/mendlova-univerzita-brne-biotechnologicky-pavilon-m-x/",
                        "https://www.okf.cz/projekty/obcanske-stavby/mendelova-univerzita-x-m-q-z/"]}


def read_contract(path: Path) -> dict:
    contract = json.loads(path.read_text(encoding="utf-8"))
    if contract.get("schema_version") != SUPPORTED_SCHEMA:
        sys.exit(f"Kontrakt {path} má verzi {contract.get('schema_version')}, build.py zná {SUPPORTED_SCHEMA}.")
    if (contract["upstream_columns"] != UPSTREAM_COLUMNS or contract["payment_columns"] != PAYMENT_COLUMNS
            or contract["wait_part_columns"] != WAIT_PART_COLUMNS or contract["time_unit"] != "centiminute"):
        sys.exit("Sloupce kontraktu neodpovídají přehrávači; upravte viz/src/replay.ts a SUPPORTED_SCHEMA společně.")
    return contract


def dataset_from_contract(contract: dict) -> dict:
    """Kontrakt (pojmenované sloupce) -> struktura, kterou čte přehrávač (pozice sloupců, camelCase)."""
    meta = contract["meta"]
    scenarios = {}
    for key, s in contract["scenarios"].items():
        scenarios[key] = {
            "upstream": s["upstream"], "payments": s["payments"], "cashiers": s["cashiers"],
            "selfCheckouts": s["self_checkouts"], "trayStations": s["tray_stations"], "waitParts": s["wait_parts"],
            "day": s["day"], "horizon": s["horizon"], "start": s["start"], "end": s["end"],
            "wait": s["metrics"]["mean_wait"], "p95": s["metrics"]["p95_wait"],
            "served": s["metrics"]["served"], "balked": s["metrics"]["balked"]}
    return {"seed": meta["seed"], "peakHorizon": meta["peak_horizon"], "arrivalStart": meta["arrival_start"],
            "demandNote": meta["demand_note"], "populationSource": meta["population_source"],
            "populationStudies": meta["population_studies"], "defaultDay": meta["default_day"],
            "openingHours": meta["opening_hours"], "hoursSource": meta["hours_source"],
            "hoursChecked": meta["hours_checked"], "linePlaces": meta["line_places"], "balkLimit": meta["balk_limit"],
            "status": contract["data_status"], "scenarios": scenarios, "upstreams": contract["upstreams"],
            "defaultTrays": meta["default_trays"], "trayOptions": meta["tray_options"],
            "foodNames": meta["food_names"], "networkNote": meta["network_note"],
            "saladPlaces": meta["salad_places"], "drinkPlaces": meta["drink_places"],
            "timeEncoding": "shared-network-centiminutes"}


def encode(data: dict) -> str:
    raw = json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()
    return json.dumps({"encoding": "gzip-base64",
                       "payload": base64.b64encode(gzip.compress(raw, compresslevel=9, mtime=0)).decode()},
                      separators=(",", ":"))


def read_src(name: str) -> str:
    return (SRC / name).read_text(encoding="utf-8")


def run_bundler() -> None:
    """Spojí TypeScript a CSS z `viz/src` do `viz/.build` (esbuild přes `node viz/bundle.mjs`)."""
    if not (ROOT / "node_modules/esbuild").exists():
        sys.exit("Chybí závislosti vizualizace. Z kořene projektu spusť: npm ci")
    result = subprocess.run(["node", str(ROOT / "viz/bundle.mjs")], cwd=ROOT, capture_output=True, text=True)
    if result.returncode:
        sys.exit(f"Sestavení JS/CSS selhalo:\n{result.stdout}{result.stderr}")


def read_bundle(name: str) -> str:
    text = (BUILD / name).read_text(encoding="utf-8")
    # Obsah je vložený do <script>/<style>; uzavírací značka by stránku rozbila.
    assert "</script" not in text.lower() and "</style" not in text.lower(), f"{name} obsahuje uzavírací značku"
    return text


def build_fragment(dataset: dict) -> str:
    fragment = read_src("menza-3d-template.html").replace("<!--MENZA_DATA-->", encode(dataset))
    fragment = fragment.replace("/*MENZA_APP*/", read_bundle("app.js"))
    fragment = fragment.replace("/*MENZA_STYLES*/", read_bundle("app.css"))
    fragment = fragment.replace("<!--MENZA_FLOORPLAN-->", read_src("pudorys-fragment.html"))
    assert len(fragment.encode("utf-8")) < 1_000_000
    return fragment


def build_standalone(fragment: str, dataset: dict) -> str:
    """Samostatná offline stránka: data nerozbalují prohlížeč, ale jsou přímo v JSON bloku."""
    payload = re.search(r'(<script type="application/json" id="(?:space|menza)-dataset">)([\s\S]*?)(</script>)', fragment)
    data_text = json.dumps(dataset, ensure_ascii=False, separators=(",", ":"), allow_nan=False).replace("<", "\\u003c")
    fragment = fragment[:payload.start(2)] + data_text + fragment[payload.end(2):]
    document = read_src("standalone-template.html")
    document = document.replace("<!--BASE_STYLES-->", read_src("base-styles.html"))
    document = document.replace("<!--STANDALONE_STATE-->", read_src("standalone_state.js"))
    document = document.replace("<!--MENZA_FRAGMENT-->", fragment)
    assert not re.search(r'<(?:script|link|img)\b[^>]*(?:src|href)="https?://', document)
    assert "<iframe" not in document and "__CODEX_VISUALIZATION_WIDGET_STATE__" not in document
    return document


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--contract", type=Path, default=ROOT / "vysledky/prubehy.json")
    parser.add_argument("--dist", type=Path, default=DIST)
    args = parser.parse_args()
    run_bundler()
    contract = read_contract(args.contract)
    dataset = dataset_from_contract(contract)
    dataset["rooms"] = spatial_rooms()
    dataset["architecture"] = architecture()
    ground = ground_texture()
    if ground:
        dataset["architecture"]["ground"] = ground
    dataset["architecture"]["surroundings"] = surroundings(local_frame()[1:], GROUND_RECT, dataset["architecture"]["outline"])
    dataset["layout"] = json.loads((ROOT / "data/mendelu_x_layout.json").read_text(encoding="utf-8"))
    fragment = build_fragment(dataset)
    args.dist.mkdir(parents=True, exist_ok=True)
    (args.dist / "menza-3d.html").write_text(fragment, encoding="utf-8")
    (args.dist / "menza-3d-preview.html").write_text(build_standalone(fragment, dataset), encoding="utf-8")
    print(f"{len(dataset['scenarios'])} průběhů; prostorová vizualizace {len(fragment.encode('utf-8')):,} B -> {args.dist}")


if __name__ == "__main__":
    main()
