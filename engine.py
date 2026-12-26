"""Local inference and persistent, model-specific vector indexes."""
import base64
import io
import json
import os
import sqlite3
from itertools import islice
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

EMBED = os.getenv("EMBED_MODEL", "qwen3-embedding:0.6b")
VISION = os.getenv("VISION_MODEL", "qwen3-vl:2b")
CHAT = os.getenv("CHAT_MODEL", "qwen2.5:7b")
HOME = Path(__file__).resolve().parent / ".local"
HTTP = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def call(route, model, **kw):
    if "cloud" in model.lower():
        raise ValueError("只允许本地模型")
    data = json.dumps(dict(model=model, **kw)).encode()
    req = urllib.request.Request("http://127.0.0.1:11434/api/" + route, data,
                                 {"Content-Type": "application/json"})
    try:
        with HTTP.open(req, timeout=300) as res:
            return json.load(res)
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"{model}: {exc.read().decode()[:300]}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError("请启动本机 Ollama 服务") from exc


def embed(texts):
    for start in range(0, len(texts), 12):
        items = texts[start:start + 12]
        result = call("embed", EMBED, input=items, options={"num_ctx": 2048})
        vs = np.asarray(result["embeddings"], dtype="<f4")
        norms = np.linalg.norm(vs, axis=1, keepdims=True)
        if len(vs) != len(items) or not np.all(np.isfinite(norms) & (norms > 0)):
            raise ValueError("无效向量")
        yield from vs / norms


def generate(model, prompt, tokens, **kwargs):
    # The thinking renderer can consume the entire budget before captioning.
    if model == "qwen3-vl:2b" and "images" in kwargs:
        prompt = ("<|im_start|>user\n[img-0]" + prompt + "<|im_end|>\n"
                  "<|im_start|>assistant\n<think>\n\n</think>\n\n")
        kwargs["raw"] = True
    result = call("generate", model, prompt=prompt, stream=False, think=False,
                  options={"temperature": 0, "seed": 42, "num_predict": tokens, "num_ctx": 4096},
                  **kwargs)
    return result["response"].strip()


def caption(path):
    buf = io.BytesIO()
    with Image.open(path) as im:
        im.thumbnail((448, 448))
        ImageOps.exif_transpose(im).convert("RGB").save(buf, "JPEG", quality=90)
    desc = generate(VISION, "用一句中文描述照片的场景、主体、颜色和动作，限50字。", 128,
                    images=[base64.b64encode(buf.getvalue()).decode()])
    if not desc:
        raise ValueError("图片描述为空")
    return [(0, desc)]


def pages(path):
    import pymupdf
    with pymupdf.open(path) as doc:
        scanned = not any(p.get_text().strip() for p in doc)
        for i, page in enumerate(doc, 1):
            text = " ".join(page.get_text().split())
            if scanned:
                scale = 1200 / max(page.rect.width, page.rect.height)
                pix = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale))
                data = base64.b64encode(pix.tobytes("jpeg")).decode()
                text = generate(VISION, "简要转写此页笔记的标题、关键词和主要内容。"
                                "提取可辨认的公式和文字，不补充原图之外的信息。", 500, images=[data])
                if not text:
                    raise ValueError(f"第 {i} 页视觉转写为空")
                if text == "EMPTY":
                    continue
                text = "【视觉转写】" + " ".join(text.split())
            for start in range(0, len(text), 1400):
                yield i, text[start:start + 1550]
                if start + 1550 >= len(text):
                    break


def classify(path, topics, db):
    from classification import decide, front_matter, shortlist

    title, text, _ = front_matter(path)
    if not text:
        cached = db.execute("SELECT body FROM chunks WHERE path=? AND stamp=? "
                            "ORDER BY rowid LIMIT 2", (str(path), stamp(path)))
        text = " ".join(s for s, in cached)
    if not text:
        samples = pages(path)
        try:
            text = " ".join(s for _, s in islice(samples, 2))
        finally:
            samples.close()
    if not text:
        raise ValueError("没有可提取正文，请先 OCR")
    ranked = shortlist(title, text, topics, EMBED, embed)
    return decide(title, text, ranked, generate, CHAT)


def database():
    HOME.mkdir(exist_ok=True)
    db = sqlite3.connect(HOME / "index.sqlite")
    db.execute("""CREATE TABLE IF NOT EXISTS chunks (
        path TEXT, kind TEXT, model TEXT, stamp TEXT, page INTEGER,
        body TEXT, vec BLOB)""")
    db.execute("CREATE INDEX IF NOT EXISTS files ON chunks(path)")
    return db


def version(kind):
    return EMBED + ("|" + VISION if kind == "image" else "")


def stamp(path):
    st = path.stat()
    return f"{st.st_size}-{st.st_mtime_ns}"


def index(db, path, kind):
    key = str(path), version(kind), stamp(path)
    if db.execute("SELECT 1 FROM chunks WHERE path=? AND model=? AND stamp=?", key).fetchone():
        return False
    rows = caption(path) if kind == "image" else list(pages(path))
    if not rows:
        raise ValueError("没有可提取正文，请先 OCR")
    vectors = list(embed([s for _, s in rows]))
    with db:
        db.execute("DELETE FROM chunks WHERE path=?", (key[0],))
        db.executemany("INSERT INTO chunks VALUES (?,?,?,?,?,?,?)",
                       [(key[0], kind, *key[1:], n, s, v.tobytes())
                        for (n, s), v in zip(rows, vectors)])
    return True


def search(db, kind, query, k):
    task = "Retrieve relevant academic passages" if kind == "paper" else "Retrieve matching image descriptions"
    q = next(embed([f"Instruct: {task}\nQuery: {query}"]))
    best = {}
    valid = {}
    for path, tag, page, body, blob in db.execute(
            "SELECT path,stamp,page,body,vec FROM chunks WHERE kind=? AND model=?",
            (kind, version(kind))):
        if path not in valid:
            try:
                valid[path] = stamp(Path(path)) == tag
            except OSError:
                valid[path] = False
        if valid[path]:
            score = float(np.frombuffer(blob, dtype="<f4") @ q)
            if path not in best or score > best[path][0]:
                best[path] = score, page, body
    return sorted(best.items(), key=lambda x: -x[1][0])[:k]
