"""Rebuild the two 20261115 HTML reports from their local final PDFs."""
from html import escape
import json
from pathlib import Path
import re

import pdfplumber
import pypdfium2

ROOT = Path(__file__).resolve().parents[1]
DATE = "2026-11-15"
DATE_LABEL = "2026 年 11 月 15 日"

REPORTS = [
    {
        "slug": "edgeshard",
        "short": "EdgeShard",
        "title": "EdgeShard: Efficient LLM Inference via Collaborative Edge Computing",
        "subtitle": "EdgeShard：透過協作式邊緣運算實現高效率的大型語言模型推論",
        "paper": "20261115_EdgeShard_Efficient_LLM_Inference_via_Collaborative_Edge_Computing.pdf",
        "report": "20261115論文心得_EdgeShard Efficient LLM Inference via Collaborative Edge Computing.pdf",
        "venue": "IEEE Internet of Things Journal",
        "year": "2024",
        "tags": ["大型語言模型", "邊緣運算"],
        "summary": "EdgeShard 將大型語言模型的各層部署至多台異質設備，透過動態規劃聯合選擇設備並分割模型。報告整理循序與管線平行推論的最佳化方法，以及頻寬、來源設備與執行策略對延遲和吞吐量的影響。",
        "sections": {
            (1, 245): "概述", (1, 352): "研究背景與動機", (2, 577): "研究目標",
            (3, 181): "系統架構", (4, 272): "研究方法與演算法", (5, 462): "實驗設計",
            (6, 155): "實驗結果與分析", (8, 476): "結論",
        },
        "starts": {
            1: [437, 456, 507, 558, 620, 664, 707],
            2: [212, 233, 319, 427, 470, 513, 613, 654, 710, 767],
            3: [148, 330, 364, 414, 464, 482, 514, 678],
            4: [463, 480, 558, 702, 804],
            5: [103, 151, 183, 231, 440, 669, 732, 755, 777, 800],
            6: [89, 111, 177, 310, 353, 376, 683, 746, 768],
            7: [374, 591, 634],
            8: [346, 369, 432, 510, 544, 579, 614],
        },
        "media": {
            2: [("table", "model-memory")],
            3: [("figure", "Fig. 3. Framework of EdgeLLM"), ("figure", "Fig. 4. Collaborative LLM inference")],
            4: [
                ("figure", "Prefill、Autoregressive Generation 與 KV Cache"),
                ("wide", "TABLE II — LIST OF NOTATIONS"),
                ("formula", "設備間的通訊時間"),
                ("formula", "延遲最佳化的動態規劃遞迴式"),
                ("formula", "管線階段的延遲計算式"),
            ],
            5: [
                ("figure", "Bubbles 與 No-Bubbles 比較圖"),
                ("table", "devices"),
                ("table", "device-specs"),
            ],
            6: [("table", "performance"), ("figure", "Fig. 7 及 Fig. 8. 頻寬對延遲與吞吐量的影響")],
            7: [("figure", "Fig. 9. Impact of source node"), ("figure", "Fig. 10. 不同 profiling 方法的推論效能")],
            8: [("figure", "Fig. 11. Impact of pipeline execution strategy")],
        },
    },
    {
        "slug": "selective-amnesia",
        "short": "Selective Amnesia",
        "title": "Selective Amnesia: Observation Unlearning in Reinforcement Learning",
        "subtitle": "Selective Amnesia：強化學習中的觀察遺忘",
        "paper": "20261115_Selective Amnesia Observation Unlearning in Reinforcement Learning.pdf",
        "report": "20261115論文心得_Selective Amnesia.pdf",
        "venue": "AAMAS",
        "year": "2026",
        "tags": ["強化學習", "機器遺忘"],
        "summary": "報告整理以 Q-learning 為基礎的強化學習遺忘方法 RUL，說明覆寫與回溯更新如何移除指定觀測對決策策略的影響，並以 LINKT Chain、CliffWalking 和 3×3 Gridworld 比較遺忘後與重新訓練所得的策略。",
        "sections": {
            (1, 291): "研究背景與動機", (1, 613): "研究目標與定義",
            (2, 228): "研究方法與演算法", (3, 123): "實驗設計",
            (4, 245): "實驗結果", (5, 91): "結論",
        },
        "starts": {
            1: [400, 507, 550, 662, 678, 695, 728, 762],
            2: [155, 188, 300, 320, 370, 455, 528, 564, 665, 752],
            3: [159, 210, 251, 303, 414, 470, 506, 768],
            4: [112, 147, 168, 188, 209, 356, 392, 444, 705, 756, 792],
            5: [111, 199],
        },
        "media": {
            1: [("formula", "遺忘後的 Bellman 方程式")],
            2: [
                ("formula", "與重新訓練模型的策略一致"),
                ("formula", "Q-Cover 覆寫公式"),
                ("formula", "Q-Backward Substitution 回溯更新公式"),
                ("formula", "Q-Backward Optimization 最佳化公式"),
            ],
            3: [("figure", "LINKT Chain 示意圖"), ("figure", "CliffWalking 示意圖")],
            4: [("table", "accuracy"), ("figure", "Figure 1: g Q-table unlearning under two task settings")],
        },
    },
]

