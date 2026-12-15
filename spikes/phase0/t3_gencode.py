"""Task 3 spike: do the GENCODE files download, and do they keep the promise?

Answers the ten questions in docs/tasks/phase0-risk-tests.md, Task 3.
Downloads go to data/ (git-ignored).  Run with:
    uv run --with polars python spikes/phase0/t3_gencode.py
"""

from __future__ import annotations

import hashlib
import os
import resource
import subprocess
import time

import polars as pl

BASE = "https://ftp.ebi.ac.uk/pub/databases/gencode/Gencode_human"
RELEASES = {
    "v38": "release_38/gencode.v38.annotation.gtf.gz",
    "v19": "release_19/gencode.v19.annotation.gtf.gz",
}
COLS = ["seqname", "source", "feature", "start", "end", "score", "strand", "frame", "attributes"]


def meg_by(b: int) -> str:
    return f"{b / 1e6:.1f} MB"


def rss_mb() -> int:
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024


def md5_file(path: str) -> str:
    return hashlib.md5(open(path, "rb").read()).hexdigest()


def download(url: str, dest: str) -> tuple[int, float, str]:
    # curl is used because it handles the EBI server's throttle-with-refusal
    # behaviour via retries/backoff; urllib urlretrieve is refused outright.
    if os.path.exists(dest) and os.path.getsize(dest) > 40_000_000:
        size = os.path.getsize(dest)
        sha = hashlib.sha256(open(dest, "rb").read()).hexdigest()
        return size, -1.0, sha
    t0 = time.perf_counter()
    subprocess.run(
        ["curl", "-sS", "-L", "--retry", "20", "--retry-all-errors",
         "--retry-delay", "20", "-o", dest, url],
        check=True,
    )
    dt = time.perf_counter() - t0
    size = os.path.getsize(dest)
    sha = hashlib.sha256(open(dest, "rb").read()).hexdigest()
    return size, dt, sha


def read_gtf(path: str) -> pl.DataFrame:
    return pl.read_csv(
        path,
        separator="\t",
        has_header=False,
        comment_prefix="#",
        new_columns=COLS,
        schema_overrides={"start": pl.Int64, "end": pl.Int64},
        ignore_errors=False,
    )


def examples(ser: pl.Series, n: int = 2) -> "list":
    return ser.drop_nulls().head(n).to_list()


def process(release: str, gz_path: str) -> dict:
    out: dict = {}
    rss_0 = rss_mb()
    t0 = time.perf_counter()
    df = read_gtf(gz_path)
    out["parse_seconds"] = time.perf_counter() - t0
    out["rss_before_mb"] = rss_0
    out["rss_after_mb"] = rss_mb()
    out["rows"] = df.height

    df = df.with_columns([
        pl.col("attributes").str.extract(r'gene_id "([^"]+)"').alias("gene_id"),
        pl.col("attributes").str.extract(r'transcript_id "([^"]+)"').alias("transcript_id"),
        pl.col("attributes").str.extract(r'gene_type "([^"]+)"').alias("gene_type"),
        pl.col("attributes").str.extract(r'gene_biotype "([^"]+)"').alias("gene_biotype"),
    ])
    out["estimated_size"] = meg_by(df.estimated_size(unit="b"))

    feat = df.group_by("feature").len().sort("len", descending=True)
    out["features"] = {r["feature"]: r["len"] for r in feat.rows(named=True)}

    tx = df.filter(pl.col("feature") == "transcript")
    out["first_tx_attributes"] = df.filter(pl.col("feature") == "transcript")["attributes"][0]
    out["tx_rows"] = tx.height
    out["missing_gene_id"] = tx.filter(pl.col("gene_id").is_null()).height
    out["missing_transcript_id"] = tx.filter(pl.col("transcript_id").is_null()).height

    for field in ("gene_id", "transcript_id"):
        s = tx[field]
        is_plain = s.str.contains(r"\.\d+$")
        is_par_y = s.str.ends_with("_PAR_Y")
        out[f"{field}_plain_ver"] = is_plain.sum()
        out[f"{field}_par_y"] = is_par_y.sum()
        out[f"{field}_other"] = (~is_plain & ~is_par_y & ~s.is_null()).sum()
        out[f"{field}_par_y_examples"] = examples(s.filter(is_par_y))
        out[f"{field}_other_examples"] = examples(s.filter(~is_plain & ~is_par_y))

    dup = tx.group_by("transcript_id").len().filter(pl.col("len") > 1)
    out["dup_transcript_ids"] = dup.height
    if dup.height:
        dup_ids = dup["transcript_id"].to_list()
        dup_rows = tx.filter(pl.col("transcript_id").is_in(dup_ids))
        out["dup_by_chrom"] = {r["seqname"]: r["n"] for r in
                               dup_rows.unique(subset=["seqname", "transcript_id"]).group_by("seqname").len().rows(named=True)}
        out["dup_disagree_gene"] = dup_rows.group_by("transcript_id").agg(pl.col("gene_id").n_unique()).filter(pl.col("gene_id") > 1).height

    out["txid_many_genes"] = tx.group_by("transcript_id").agg(pl.col("gene_id").n_unique()).filter(pl.col("gene_id") > 1).height
    out["gene_type_null"] = tx.filter(pl.col("gene_type").is_null()).height
    out["gene_biotype_null"] = tx.filter(pl.col("gene_biotype").is_null()).height

    tids = tx["transcript_id"].drop_nulls()
    out["tx_ids_with_ver"] = set(tids.to_list())
    out["tx_ids_stem"] = set(tids.str.replace(r"\.\d+$", "").to_list())
    out["tx_count_unique"] = len(out["tx_ids_with_ver"])
    return out


