"""Reading and writing a dataset on disk.

Layout::

    <dir>/header.json            dataset header, branches, batch_order
    <dir>/batches/<batch_id>.json  one ingestion batch each (records, coverage)

``batch_order`` in the header is the ordered sequence of batches (Q-S3); file
names carry no ordering meaning. Output is deterministic (sorted keys, fixed
separators, LF line endings) so identical datasets are byte-identical.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path


class DatasetFormatError(ValueError):
    """The dataset on disk cannot be read as a dataset at all."""


def _dump(obj, *, indent=None) -> str:
    return json.dumps(obj, sort_keys=True, indent=indent,
                      separators=(",", ": ") if indent else (",", ":"), ensure_ascii=False) + "\n"


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def write_dataset(dataset: dict, directory: str | Path) -> None:
    root = Path(directory)
    header = {k: v for k, v in dataset.items() if k != "batches"}
    _write(root / "header.json", _dump(header, indent=2))
    for batch in dataset["batches"]:
        _write(root / "batches" / f"{batch['batch_id']}.json", _dump(batch))


def read_dataset(directory: str | Path) -> dict:
    root = Path(directory)
    try:
        header = json.loads((root / "header.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise DatasetFormatError(f"cannot read header.json in {root}: {exc}") from exc
    if not isinstance(header, dict) or not isinstance(header.get("batch_order"), list):
        raise DatasetFormatError("header.json must be an object with a batch_order list")
    batches = []
    for batch_id in header["batch_order"]:
        try:
            batches.append(json.loads(
                (root / "batches" / f"{batch_id}.json").read_text(encoding="utf-8")))
        except (OSError, json.JSONDecodeError, TypeError) as exc:
            raise DatasetFormatError(f"cannot read batch {batch_id!r}: {exc}") from exc
    return {**header, "batches": batches}


def dataset_sha256(dataset: dict) -> str:
    """Content hash of the raw dataset (provenance for a run)."""
    return hashlib.sha256(_dump(dataset).encode("utf-8")).hexdigest()


def write_truth(truth_bundle: dict, directory: str | Path) -> None:
    root = Path(directory)
    _write(root / "ground_truth.json", _dump(truth_bundle["ground_truth"], indent=2))
    _write(root / "manifest.json", _dump(truth_bundle["manifest"], indent=2))
