"""Připraví data skutečných průběhů SimPy pro interaktivní přehrávání.

Spuštění z kořene projektu: .venv/bin/python viz/export_prubehy.py
Jde o první seed a celou otevírací dobu, nikoli agregaci špičky z 30 opakování.
"""
import base64
import gzip
import json
import math
import sys
from pathlib import Path
from itertools import product
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from projekt_menza import CanteenModel, Scenario, generate_inputs, load_config, summarize_run


def projected_shapes():
    """Lokální souřadnice budovy, otočené podél delší hrany výdejní místnosti."""
    shapes = json.loads((ROOT / "data/mendelu_x_floorplan.json").read_text())["shapes"]
    serving = np.asarray(next(s["vertices"] for s in shapes if s["type"] == "food_serving"))
    origin = serving.mean(axis=0)
    metric = np.array([math.cos(math.radians(origin[1])), 1.0]) * 111320
    local = (serving-origin)*metric
    edges = np.roll(local, -1, axis=0)-local
    axis = edges[np.argmax(np.linalg.norm(edges, axis=1))]
    axis /= np.linalg.norm(axis)
    rotation = np.stack([[-axis[1], axis[0]], axis], axis=1)
    return [{**s, "vertices": np.round(((np.asarray(s["vertices"])-origin)*metric) @ rotation, 4).tolist()} for s in shapes]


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


