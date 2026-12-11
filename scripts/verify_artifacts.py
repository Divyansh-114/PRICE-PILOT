"""Check offline recovery artifacts before any model can be deserialized."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]


def verify(source, digest, label):
    if hashlib.file_digest(source, "sha256").hexdigest() != digest:
        raise SystemExit(f"Checksum mismatch: {label}")
    print(f"Verified {label}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--research-zip", type=Path)
    parser.add_argument("--original-notebook", type=Path)
    args = parser.parse_args()
    manifest = json.loads((ROOT / "MODEL_ARTIFACT_MANIFEST.json").read_text(encoding="utf-8-sig"))
    for artifact in manifest["tracked"]:
        path = ROOT / artifact["path"]
        with path.open("rb") as source:
            verify(source, artifact["sha256"], artifact["path"])
        if unpacked := artifact.get("uncompressed_sha256"):
            with gzip.open(path, "rb") as source:
                verify(source, unpacked, artifact["path"] + " (decompressed)")
    if args.original_notebook:
        with args.original_notebook.open("rb") as source:
            verify(source, manifest["original_notebook"]["sha256"], "Original training notebook")
    if args.research_zip:
        with args.research_zip.open("rb") as source:
            verify(source, manifest["research"]["zip_sha256"], "Colab export")
        with ZipFile(args.research_zip) as archive:
            for name, digest in manifest["research"]["members"].items():
                with archive.open(name) as source:
                    verify(source, digest, name)


if __name__ == "__main__":
    main()
