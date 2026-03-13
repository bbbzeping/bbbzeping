# OSRM nearest destination + shortest path example

This repository contains a ready-to-run example that:

1. Finds the nearest destination for each origin using OSRM table results.
2. Fetches the shortest path geometry for each selected origin->destination pair.

## Files

- `examples/origins.csv`
- `examples/destinations.csv`
- `examples/od_matrix.csv` (optional candidate pairs)
- `osrm_nearest_and_paths.py`

## CSV schemas

`origins.csv`

```csv
origin_id,lon,lat
O1,103.851959,1.290270
```

`destinations.csv`

```csv
dest_id,lon,lat
D1,103.845000,1.300000
```

`od_matrix.csv` (optional)

```csv
origin_id,dest_id
O1,D1
```

## Run OSRM (example with Docker)

```bash
docker run --rm -t -v $(pwd)/data:/data osrm/osrm-backend osrm-extract -p /opt/car.lua /data/network.osm.pbf
docker run --rm -t -v $(pwd)/data:/data osrm/osrm-backend osrm-partition /data/network.osrm
docker run --rm -t -v $(pwd)/data:/data osrm/osrm-backend osrm-customize /data/network.osrm
docker run --rm -it -p 5000:5000 -v $(pwd)/data:/data osrm/osrm-backend osrm-routed --algorithm mld /data/network.osrm
```

## Run nearest + paths script

```bash
python3 osrm_nearest_and_paths.py \
  --origins examples/origins.csv \
  --destinations examples/destinations.csv \
  --od-matrix examples/od_matrix.csv \
  --base-url http://localhost:5000 \
  --profile driving \
  --optimize-by duration \
  --output-csv nearest_destination.csv \
  --output-geojson shortest_paths.geojson
```

Outputs:

- `nearest_destination.csv`
- `shortest_paths.geojson`