def main() -> None:
    results: dict = {}
    for rel, suffix in RELEASES.items():
        gz = f"data/gencode.{rel}.annotation.gtf.gz"
        url = f"{BASE}/{suffix}"
        print("=" * 72)
        print(f"release {rel}: {url}")
        size, dt, sha = download(url, gz)
        print(f"  Q1 size {size} bytes ({meg_by(size)}), download {dt:.1f}s")
        print(f"     sha256(.gz) {sha}")

        md5url = f"{BASE}/{suffix.rsplit('/', 1)[0]}/MD5SUMS"
        fname = suffix.rsplit("/", 1)[1]
        md5text = subprocess.run(
            ["curl", "-sS", "-L", "--retry", "10", "--retry-all-errors",
             "--retry-delay", "15", md5url],
            capture_output=True, text=True, check=True,
        ).stdout
        entry = [ln for ln in md5text.splitlines() if fname in ln]
        print(f"  Q2 MD5SUMS present in dir: {bool(entry)} -> {entry}")
        if entry:
            expected = entry[0].split()[0]
            actual = md5_file(gz)
            print(f"     downloaded file MD5 {actual}; matches published MD5: {actual == expected}")

        r = process(rel, gz)
        results[rel] = r
        print(f"  Q10 parse {r['parse_seconds']:.1f}s; rss {r['rss_before_mb']} -> {r['rss_after_mb']} MB "
              f"(df est {r['estimated_size']})")
        print(f"  Q3 rows {r['rows']}; features {r['features']}")
        print(f"  Q3/Q8 first transcript attributes:\n      {r['first_tx_attributes']}")
        print(f"  Q4 tx rows {r['tx_rows']}; missing gene_id {r['missing_gene_id']}; "
              f"missing transcript_id {r['missing_transcript_id']}")
        for f in ("gene_id", "transcript_id"):
            print(f"  Q5 {f}: plain .N {r[f'{f}_plain_ver']}, _PAR_Y {r[f'{f}_par_y']} "
                  f"eg {r[f'{f}_par_y_examples']}, other {r[f'{f}_other']} eg {r[f'{f}_other_examples']}")
        print(f"  Q6 dup transcript_ids {r['dup_transcript_ids']}; by chrom {r.get('dup_by_chrom')}; "
              f"dup disagreement on gene_id {r.get('dup_disagree_gene')}")
        print(f"  Q7 transcript_id -> >1 gene_id: {r['txid_many_genes']}")
        print(f"  Q8 gene_type null {r['gene_type_null']}; gene_biotype null {r['gene_biotype_null']}")
        print(f"     unique transcript_ids (with version) {r['tx_count_unique']}")
        time.sleep(30)

    a, b = results["v38"], results["v19"]
    print("=" * 72)
    print("Q9 overlap in transcript_id between releases:")
    print("  with version:", len(a["tx_ids_with_ver"] & b["tx_ids_with_ver"]))
    print("  version removed:", len(a["tx_ids_stem"] & b["tx_ids_stem"]))
    print("  v38 unique(with ver) vs v19 unique(with ver):",
          len(a["tx_ids_with_ver"]), len(b["tx_ids_with_ver"]))


if __name__ == "__main__":
    main()
