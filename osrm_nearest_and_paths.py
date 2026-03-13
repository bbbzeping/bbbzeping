#!/usr/bin/env python3
import argparse
import csv
import json
import urllib.parse
import urllib.request
from pathlib import Path


def read_points(path, id_col):
    rows = []
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for r in reader:
            rows.append({id_col: r[id_col], "lon": float(r["lon"]), "lat": float(r["lat"])})
    return rows


def read_candidates(path):
    if not path:
        return None
    allowed = {}
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for r in reader:
            allowed.setdefault(r["origin_id"], set()).add(r["dest_id"])
    return allowed


def osrm_table(base_url, profile, origins, destinations, annotations):
    all_points = origins + destinations
    coord_str = ";".join(f"{p['lon']},{p['lat']}" for p in all_points)
    src = ";".join(str(i) for i in range(len(origins)))
    dst = ";".join(str(i + len(origins)) for i in range(len(destinations)))
    url = (
        f"{base_url}/table/v1/{profile}/{coord_str}?sources={src}&destinations={dst}"
        f"&annotations={annotations}"
    )
    with urllib.request.urlopen(url) as resp:
        return json.loads(resp.read().decode("utf-8"))


def osrm_route(base_url, profile, origin, destination):
    coords = f"{origin['lon']},{origin['lat']};{destination['lon']},{destination['lat']}"
    q = urllib.parse.urlencode({"overview": "full", "geometries": "geojson", "steps": "false"})
    url = f"{base_url}/route/v1/{profile}/{coords}?{q}"
    with urllib.request.urlopen(url) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data["routes"][0]


def main():
    p = argparse.ArgumentParser(description="Find nearest destination and shortest path per origin via OSRM")
    p.add_argument("--origins", required=True)
    p.add_argument("--destinations", required=True)
    p.add_argument("--od-matrix", default=None, help="Optional CSV with columns: origin_id,dest_id")
    p.add_argument("--base-url", default="http://localhost:5000")
    p.add_argument("--profile", default="driving", choices=["driving", "walking", "cycling"])
    p.add_argument("--optimize-by", default="duration", choices=["duration", "distance"])
    p.add_argument("--output-csv", default="nearest_destination.csv")
    p.add_argument("--output-geojson", default="shortest_paths.geojson")
    args = p.parse_args()

    origins = read_points(args.origins, "origin_id")
    destinations = read_points(args.destinations, "dest_id")
    candidates = read_candidates(args.od_matrix)
    table = osrm_table(args.base_url, args.profile, origins, destinations, "distance,duration")
    durations = table["durations"]
    distances = table["distances"]

    rows = []
    features = []
    for i, origin in enumerate(origins):
        best = None
        allowed = candidates.get(origin["origin_id"]) if candidates else None
        for j, dest in enumerate(destinations):
            if allowed is not None and dest["dest_id"] not in allowed:
                continue
            metric = durations[i][j] if args.optimize_by == "duration" else distances[i][j]
            if metric is None:
                continue
            candidate = (metric, j, dest)
            if best is None or candidate[0] < best[0]:
                best = candidate
        if best is None:
            continue

        _, j, dest = best
        route = osrm_route(args.base_url, args.profile, origin, dest)
        row = {
            "origin_id": origin["origin_id"],
            "nearest_dest_id": dest["dest_id"],
            "duration_sec": round(route["duration"], 3),
            "distance_m": round(route["distance"], 3),
        }
        rows.append(row)
        features.append(
            {
                "type": "Feature",
                "geometry": route["geometry"],
                "properties": {
                    "origin_id": origin["origin_id"],
                    "dest_id": dest["dest_id"],
                    "duration_sec": row["duration_sec"],
                    "distance_m": row["distance_m"],
                },
            }
        )

    with open(args.output_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["origin_id", "nearest_dest_id", "duration_sec", "distance_m"])
        writer.writeheader()
        writer.writerows(rows)

    geojson = {"type": "FeatureCollection", "features": features}
    Path(args.output_geojson).write_text(json.dumps(geojson, indent=2), encoding="utf-8")

    print(f"Wrote {args.output_csv} ({len(rows)} rows)")
    print(f"Wrote {args.output_geojson} ({len(features)} features)")


if __name__ == "__main__":
    main()
