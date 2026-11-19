"""依 20261120 定稿版面重建 VLM4TS 報告。"""
from html import escape
from pathlib import Path
import re
import runpy

import pdfplumber
import pypdfium2

shared = runpy.run_path(str(Path(__file__).with_name("build-20261115.py")))
root = shared["ROOT"]
identifier = "20261120-vlm4ts"
source = root / "每週論文/1120測試報告/20261120_論文報告.pdf"
destination = root / "assets/reports" / identifier
report = dict(
    title="Harnessing Vision-Language Models for Time Series Anomaly Detection",
    subtitle="運用視覺語言模型進行時間序列異常偵測", short="VLM4TS",
    tags=["時間序列", "異常偵測", "視覺語言模型"],
    summary="ViT4TS 先從時間序列折線圖找出候選異常區間，VLM4TS 再根據完整序列確認或調整區間。報告比較這個流程在 11 個資料集上的偵測表現，也討論密集異常下的限制。",
    date="2026-11-20", date_label="2026 年 11 月 20 日",
    metadata=[("出處", "AAAI"), ("年份", "2026"), ("報告撰寫", "廖禹璇"),
              ("Code", "https://github.com/ZLHe0/VLM4TS")],
)

# 頁面座標以左上為原點。表格左欄的章名由 HTML 標題呈現。
sections = {(1, 309): "概述", (1, 525): "研究背景", (2, 519): "相關工作",
            (3, 177): "解決方案", (6, 90): "實驗設計", (8, 393): "結論"}
# 數學物件與內文混排，這些區塊保留原頁字形與位置。
crops = {
    2: [(242, 361, "短上下文與長上下文比較圖")],
    3: [(197, 285, "時間序列與異常區間的定義"), (303, 412, "ViT4TS 視覺篩選流程"),
        (500, 788, "滾動視窗、多尺度特徵擷取與平均池化公式")],
    4: [(89, 133, "局部平均池化的座標與範圍"), (176, 393, "跨視窗特徵比較與相異度聚合"),
        (393, 575, "異常分數與候選區間公式"), (594, 678, "VLM4TS 驗證流程")],
    5: [(90, 135, "文字提示與保留區間的條件"), (260, 305, "輸出的異常區間集合與信心分數"),
        (374, 614, "模型實際輸出")],
    6: [(392, 436, "異常閾值的計算")],
    7: [(90, 155, "偵測成效比較表"), (180, 324, "消融實驗比較表"), (435, 520, "相同位置的斑塊比較")],
    8: [(262, 346, "ViT-B/32 與預設斑塊大小的差異")],
}


def build():
    destination.mkdir(parents=True, exist_ok=True)
    body, toc = [], []
    paragraph = ""

    def flush():
        nonlocal paragraph
        if paragraph:
            body.append(f"<p>{escape(paragraph)}</p>")
            paragraph = ""

    with pdfplumber.open(source) as doc, pypdfium2.PdfDocument(source) as raster:
        for number, page in enumerate(doc.pages, 1):
            events = [(y, "heading", title) for (n, y), title in sections.items() if n == number]
            regions = crops.get(number, [])
            for index, (top, bottom, label) in enumerate(regions, 1):
                figure = shared["render_crop"](raster[number - 1], (114, top, 503, bottom),
                    f"p{number}-{index}.png", "illustration", label, identifier, destination)
                events.append((top, "figure", figure))
            # Extract from contiguous text-only strips to avoid overlapping equation glyphs.
            start = 306 if number == 1 else 89
            for top, bottom, _ in [*regions, (792, 792, "")]:
                if top > start:
                    box = page.within_bbox((114, start, 504, top))
                    for line in box.extract_text_lines():
                        events.append((line["top"], "text", line["text"]))
                start = bottom
            for y, kind, text in sorted(events):
                if kind == "heading":
                    flush()
                    if toc:
                        body.append("</section>")
                    anchor = f"section-{len(toc) + 1}"
                    toc.append((anchor, text))
                    body.append(f'<section><h2 tabindex="-1" id="{anchor}">{text}</h2>')
                elif kind == "figure":
                    flush()
                    body.append(text)
                else:
                    text = text.translate(str.maketrans({"\uf06c": "●", "\uf0d8": "▸", "\uf0fc": "✓"}))
                    if (re.match(r"^(?:[●▸✓]|\(?\d+[.)]|[A-Za-z].*：|目的：|問題：|解法：|例如：|現有模型|該篇論文|實際輸出|將預設)", text)
                            or paragraph.endswith(("。", "：", "；"))):
                        flush()
                    paragraph = shared["join_lines"](paragraph, text) if paragraph else text
    flush()
    body.append("</section>")
    path = f"reports/{identifier}.html"
    (root / path).write_text(shared["make_page"](report, "\n".join(body), toc), encoding="utf-8")
    record = {k: report[k] for k in ("title", "subtitle", "date", "short", "tags")}
    shared["write_index"]([dict(record, id=identifier, page=path,
                                sources={"report": source.relative_to(root).as_posix()})])


if __name__ == "__main__":
    build()