def main():
    base = load_config(ROOT / "konfigurace.json")
    choices = [(str(c), c, 0) for c in base.cashier_options]
    choices.append(("3s", 3, 1))
    output = {"seed": base.seed, "peakHorizon": base.horizon, "arrivalStart": base.arrival_start,
              "demandNote": base.population_demand.assumption_note if base.population_demand else base.data_status,
              "populationSource": base.population_demand.source_url if base.population_demand else "",
              "populationStudies": sum(base.population_demand.full_time_studies.values()) if base.population_demand else None,
              "defaultDay": base.operating_day,
              "openingHours": {p.key: {"label": p.label, "open": p.open_minute, "close": p.close_minute}
                               for p in base.opening_hours},
              "hoursSource": base.opening_hours_source, "hoursChecked": base.opening_hours_checked,
              "linePlaces": base.line_places, "balkLimit": base.balk_limit,
              "status": base.data_status, "scenarios": {}, "upstreams": {},
              "defaultTrays": base.tray_stations, "trayOptions": list(base.service_network.tray_options),
              "foodNames": list(base.service_network.food_names),
              "networkNote": base.service_network.assumption_note,
              "saladPlaces": base.service_network.salad_places, "drinkPlaces": base.service_network.drink_places}
    for period, choice_group, pattern, balk, trays in product(base.opening_hours, choices,
                                                      ("staggered", "simultaneous"), (True, False), base.service_network.tray_options):
        config = base.for_day(period.key, full_day=True)
        choice, cashiers, self_checkouts = choice_group
        key = f"{period.key}:{choice}_{pattern}_{int(balk)}_t{trays}"
        scenario = Scenario(key, "visualization", cashiers, config.line_places,
                            config.balk_limit if balk else None,
                            wave_pattern=pattern, self_checkouts=self_checkouts, tray_stations=trays,
                            rail_capacity=config.rail_capacity, pass_through=config.pass_through)
        entries, _ = generate_inputs(config, scenario, config.seed)
        records = CanteenModel(scenario, config.arrival_start, config.service_network).run(entries, config.horizon)
        metrics = summarize_run(records, config, scenario)
        checkouts = [f"cashier_{i + 1}" for i in range(cashiers)]
        checkouts += [f"self_{i + 1}" for i in range(self_checkouts)]
        # Místo v L-liště se uvolní za posledním pultem, takže časy upstream části jsou pro všech
        # 6 variant pokladen totožné. Sdílíme je místo šestinásobného uložení. Gzip je pouze bezsíťový obal.
        q = lambda value: None if value is None else math.floor(value * 100)
        upstream, payments, packed = [], [], []
        for r in records:
            if r.status == "balked":
                upstream.append([q(r.arrival)])
                packed.append([q(r.arrival) / 100])
                continue
            upstream.append([q(r.arrival), q(r.line_start), q(r.line_end), r.food_index,
                             q(r.tray_end), q(r.food_start), q(r.food_end), q(r.salad_start),
                             q(r.salad_end), q(r.drink_start), q(r.drink_end), r.tray_id])
            ci = checkouts.index(r.checkout_id)
            payments.append([q(r.checkout_start)-q(r.line_end), q(r.departure)-q(r.checkout_start), ci])
            packed.append([q(v)/100 for v in (r.arrival,r.line_start,r.line_end,r.checkout_start,r.departure)] + [ci,r.food_index])
        group_key = f"{period.key}:{pattern}_{int(balk)}_t{trays}"
        if group_key in output['upstreams']:
            assert output['upstreams'][group_key] == upstream
        else:
            output['upstreams'][group_key] = upstream
        output["scenarios"][key] = {
            "upstream": group_key, "payments": payments, "cashiers": cashiers, "selfCheckouts": self_checkouts, "trayStations": trays,
            "waitParts": [metrics["mean_"+stage+"_wait"] for stage in ("tray", "food", "salad", "drink", "checkout")],
            "day": period.key, "horizon": config.horizon, "start": config.arrival_start,
            "end": math.ceil(max(config.horizon, max((r.departure or 0 for r in records), default=0))),
            "wait": metrics["mean_wait"], "p95": metrics["p95_wait"],
            "served": metrics["served"], "balked": metrics["balked"],
        }
        assert all(config.arrival_start <= r[0] < period.duration for r in packed)
        assert all(r.line_start >= 0 for r in records if r.status == "served")
        # Kontrola stavů přehrávání, včetně vyprázdnění a nulového času.
        for at in (config.arrival_start, -0.01, 0, 20, 30, 60, 100, output["scenarios"][key]["end"]):
            arrived = [r for r in packed if r[0] <= at]
            lost = sum(len(r) == 1 for r in arrived)
            served = [r for r in arrived if len(r) > 1]
            states = [sum(r[a] <= at < r[b] for r in served) for a, b in ((0, 1), (1, 2), (2, 3), (3, 4))]
            done = sum(r[4] <= at for r in served)
            assert sum(states) + done + lost == len(arrived)
            # V samoobsluze je obsluha i několik samostatných mezifront.
            assert states[3] <= cashiers + self_checkouts
    output["timeEncoding"] = "shared-network-centiminutes"
    def encode(data):
        raw = json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()
        return json.dumps({"encoding":"gzip-base64", "payload":base64.b64encode(gzip.compress(raw, compresslevel=9, mtime=0)).decode()}, separators=(",", ":"))
    decoder = (ROOT / "viz/replay_data.js").read_text(encoding="utf-8")
    print(f"{len(output['scenarios'])} průběhů pro jedinou udržovanou 3D vizualizaci.")
    template3d = ROOT / "viz/menza-3d-template.html"
    if template3d.exists():
        output["rooms"] = spatial_rooms()
        output["architecture"] = architecture()
        output["layout"] = json.loads((ROOT / "data/mendelu_x_layout.json").read_text(encoding="utf-8"))
        payload3d = encode(output)
        fragment3d = template3d.read_text(encoding="utf-8").replace("<!--MENZA_DATA-->", payload3d)
        fragment3d = fragment3d.replace("/*MENZA_REPLAY_DATA*/", decoder)
        fragment3d = fragment3d.replace("/*MENZA_SPACE_ENGINE*/", (ROOT / "viz/spatial_scene.js").read_text(encoding="utf-8"))
        fragment3d = fragment3d.replace("/*MENZA_CAMPUS_ENGINE*/", (ROOT / "viz/campus_scene.js").read_text(encoding="utf-8"))
        fragment3d = fragment3d.replace("<!--MENZA_FLOORPLAN-->", (ROOT / "viz/pudorys-fragment.html").read_text(encoding="utf-8"))
        assert len(fragment3d.encode("utf-8")) < 1_000_000
        (ROOT / "viz/menza-3d.html").write_text(fragment3d, encoding="utf-8")
        print(f"Prostorová vizualizace: {len(fragment3d.encode('utf-8')):,} B")


if __name__ == "__main__":
    main()