TABLES = {
    "model-memory": ("", ["Model", "Full Precision", "8-bit", "4-bit", "Edge Devices"], [
        ["Llama2-7B", "28GB", "7GB", "3.5GB", "Smartphone(6-12GB)"],
        ["Llama2-13B", "52GB", "13GB", "6.5GB", "Jetson Orin(8-16GB)"],
        ["Llama2-70B", "280GB", "70GB", "35GB", "Jetson AGX(32-64GB)"],
    ]),
    "devices": ("", ["設備", "數量", "記憶體"], [
        ["Jetson AGX Orin", "12 台", "32 GB"],
        ["Jetson Orin NX", "2 台", "16 GB"],
        ["RTX 3090 雲端伺服器", "1 台", "24 GB"],
    ]),
    "device-specs": ("TABLE III — SPECIFICATIONS OF HETEROGENEOUS PHYSICAL DEVICES",
        ["Category", "Device", "Memory", "AI Performance"], [
            ["Edge Device", "Jetson AGX Orin", "32GB", "3.33 TFLOPS"],
            ["Edge Device", "Jetson Orin NX", "16GB", "1.88 TFLOPS"],
            ["Cloud Server", "RTX 3090", "24GB", "36 TFLOPS"],
        ]),
    "performance": ("TABLE IV — PERFORMANCE OF LLM INFERENCE (AVERAGE LATENCY: MILLISECONDS/TOKEN; THROUGHPUT: TOKENS/SECOND)",
        ["", "Latency", "Throughput", "Latency", "Throughput", "Latency", "Throughput"], [
            ["Edge-Solo", "140.34", "24.36", "OOM", "OOM", "OOM", "OOM"],
            ["Cloud-Edge-Even", "227.35", "7.56", "319.44", "4.68", "OOM", "OOM"],
            ["Cloud-Edge-Opt", "140.34", "24.36", "243.45", "4.74", "OOM", "OOM"],
            ["EdgeShard", "75.88", "52.45", "173.43", "10.45", "3086.43", "1.25"],
        ]),
    "accuracy": ("", ["實驗環境", "Unlearning Accuracy"], [
        ["LINKT Chain", "100%"], ["CliffWalking", "85.76%"], ["3×3 Gridworld", "100%"],
    ]),
}


def render_table(key):
    caption, headers, rows = TABLES[key]
    groups = ""
    if key == "performance":
        groups = "<tr><td></td>" + "".join(
            f'<th scope="colgroup" colspan="2">Llama2-{variant}</th>' for variant in ("7B", "13B", "70B")
        ) + "</tr>"
    header = "".join(f'<th scope="col">{escape(label)}</th>' for label in headers)
    body = "".join(
        f'<tr><th scope="row">{escape(row[0])}</th>'
        + "".join(f"<td>{escape(cell)}</td>" for cell in row[1:]) + "</tr>"
        for row in rows
    )
    name = caption or {"model-memory": "模型記憶體", "devices": "測試設備", "accuracy": "遺忘準確率"}[key]
    caption_html = f"<caption>{escape(caption)}</caption>" if caption else ""
    return (
        f'<div class="table-wrap" tabindex="0" role="region" aria-label="{escape(name)}">'
        f'<table>{caption_html}<thead>{groups}<tr>{header}</tr></thead><tbody>{body}</tbody></table></div>'
    )


