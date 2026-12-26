"""Command-line interface for the local library."""
import argparse
import os
import re
import sys
from pathlib import Path

import engine


def parse_topics(value):
    topics = list(dict.fromkeys(t.strip() for t in re.split("[,，]", value)))
    for t in topics:
        if (not t or len(t) > 64 or t.endswith(".") or
                re.search(r'[<>:"/\\|?*\x00-\x1f]', t) or
                re.fullmatch(r"(?i)(con|prn|aux|nul|com\d|lpt\d)(\..*)?", t)):
            raise argparse.ArgumentTypeError(f"无效主题 {t!r}")
    return topics


def collect(root, kind, single):
    suffixes = {".pdf"} if kind == "paper" else {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
    if single:
        if not root.is_file() or root.suffix.lower() != ".pdf" or root.is_symlink():
            raise ValueError("请指定普通 PDF 文件")
        return [root.resolve()]
    if not root.is_dir():
        raise ValueError(f"目录不存在 {root}")
    root = root.resolve()
    return sorted(p for p in root.rglob("*") if p.suffix.lower() in suffixes
                  and p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(root)
                  and "__MACOSX" not in p.parts and not p.name.startswith("._")
                  and not {".local", ".venv", ".git"}.intersection(p.relative_to(root).parts))


def organize(db, path, root, topics, preview, single=False):
    if path.parent == root and root.name in topics and root.parent != root and single:
        root = root.parent
    folder = root / engine.classify(path, topics, db)
    if folder.is_symlink() or folder.resolve().parent != root:
        raise ValueError("主题目录指向外部路径")
    if path.parent == folder:
        return "已归档", path
    dest = folder / path.name
    i = 1
    while os.path.lexists(dest):
        dest = folder / f"{path.stem} ({i}).pdf"
        i += 1
    if preview:
        return "预览", dest
    folder.mkdir(exist_ok=True)
    # Reserve a new name exclusively. Never replace an existing paper.
    with dest.open("xb"):
        pass
    try:
        path.replace(dest)
    except OSError:
        dest.unlink(missing_ok=True)
        raise
    with db:
        db.execute("DELETE FROM chunks WHERE path=?", (str(dest),))
        db.execute("UPDATE chunks SET path=? WHERE path=?", (str(dest), str(path)))
    return "已移动", dest


def arguments():
    parser = argparse.ArgumentParser(description="本地多模态文献与图片助手")
    sub = parser.add_subparsers(dest="cmd", required=True)
    for name in ("index_papers", "index_images", "add_paper", "organize_papers",
                 "search_paper", "search_image"):
        p = sub.add_parser(name)
        if name.startswith("search"):
            p.add_argument("query")
            p.add_argument("-k", "--top-k", type=int, default=5)
            p.add_argument("--files-only", action="store_true")
        else:
            p.add_argument("path", type=Path)
            if name in ("add_paper", "organize_papers"):
                p.add_argument("--topics", type=parse_topics, required=True)
                p.add_argument("--dry-run", action="store_true", help="预览，不移动文件")
    return parser.parse_args()


def main():
    args = arguments()
    kind = "image" if "image" in args.cmd else "paper"
    db = engine.database()
    if args.cmd.startswith("search"):
        if args.top_k < 1 or not args.query.strip():
            raise ValueError("请提供非空查询和正数 k")
        hits = engine.search(db, kind, args.query, args.top_k)
        if not hits:
            print("当前模型下无有效索引，请先导入文件。", file=sys.stderr)
            return 1
        for path, (score, page, body) in hits:
            if args.files_only:
                print(path)
            else:
                location = f" · 第 {page} 页" if page else ""
                print(f"{score:.4f}{location}  {os.path.relpath(path) if Path(path).drive == Path.cwd().drive else path}")
                print("  " + body[:230] + ("…" if len(body) > 230 else ""))
        return 0
    single = args.cmd == "add_paper"
    root = args.path.resolve().parent if single else args.path.resolve()
    files = collect(args.path, kind, single)
    if not files:
        raise ValueError("未找到支持的文件")
    failed = 0
    for i, path in enumerate(files, 1):
        try:
            if args.cmd.startswith("index"):
                status = "已索引" if engine.index(db, path, kind) else "未改变"
                dest = path
            else:
                status, dest = organize(db, path, root, args.topics, args.dry_run, single=single)
            print(f"[{i}/{len(files)}] {status}  {os.path.relpath(dest, root)}", flush=True)
        except Exception as exc:
            failed += 1
            print(f"[{i}/{len(files)}] 失败 {path.name}  {exc}", file=sys.stderr)
            if isinstance(exc, RuntimeError):
                raise
    print(f"共 {len(files)} 个文件，成功 {len(files)-failed}，失败 {failed}")
    return int(bool(failed))


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    try:
        sys.exit(main())
    except (OSError, RuntimeError, ValueError) as error:
        sys.exit(str(error))
