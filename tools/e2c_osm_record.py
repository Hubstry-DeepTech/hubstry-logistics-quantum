#!/usr/bin/env python3
"""Grava artifacts/osm.json (proveniencia do extrato OSM) a partir de variaveis de ambiente do workflow."""

import argparse
import datetime
import json
import os

ap = argparse.ArgumentParser()
ap.add_argument("--out", required=True)
args = ap.parse_args()
bbox = [float(x) for x in os.environ["EXTRACT_BBOX"].split(",")]
doc = {
    "url": os.environ["PBF_URL"],
    "version": os.environ["PBF_URL"].rsplit("/", 1)[-1],
    "pbf_sha256": os.environ["PBF_SHA"],
    "extract_sha256": os.environ["EX_SHA"],
    "extract_bbox": bbox,
    "retrieved_at": datetime.date.today().isoformat(),
}
with open(args.out, "w", encoding="utf-8") as fh:
    json.dump(doc, fh, indent=1)
