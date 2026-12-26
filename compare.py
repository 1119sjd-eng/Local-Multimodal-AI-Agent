"""Compare the archived baseline, vector-only prediction and the latest benchmark."""
import csv
from collections import Counter

import benchmark
import classification
import engine


def read_table(name):
    with (benchmark.DOCS / name).open(encoding="utf-8-sig") as f:
        return {r["id"]: r for r in csv.DictReader(f)}


def main():
    cases = benchmark.read_cases()
    files = benchmark.locate(cases)
    old, new = read_table("baseline.csv"), read_table("results.csv")
    topics = list(dict.fromkeys(r["reference"] for r in cases))
    if len(files) != 50 or old.keys() != new.keys() or new.keys() != files.keys():
        raise SystemExit("请先完成 50 篇论文评测")
    results = []
    for row in cases:
        key = row["id"]
        if any(old[key][k] != v or new[key][k] != v for k, v in row.items()):
            raise ValueError(f"{key} 评测题目或参考分组发生变化")
        title, text, found = classification.front_matter(files[key])
        if not text:
            raise ValueError(f"{key} 没有文字层，无法完成向量单独对照")
        ranked = classification.shortlist(title, text, topics, engine.EMBED, engine.embed)
        results.append(dict(id=key, title=row["title"], section="摘要" if found else "正文开头",
                            reference=row["reference"], baseline=old[key]["prediction"],
                            vector=ranked[0], current=new[key]["prediction"]))
    with (benchmark.DOCS / "comparison.csv").open("w", encoding="utf-8-sig", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=list(results[0]))
        writer.writeheader()
        writer.writerows(results)
    for name in ("baseline", "vector", "current"):
        print(name, sum(r[name] == r["reference"] for r in results), "/", len(results))
    print("输入", dict(Counter(r["section"] for r in results)))
    print("向量与最终结果不一致", sum(r["vector"] != r["current"] for r in results))


if __name__ == "__main__":
    main()
