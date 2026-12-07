"""Jednorázové stažení podkladů okolí budovy X z veřejných služeb ČÚZK.

Výstup (v `data/podklady/`):
  okoli_x.npz         rastry DMP 1G (budovy), DMP z obrazové korelace (budovy i vegetace), DMR 5G (holý terén),
                      pole float32 [řádek shora, sloupec zleva], výšky v m n. m. (Bpv)
  okoli_x_zabaged.json  půdorysy budov a přístřešků ze ZABAGED (GeoJSON, WGS 84)
  okoli_x.json        původ, dotazy, datum stažení, licence, kontrolní součty

Spuštění (z kořene projektu): .venv/bin/python viz/tools/stahni_okoli.py
Sestavení vizualizace (`viz/build.py`) pak čte jen tyto soubory, k síti se nepřipojuje.
"""
import hashlib
import io
import json
import sys
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data/podklady"
# Stejné ohraničení (WGS 84) jako u ortofota, ať jsou vrstvy přes sebe.
BBOX = json.loads((OUT / "ortofoto_x.json").read_text())["bbox_lonlat"]
SIZE = 252          # 0,5 m na pixel (nativní rozlišení DMP z obrazové korelace)
AGS = "https://ags.cuzk.gov.cz"
RASTERS = {"dmp1g": "dmp1g", "dmp_ok": "dmp", "dmr5g": "dmr5g"}
ZABAGED = {"budova": 99, "pristresek": 105}


def get(url: str, params: dict) -> bytes:
    full = f"{url}?{urllib.parse.urlencode(params)}"
    with urllib.request.urlopen(full, timeout=120) as r:
        return r.read(), full


def main() -> None:
    bbox = ",".join(str(v) for v in BBOX)
    arrays, requests, hashes = {}, {}, {}
    for key, service in RASTERS.items():
        data, url = get(f"{AGS}/arcgis2/rest/services/{service}/ImageServer/exportImage", {
            "bbox": bbox, "bboxSR": 4326, "imageSR": 4326, "size": f"{SIZE},{SIZE}", "format": "tiff",
            "pixelType": "F32", "interpolation": "RSP_NearestNeighbor", "f": "image"})
        arr = np.asarray(Image.open(io.BytesIO(data)), dtype=np.float32)
        assert arr.shape == (SIZE, SIZE) and np.isfinite(arr).all(), (key, arr.shape)
        arrays[key], requests[key] = arr, url
    np.savez_compressed(OUT / "okoli_x.npz", **arrays)
    features = {}
    for key, layer in ZABAGED.items():
        data, url = get(f"{AGS}/arcgis/rest/services/ZABAGED_POLOHOPIS/MapServer/{layer}/query", {
            "geometry": bbox, "geometryType": "esriGeometryEnvelope", "inSR": 4326, "outSR": 4326,
            "spatialRel": "esriSpatialRelIntersects", "outFields": "*", "f": "geojson"})
        collection = json.loads(data)
        features[key] = collection["features"]
        requests[f"zabaged_{key}"] = url
    (OUT / "okoli_x_zabaged.json").write_text(json.dumps(features, ensure_ascii=False, indent=1))
    for name in ("okoli_x.npz", "okoli_x_zabaged.json"):
        hashes[name] = hashlib.sha256((OUT / name).read_bytes()).hexdigest()
    meta = {
        "what": "Výškopis a půdorysy okolí budovy X (MENDELU): podklad pro 3D model okolních budov a stromů.",
        "bbox_lonlat": BBOX,
        "raster_size_px": [SIZE, SIZE],
        "retrieved": str(date.today()),
        "requests": requests,
        "layers": {
            "dmp1g": "DMP 1G, digitální model povrchu 1. generace (laserové skenování; budovy bez vegetace), ČÚZK",
            "dmp_ok": "DMP z obrazové korelace (budovy i vegetace), ČÚZK",
            "dmr5g": "DMR 5G, digitální model reliéfu 5. generace (holý terén), ČÚZK",
            "zabaged": "ZABAGED, polohopis: budova jednotlivá nebo blok budov (plocha), kůlna/přístřešek, ČÚZK"},
        "licence": ("ZABAGED a DMR 5G / DMP 1G jsou podle ČÚZK od 1. 7. 2023 otevřená data pod CC BY 4.0. "
                    "U DMP z obrazové korelace a u samotných služeb ArcGIS REST licenci nepotvrzuje stránka služby; "
                    "před veřejným šířením ověřit u ČÚZK."),
        "licence_url": "https://creativecommons.org/licenses/by/4.0/",
        "attribution": "Podkladová data © ČÚZK",
        "sha256": hashes,
        "note": "Modely jsou odvozené (výšky budov z DMP 1G minus DMR 5G, koruny stromů z DMP minus DMR). "
                "Nejde o zaměření ani o dokumentaci skutečného provedení; slouží jako ilustrační okolí.",
    }
    (OUT / "okoli_x.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2))
    print("Uloženo:", ", ".join(sorted(hashes)), "+ okoli_x.json")


if __name__ == "__main__":
    sys.exit(main())