def render_crop(pdf_page, bbox, name, kind, label, identifier, destination):
    left, top, right, bottom = bbox
    image = pdf_page.render(
        scale=2.5, crop=(left, pdf_page.get_height() - bottom, pdf_page.get_width() - right, top)
    ).to_pil()
    image.save(destination / name)
    src = f"../assets/reports/{identifier}/{name}"
    img = f'<img src="{src}" width="{image.width}" height="{image.height}" alt="{escape(label)}" loading="lazy">'
    if kind == "formula":
        return f'<div class="formula">{img}</div>'
    return f'<figure class="{kind}"><a href="{src}" aria-label="放大檢視：{escape(label)}">{img}</a></figure>'


def join_lines(left, right):
    # A PDF wrap can fall inside a Chinese word or a hyphenated English term.
    if left.endswith("-"):
        return left + right
    needs_space = (
        left[-1].isascii() and (left[-1].isalnum() or left[-1] in "%)") and right[0].isalnum()
        or (left[-1].isalnum() or left[-1] in ",;") and right[0].isascii() and right[0].isalnum()
    )
    return left + (" " if needs_space else "") + right


def extract_report(report, source, identifier):
    destination = ROOT / "assets" / "reports" / identifier
    destination.mkdir(parents=True, exist_ok=True)
    boxes = report["sections"]
    body, toc = [], []
    paragraph = ""
    pdf = pypdfium2.PdfDocument(source)

    def flush():
        nonlocal paragraph
        if paragraph:
            body.append(f"<p>{escape(paragraph)}</p>")
            paragraph = ""

    with pdfplumber.open(source) as doc:
        for number, page in enumerate(doc.pages, 1):
            # The narrow left column contains vertical section titles, mapped above.
            first_top = 243 if report["slug"] == "edgeshard" else 287
            cropped = page.crop((108, first_top if number == 1 else 82, page.width, page.height))
            lines = cropped.dedupe_chars().extract_text_lines(x_tolerance=1.5)
            events = [(line["top"], "text", line["text"]) for line in lines]
            assets = report["media"].get(number, [])
            images = sorted(page.images, key=lambda image: image["top"])
            if len(assets) != len(images):
                raise ValueError(f"{identifier}, PDF p. {number}: unexpected image count")
            for ix, (image, (kind, label)) in enumerate(zip(images, assets), 1):
                bbox = tuple(image[key] for key in ("x0", "top", "x1", "bottom"))
                html = render_table(label) if kind == "table" else render_crop(
                    pdf[number - 1], bbox, f"p{number}-{ix}.png", kind, label, identifier, destination,
                )
                events.append((image["top"], "media", html))
            for (page_number, top), heading in boxes.items():
                if page_number == number:
                    events.append((top - 2, "heading", heading))
            # These two equations are drawn as PDF text. Keep the displayed glyphs intact.
            if report["slug"] == "selective-amnesia" and number == 1:
                events = [event for event in events if not (
                    event[1] == "text" and (abs(event[0] - 661.5) < 2 or abs(event[0] - 711.6) < 2)
                )]
                events.append((661.5, "text", "作者將完整觀測資訊表示為："))
                for top, bbox, label in [
                    (662, (275, 661, 337, 674), "完整觀測資訊的表示式"),
                    (712, (117, 711, 267, 726), "原始模型的最佳決策策略"),
                ]:
                    html = render_crop(pdf[0], bbox, f"p1-text-{top}.png", "formula", label, identifier, destination)
                    events.append((top, "media", html))
            for top, kind, content in sorted(events):
                if kind == "heading":
                    flush()
                    if toc:
                        body.append("</section>")
                    anchor = f"section-{len(toc) + 1}"
                    toc.append((anchor, content))
                    body.append(f'<section><h2 id="{anchor}" tabindex="-1">{escape(content)}</h2>')
                elif kind == "media":
                    flush()
                    body.append(content)
                elif re.match(r"^(?:⚫|\d+\.(?!\d)|[一二]\.|（[一二三]）)", content) and not (
                    report["slug"] == "edgeshard" and (number == 5 and top > 750 or number == 6 and top < 100)
                ):
                    flush()
                    body.append(f"<h3>{escape(content)}</h3>")
                else:
                    if any(abs(top - start) <= 2 for start in report["starts"].get(number, [])):
                        flush()
                    paragraph = join_lines(paragraph, content) if paragraph else content
    flush()
    body.append("</section>")
    pdf.close()
    return "\n".join(body), toc


