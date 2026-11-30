"""Unpack registered public OOD parquet files into original image bytes + raw annotations.

Run once with an interpreter that has pyarrow (not a project dependency), e.g.:
    python -I scripts/extract_public_ood.py --root . \
        --registration configs/ood/reference_ood_v1.json
Image bytes are written unchanged; annotations are copied verbatim; no labels are created here.
"""

import argparse
import hashlib
import json
from pathlib import Path

import pyarrow.parquet as pq


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def extension(payload):
    if payload.startswith(b"\xff\xd8"):
        return "jpg"
    if payload.startswith(b"\x89PNG"):
        return "png"
    raise ValueError("unsupported image format")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--registration", type=Path, required=True)
    args = parser.parse_args()
    root = args.root.resolve()
    sources = json.loads((root / args.registration).read_text(encoding="utf-8"))["slices"][
        "public_real_cross_lingual"
    ]["sources"]
    for name, source in sources.items():
        parquet = root / source["file"]
        if sha(parquet) != source["sha256"]:
            raise ValueError(f"{name}: parquet differs from registration")
        out = root / "data/processed/ood_reference_v1/public" / name
        (out / "images").mkdir(parents=True, exist_ok=False)
        table = pq.read_table(parquet)
        files, rows = {}, []
        for index, row in enumerate(table.to_pylist()):
            payload = row.pop("image")["bytes"]
            stem = f"{index:04d}"
            path = out / "images" / f"{stem}.{extension(payload)}"
            path.write_bytes(payload)
            files[f"images/{path.name}"] = hashlib.sha256(payload).hexdigest()
            rows.append({"row": index, "image": f"images/{path.name}", **row})
        with (out / "annotations.jsonl").open("x", encoding="utf-8") as stream:
            for row in rows:
                stream.write(json.dumps(row, ensure_ascii=False) + "\n")
        files["annotations.jsonl"] = sha(out / "annotations.jsonl")
        manifest = {
            "protocol": "public_ood_extract_v1",
            "source": name,
            "parquet_sha256": source["sha256"],
            "revision": source["revision"],
            "rows": len(rows),
            "files": files,
            "complete": True,
        }
        (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        print(name, len(rows))


if __name__ == "__main__":
    main()
