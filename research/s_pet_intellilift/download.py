"""Download and verify the real Petrobras 3W 2.0.0 WELL Parquet instances.

Only real WELL-*.parquet files are downloaded; simulated and hand-drawn cohorts
are deliberately excluded. Every file is checked against the Git blob SHA from
the pinned upstream commit before it is accepted.
"""
from __future__ import annotations
import argparse, concurrent.futures, hashlib, json, shutil, time
from pathlib import Path
import requests

COMMIT = "ecf94f62529355e07c358bac51edea903ebaa694"
API = f"https://api.github.com/repos/petrobras/3W/git/trees/{COMMIT}?recursive=1"
RAW = f"https://raw.githubusercontent.com/petrobras/3W/{COMMIT}/"


def git_blob_hash(path: Path) -> str:
    size = path.stat().st_size
    h = hashlib.sha1()
    h.update(f"blob {size}\0".encode("ascii"))
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def file_hashes(path: Path) -> tuple[str, str]:
    sha = hashlib.sha256()
    size = 0
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            size += len(chunk)
            sha.update(chunk)
    return sha.hexdigest(), git_blob_hash(path)


def fetch_one(item: dict, dataset_root: Path, subset_root: Path | None) -> dict:
    rel = item["path"]
    dest = dataset_root / Path(rel).relative_to("dataset")
    dest.parent.mkdir(parents=True, exist_ok=True)
    expected_size, expected_blob = int(item["size"]), item["sha"]

    if dest.exists() and dest.stat().st_size == expected_size:
        sha256, blob = file_hashes(dest)
        if blob == expected_blob:
            return {"path": rel, "size_bytes": expected_size, "sha256": sha256,
                    "git_blob": blob, "status": "already_verified"}

    if subset_root is not None:
        source = subset_root / Path(rel).relative_to("dataset")
        if source.exists() and source.stat().st_size == expected_size:
            shutil.copy2(source, dest)
            sha256, blob = file_hashes(dest)
            if blob == expected_blob:
                return {"path": rel, "size_bytes": expected_size, "sha256": sha256,
                        "git_blob": blob, "status": "copied_and_verified"}

    url = RAW + rel
    tmp = dest.with_suffix(dest.suffix + ".part")
    last_error = None
    for attempt in range(5):
        try:
            h256 = hashlib.sha256()
            h1 = hashlib.sha1()
            h1.update(f"blob {expected_size}\0".encode("ascii"))
            written = 0
            with requests.get(url, headers={"User-Agent": "IntelliLift-3W-Research"},
                              stream=True, timeout=(20, 120)) as response:
                response.raise_for_status()
                with tmp.open("wb") as f:
                    for chunk in response.iter_content(chunk_size=1024 * 1024):
                        if not chunk:
                            continue
                        written += len(chunk)
                        f.write(chunk)
                        h256.update(chunk)
                        h1.update(chunk)
            blob = h1.hexdigest()
            if written != expected_size or blob != expected_blob:
                raise ValueError(f"verification failed: bytes={written}/{expected_size}, blob={blob}/{expected_blob}")
            tmp.replace(dest)
            return {"path": rel, "size_bytes": written, "sha256": h256.hexdigest(),
                    "git_blob": blob, "status": "downloaded_and_verified"}
        except Exception as exc:
            last_error = repr(exc)
            try:
                tmp.unlink(missing_ok=True)
            except Exception:
                pass
            time.sleep(min(2 ** attempt, 15))
    raise RuntimeError(f"{rel}: {last_error}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--subset-root", type=Path)
    parser.add_argument("--output-root", type=Path, default=Path("research-data/intellilift/petrobras-3w-v2.0.0"))
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()

    response = requests.get(API, headers={"Accept": "application/vnd.github+json",
                                          "User-Agent": "IntelliLift-3W-Research"}, timeout=60)
    response.raise_for_status()
    tree = response.json()
    if tree.get("truncated"):
        raise RuntimeError("GitHub tree response was truncated; refusing incomplete download.")
    real = [x for x in tree["tree"] if x["type"] == "blob" and
            x["path"].startswith("dataset/") and x["path"].endswith(".parquet") and
            "/WELL-" in x["path"]]
    if len(real) != 1119:
        raise RuntimeError(f"Expected 1,119 real instances at pinned source commit; found {len(real)}.")

    dataset_root = args.output_root / "dataset"
    dataset_root.mkdir(parents=True, exist_ok=True)
    results, errors = [], []
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(fetch_one, item, dataset_root, args.subset_root): item for item in real}
        for i, future in enumerate(concurrent.futures.as_completed(futures), start=1):
            try:
                results.append(future.result())
            except Exception as exc:
                errors.append(str(exc))
            if i % 50 == 0 or i == len(futures):
                print(f"PROGRESS {i}/{len(futures)} verified={len(results)} errors={len(errors)}", flush=True)

    ini_url = RAW + "dataset/dataset.ini"
    ini_response = requests.get(ini_url, timeout=60)
    ini_response.raise_for_status()
    ini_path = dataset_root / "dataset.ini"
    ini_path.write_bytes(ini_response.content)
    if b"DATASET = 2.0.0" not in ini_response.content:
        raise RuntimeError("Upstream dataset.ini did not confirm version 2.0.0.")

    if errors:
        raise RuntimeError(f"{len(errors)} files failed verification. First errors: {errors[:10]}")
    results.sort(key=lambda x: x["path"])
    manifest = {
        "dataset": "Petrobras 3W Dataset 2.0.0",
        "source_url": "https://github.com/petrobras/3W",
        "source_commit": COMMIT,
        "license": "CC BY 4.0 for data files; attribute Petrobras",
        "cohort": "real WELL-*.parquet instances only; simulated and hand-drawn instances excluded",
        "instance_count": len(results),
        "total_bytes": sum(x["size_bytes"] for x in results),
        "verified_files": len(results),
        "all_git_blob_hashes_match": all(x["git_blob"] == next(y["sha"] for y in real if y["path"] == x["path"]) for x in results),
        "dataset_ini_sha256": hashlib.sha256(ini_response.content).hexdigest(),
        "files": results,
    }
    manifest_path = Path("research/s_pet_intellilift/full_dataset_manifest.json")
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in manifest.items() if k != "files"}, indent=2), flush=True)


if __name__ == "__main__":
    main()
