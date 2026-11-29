"""Build an isolated Pages artifact; never edit existing reports or source files."""
import argparse
import hashlib
import html
import json
import re
import shutil
import subprocess
import tempfile
import unicodedata
from datetime import datetime
from pathlib import Path


def identify(path):
    stem = unicodedata.normalize("NFC", path.stem)
    match = re.fullmatch(r"(\d{8})[_＿](.+)", stem)
    if not match:
        raise ValueError(f"{path.name}：請命名為 YYYYMMDD_報告名稱.pdf 或 .docx")
    date = datetime.strptime(match[1], "%Y%m%d").date().isoformat()
    title = match[2].strip()
    if not title:
        raise ValueError(f"{path.name}：缺少報告名稱")
    key = match[1] + "_" + title
    report_id = "upload-" + match[1] + "-" + hashlib.sha256(key.encode()).hexdigest()[:16]
    return report_id, date, title


def convert_docx(source, destination):
    office = shutil.which("libreoffice") or shutil.which("soffice")
    if not office:
        raise RuntimeError("Word 轉換需要 LibreOffice；GitHub 工作流程會安裝。本機可改用 PDF。")
    with tempfile.TemporaryDirectory() as tmp:
        temporary = Path(tmp)
        result = subprocess.run(
            [office, "-env:UserInstallation=" + (temporary / "profile").as_uri(),
             "--headless", "--convert-to", "pdf:writer_pdf_Export", "--outdir", tmp,
             str(source.resolve())], capture_output=True, timeout=180,
        )
        converted = temporary / (source.stem + ".pdf")
        if result.returncode or not converted.is_file():
            raise RuntimeError(f"{source.name}：Word 轉 PDF 失敗，請檢查文件或另存 PDF 再上傳。")
        shutil.copyfile(converted, destination)


def validate_pdf(path):
    from pypdf import PdfReader
    reader = PdfReader(path)
    if reader.is_encrypted:
        raise ValueError(f"{path.name}：不支援加密 PDF，請先移除密碼。")
    if not len(reader.pages):
        raise ValueError(f"{path.name}：PDF 沒有頁面")
    return len(reader.pages)


def report_page(title, date, report_id, pages, converted):
    title = html.escape(title)
    note = "Word 自動轉換版本，請核對字型、公式與分頁。" if converted else "保留上傳 PDF 的原始版面。"
    return f'''<!doctype html>
<html lang="zh-Hant"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}｜每週論文報告</title>
<link rel="stylesheet" href="../assets/site.css">
<style>.document-viewer{{width:100%;height:80vh;min-height:28rem;border:1px solid var(--line)}}
.document-actions{{margin:1rem 0;line-height:1.8}}h1{{overflow-wrap:anywhere}}</style></head>
<body><a class="skip-link" href="#main">跳至主要內容</a>
<header class="masthead"><div class="frame masthead-inner">
<a class="brand" href="../index.html">每週論文報告</a>
<a href="../index.html">返回首頁</a></div></header>
<main class="frame report-main" id="main"><header class="report-header">
<time datetime="{date}">{date}</time><h1>{title}</h1></header>
<div class="document-actions"><p>{pages} 頁。{note}</p>
<a href="../documents/{report_id}.pdf" target="_blank" rel="noopener">開啟報告 PDF（新分頁）</a>
<p>若下方未顯示文件，或手機閱讀不便，請使用上方連結。</p></div>
<iframe class="document-viewer" title="{title} PDF 閱讀區" src="../documents/{report_id}.pdf"></iframe>
</main></body></html>'''


def build(root, output):
    root, output = Path(root).resolve(), Path(output).resolve()
    if output.exists():
        raise ValueError("輸出目錄已存在，請指定另一個空白路徑（程式不會覆寫既有資料）。")
    records = json.loads((root / "data/reports.public.json").read_text(encoding="utf-8-sig"))
    if len({r['id'] for r in records}) != len(records):
        raise ValueError("既有索引有重複 ID，請先修正。")
    incoming, seen = [], set()
    for source in sorted((root / "uploads").iterdir()):
        if source.name == "README.md" or source.name.startswith("."):
            continue
        if not source.is_file() or source.is_symlink() or source.suffix.lower() not in {".pdf", ".docx"}:
            raise ValueError(f"{source.name}：匯入區只接受 PDF 與 DOCX，請勿建立子資料夾。")
        report_id, date, title = identify(source)
        if report_id in seen or any(r['id'] == report_id for r in records):
            raise ValueError(f"{source.name}：同日期、同標題有重複檔案，PDF 與 Word 請只保留一份。")
        seen.add(report_id)
        incoming.append((source, report_id, date, title))
    with tempfile.TemporaryDirectory() as temp:
        stage = Path(temp) / "site"
        stage.mkdir()
        # Explicit publishing allowlist: no local originals, DOCX, scripts or private index.
        for directory in ("assets", "reports"):
            shutil.copytree(root / directory, stage / directory)
        (stage / "documents").mkdir()
        (stage / "data").mkdir()
        for source, report_id, date, title in incoming:
            destination = stage / "documents" / (report_id + ".pdf")
            if source.suffix.lower() == ".pdf":
                shutil.copyfile(source, destination)
            else:
                convert_docx(source, destination)
            pages = validate_pdf(destination)
            page = "reports/" + report_id + ".html"
            (stage / page).write_text(report_page(title, date, report_id, pages,
                                      source.suffix.lower() == ".docx"), encoding="utf-8")
            records.append(dict(id=report_id, title=title, subtitle="", short=title,
                                date=date, tags=[], page=page))
        records.sort(key=lambda item: (item["date"], item["id"]), reverse=True)
        for report in records:
            page_path = (stage / report['page']).resolve()
            if not page_path.is_relative_to(stage.resolve()) or not page_path.is_file():
                raise ValueError(f"找不到報告頁面：{report['page']}")
        data = json.dumps(records, ensure_ascii=False, indent=2)
        # Embedded JSON must not allow filenames to close the script element.
        embedded = data.replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e")
        index = (root / "index.html").read_text(encoding="utf-8-sig")
        index, count = re.subn(r'(<script\b[^>]*\bid="report-index"[^>]*>).*?(</script>)',
                              lambda m: m[1] + "\n" + embedded + "\n    " + m[2],
                              index, flags=re.S)
        if count != 1:
            raise ValueError("首頁必須恰好包含一個 report-index 區塊。")
        (stage / "index.html").write_text(index, encoding="utf-8")
        (stage / "data/reports.public.json").write_text(data + "\n", encoding="utf-8")
        (stage / ".nojekyll").touch()
        shutil.copytree(stage, output)
    print(f"建置成功：既有 {len(records) - len(incoming)} 篇，匯入 {len(incoming)} 篇。")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output", type=Path, default=Path("_site"))
    args = parser.parse_args()
    try:
        build(args.root, args.output)
    except Exception as error:
        parser.exit(1, f"建置失敗：{error}\n")