def make_page(report, body, toc):
    tags = "".join(f"<li>{escape(tag)}</li>" for tag in report["tags"])
    links = "".join(f'<li><a href="#{anchor}">{escape(heading)}</a></li>' for anchor, heading in toc)
    fields = report.get("metadata")
    if fields is None:
        fields = [
            ("出處", report["venue"]), ("年份", report["year"]),
        ]
        fields.append(("報告撰寫", "李宗諺"))
    metadata = "".join(f"<div><dt>{label}</dt><dd>{escape(value)}</dd></div>" for label, value in fields)
    return f"""<!doctype html>
<html lang="zh-Hant">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(report["short"])}｜每週論文報告</title>
<link rel="stylesheet" href="../assets/site.css">
</head>
<body>
<a class="skip-link" href="#main">跳至主要內容</a>
<header class="masthead"><div class="frame masthead-inner">
<a class="brand" href="../index.html"><span class="brand-mark" aria-hidden="true"></span>每週論文報告</a>
<a class="back-link" href="../index.html"><span aria-hidden="true">←</span> 返回首頁</a>
</div></header>
<main class="frame report-main" id="main">
<header class="report-header">
<time datetime="{report.get('date', DATE)}">{report.get('date_label', DATE_LABEL)}</time>
<h1 lang="en">{escape(report["title"])}</h1>
<p class="subtitle">{escape(report["subtitle"])}</p>
<ul class="tag-list">{tags}</ul>
</header>
<div class="report-grid">
<nav class="toc" aria-label="章節目錄">
<h2>章節目錄</h2>
<ol>{links}</ol>
</nav>
<div class="reading">
<dl class="metadata">{metadata}</dl>
<aside class="summary" aria-labelledby="summary-title"><h2 id="summary-title">AI 整理摘要</h2>
<p>{escape(report["summary"])}</p></aside>
<article class="report-body" aria-label="報告正文">
{body}
</article>
<footer class="report-footer"><a class="back-link" href="../index.html"><span aria-hidden="true">←</span> 返回首頁</a></footer>
</div></div></main></body></html>
"""


def write_index(records):
    # Keep records for other weeks and replace the current IDs in place.
    index = ROOT / "data" / "reports.json"
    current = json.loads(index.read_text(encoding="utf-8")) if index.exists() else []
    by_id = {entry["id"]: entry for entry in current}
    by_id.update((entry["id"], entry) for entry in records)
    ordered = sorted(by_id.values(), key=lambda entry: entry["date"], reverse=True)
    public_fields = ("id", "title", "subtitle", "date", "short", "tags", "page")
    public = [{field: record[field] for field in public_fields if field in record} for record in ordered]
    public_json = json.dumps(public, ensure_ascii=False, indent=2)

    # The homepage carries the public index so file:// and HTTP use the same data.
    homepage = ROOT / "index.html"
    inline_json = public_json.replace("<", r"\u003c")
    updated, count = re.subn(
        r'(<script id="report-index" type="application/json">).*?(</script>)',
        lambda match: f"{match[1]}\n{inline_json}\n    {match[2]}",
        homepage.read_text(encoding="utf-8"),
        flags=re.DOTALL,
    )
    if count != 1:
        raise ValueError("Expected one report-index element in index.html")
    index.write_text(json.dumps(ordered, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    index.with_name("reports.public.json").write_text(public_json + "\n", encoding="utf-8")
    homepage.write_text(updated, encoding="utf-8")


def main():
    (ROOT / "reports").mkdir(exist_ok=True)
    (ROOT / "data").mkdir(exist_ok=True)
    records = []
    for report in REPORTS:
        identifier = f"20261115-{report['slug']}"
        page = f"reports/{identifier}.html"
        source = f"每週論文/1115論文報告/{report['report']}"
        paper = f"每週論文/1115論文/{report['paper']}"
        for path in (source, paper):
            if not (ROOT / path).is_file():
                raise FileNotFoundError(path)
        body, toc = extract_report(report, ROOT / source, identifier)
        (ROOT / page).write_text(make_page(report, body, toc), encoding="utf-8")
        records.append({
            "id": identifier, "title": report["title"], "subtitle": report["subtitle"],
            "date": DATE, "short": report["short"],
            "tags": report["tags"], "page": page, "sources": {"paper": paper, "report": source},
        })
    write_index(records)


if __name__ == "__main__":
    main()
