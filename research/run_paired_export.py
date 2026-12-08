"""Read trusted original training artifact only; export diagnostic holdout pairs."""
import argparse
from pathlib import Path
import hashlib
import json
import joblib
import pandas as pd
from paired_export import VARIABLES, MODELS, export_pairs

def main():
    p = argparse.ArgumentParser()
    p.add_argument("source", type=Path)
    p.add_argument("destination", type=Path)
    args = p.parse_args()
    src, dst = args.source.resolve(), args.destination.resolve()
    if src == dst or src in dst.parents or dst in src.parents:
        raise ValueError("Source and destination must be separate")
    dst.mkdir(parents=True, exist_ok=False)
    d = pd.read_parquet(src / "paired.parquet")
    manifest = {"source_run": 47529963723, "issuance_verified": False,
                "promotion_allowed": False, "variables": {}}
    for v in VARIABLES:
        paths = {m: src / f"{v}_{m}.joblib" for m in MODELS}
        models = {m: joblib.load(path) for m, path in paths.items()}
        out = export_pairs(d, v, models)
        counts = out.groupby(["location","lead","split"]).size()
        if len(counts) != 84 or (counts <= 0).any():
            raise ValueError(f"Incomplete holdout groups: {v}")
        file = dst / f"{v}.parquet"
        out.to_parquet(file, index=False)
        manifest["variables"][v] = {"rows": len(out), "groups": len(counts),
            "sha256": hashlib.sha256(file.read_bytes()).hexdigest()}
        print(v, manifest["variables"][v], flush=True)
    (dst / "manifest.json").write_text(json.dumps(manifest, indent=2))

if __name__ == "__main__":
    main()
