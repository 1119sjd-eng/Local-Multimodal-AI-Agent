"""Run the appendix benchmark in an isolated library. See README for details."""
import argparse
import csv
import re
import shutil
import time
import urllib.request
from pathlib import Path

import pymupdf

import engine
from main import organize

BASE = Path(__file__).resolve().parent
DOCS = BASE / "docs"
PAPERS = BASE / ".local" / "official"


def read_cases():
    with (DOCS / "cases.csv").open(encoding="utf-8-sig") as source:
        cases = list(csv.DictReader(source))
    ids = {row["id"] for row in cases}
    if len(ids) != 50 or len(cases) != 50 or any(not re.fullmatch(r"\d{4}\.\d{4,5}", x) for x in ids):
        raise ValueError("测试清单必须包含 50 个不同的 arXiv 编号")
    return cases


def locate(cases):
    files = {}
    for row in cases:
        key = row["id"]
        paths = list(PAPERS.rglob(key + ".pdf"))
        if len(paths) > 1:
            raise ValueError(f"重复文件 {key}")
        if paths:
            path = paths[0]
            if path.is_symlink() or not path.resolve().is_relative_to(PAPERS):
                raise ValueError(f"路径异常 {key}")
            files[key] = path
    return files


def download(cases):
    PAPERS.mkdir(parents=True, exist_ok=True)
    existing = locate(cases)
    for row in cases:
        key = row["id"]
        if key in existing:
            continue
        target = PAPERS / (key + ".pdf")
        tmp = target.with_suffix(".download")
        try:
            with urllib.request.urlopen("https://arxiv.org/pdf/" + key, timeout=120) as src:
                with tmp.open("wb") as dst:
                    shutil.copyfileobj(src, dst)
            with pymupdf.open(tmp, filetype="pdf") as pdf:
                if not pdf.page_count or pdf.needs_pass:
                    raise ValueError("PDF 不可读")
            tmp.rename(target)
            print("下载完成", key, flush=True)
        except Exception as exc:
            print("下载失败", key, exc, flush=True)
        time.sleep(3)


def score(rows):
    n = len(rows)
    agree = sum(r["reference"] == r["prediction"] for r in rows)
    first = sum(r["rank"] == 1 for r in rows)
    three = sum(r["rank"] <= 3 for r in rows)
    return "  ".join(f"{k} {v}/{n} ({v/n:.1%})" for k, v in
                     [("分类一致", agree), ("Top-1", first), ("Top-3", three)])


def evaluate(cases, files, db):
    topics = list(dict.fromkeys(row["reference"] for row in cases))
    for key, path in files.items():
        engine.index(db, path, "paper")
        print("已索引", key, flush=True)
    for key, path in files.items():
        status, dest = organize(db, path, PAPERS, topics, False)
        files[key] = dest
        print(status, key, dest.parent.name, flush=True)

    measure(cases, files, db)


def measure(cases, files, db):
    topics = list(dict.fromkeys(row["reference"] for row in cases))
    # Limit the candidate set to the files in this experiment, including on reruns.
    db.execute("CREATE TEMP TABLE selected(path TEXT PRIMARY KEY)")
    db.executemany("INSERT INTO selected VALUES (?)", [(str(p),) for p in files.values()])
    db.execute("CREATE TEMP VIEW chunks AS SELECT c.* FROM main.chunks c JOIN selected USING(path)")
    results = []
    for row in cases:
        key = row["id"]
        if key not in files:
            continue
        path = files[key]
        with pymupdf.open(path) as pdf:
            pages = pdf.page_count
        chunks, indexed_pages = db.execute(
            "SELECT count(*),count(DISTINCT page) FROM chunks WHERE path=?", (str(path),)
        ).fetchone()
        hits = engine.search(db, "paper", row["query"], len(files))
        if len(hits) != len(files):
            raise RuntimeError("候选库不完整，请检查文件状态后重试")
        order = [Path(p).stem for p, _ in hits]
        rank = order.index(key) + 1
        results.append(dict(**row, prediction=path.parent.name, pages=pages,
                            indexed_pages=indexed_pages, chunks=chunks, rank=rank,
                            target_page=hits[rank-1][1][1], top1=order[0],
                            top2=order[1], top3=order[2]))
        print(key, "目标排名", rank, "前三名", *order[:3], flush=True)
    with (DOCS / "results.csv").open("w", newline="", encoding="utf-8-sig") as out:
        writer = csv.DictWriter(out, fieldnames=list(results[0]))
        writer.writeheader()
        writer.writerows(results)
    for topic in topics:
        group = [r for r in results if r["reference"] == topic]
        if group:
            print(topic, score(group))
    print("合计", score(results))
    print("PDF 页数", sum(r["pages"] for r in results), "索引页数",
          sum(r["indexed_pages"] for r in results), "片段", sum(r["chunks"] for r in results))


def main():
    parser = argparse.ArgumentParser(description="附录论文评测，会在 .local/official 中按预测主题归档 PDF")
    parser.add_argument("--download", action="store_true", help="先从 arXiv 下载缺少的 PDF")
    parser.add_argument("--partial", action="store_true", help="仅评测已经下载的论文，至少 3 篇")
    args = parser.parse_args()
    cases = read_cases()
    if args.download:
        download(cases)
    files = locate(cases)
    missing = [r["id"] for r in cases if r["id"] not in files]
    if missing:
        print("缺少", *missing)
        if not args.partial or len(files) < 3:
            raise SystemExit("请执行 python benchmark.py --download 补齐数据")
    engine.HOME = BASE / ".local" / "benchmark"
    db = engine.database()
    try:
        evaluate(cases, files, db)
    finally:
        db.close()


if __name__ == "__main__":
    main()
