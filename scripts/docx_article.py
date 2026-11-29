"""Convert report-template DOCX into the existing reading layout, without AI."""
import hashlib
import html
import re
import zipfile
from copy import deepcopy
from pathlib import Path
from urllib.parse import urlsplit

import mammoth
from lxml import etree, html as lh


def text(node):
    return ''.join(node.itertext()).strip()


def clean(fragment):
    allowed = {'div', 'p', 'br', 'strong', 'em', 'u', 's', 'sup', 'sub', 'a', 'img',
               'table', 'thead', 'tbody', 'tr', 'td', 'th', 'ul', 'ol', 'li',
               'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'blockquote', 'hr'}
    for node in list(fragment.iterdescendants()):
        if not isinstance(node.tag, str):
            continue
        if node.tag not in allowed:
            if node.tag in {'script', 'style', 'iframe', 'object'}:
                node.drop_tree()
            else:
                node.drop_tag()
            continue
        for key in list(node.attrib):
            if key not in {'href', 'src', 'alt', 'colspan', 'rowspan', 'id'}:
                del node.attrib[key]
        if node.tag == 'a':
            url = node.get('href', '')
            if not (url.startswith('#') or urlsplit(url).scheme in {'http', 'https', 'mailto'}):
                node.attrib.pop('href', None)
        if node.tag == 'img':
            if not node.get('src', '').startswith('../assets/reports/upload-'):
                raise ValueError('文件包含無法安全轉換的圖片路徑。')
            node.set('loading', 'lazy')
            node.set('alt', node.get('alt') or '報告原圖或公式')


def convert(source, stage, report_id, fallback_title, date):
    # Mammoth does not support native Office equations reliably. Do not silently drop them.
    with zipfile.ZipFile(source) as archive:
        xml = etree.fromstring(archive.read('word/document.xml'),
                               etree.XMLParser(resolve_entities=False, no_network=True))
        if xml.xpath('//*[local-name()="oMath" or local-name()="object"]'):
            raise ValueError('此 Word 含原生公式或嵌入物件，尚無可靠網頁轉換；請將公式改為清晰圖片，或上傳 PDF。')
    asset_dir = stage / 'assets/reports' / report_id
    asset_dir.mkdir(parents=True, exist_ok=True)

    def image_handler(image):
        extensions = {'image/png': '.png', 'image/jpeg': '.jpg', 'image/gif': '.gif',
                      'image/tiff': '.tiff', 'image/bmp': '.bmp'}
        if image.content_type not in extensions:
            raise ValueError('不支援的圖片格式：' + image.content_type)
        with image.open() as stream:
            data = stream.read()
        # TIFF is not reliably displayed in browsers; fail rather than lose a figure.
        if image.content_type == 'image/tiff':
            raise ValueError('請將 Word 中的 TIFF 圖片改為 PNG 或 JPEG。')
        filename = hashlib.sha256(data).hexdigest()[:20] + extensions[image.content_type]
        (asset_dir / filename).write_bytes(data)
        return {'src': '../assets/reports/' + report_id + '/' + filename}

    with Path(source).open('rb') as stream:
        result = mammoth.convert_to_html(stream, convert_image=mammoth.images.img_element(image_handler))
    for message in result.messages:
        if message.type == 'error':
            raise ValueError(message.message)
        print('Word 轉換提示：' + message.message)
    content = lh.fragment_fromstring(result.value, create_parent='div')
    clean(content)
    title, subtitle, metadata = fallback_title, '', []
    # The student's template stores bibliographic fields in the first two-column table.
    first_table = next((child for child in content if child.tag == 'table'), None)
    if first_table is not None:
        rows = first_table.xpath('./tr | ./tbody/tr | ./thead/tr')
        first_cells = rows[0].xpath('./td | ./th') if rows else []
        if len(first_cells) == 2 and '論文名稱' in re.sub(r'\s+', '', text(first_cells[0])):
            title = text(first_cells[1]) or fallback_title
            for row in rows[1:]:
                cells = row.xpath('./td | ./th')
                if len(cells) == 1 and not subtitle:
                    subtitle = text(cells[0])
                    continue
                if len(cells) != 2:
                    continue
                label, value = text(cells[0]), text(cells[1])
                if not label and value and not subtitle:
                    subtitle = value
                elif label and value:
                    metadata.append((label, value))
            content.remove(first_table)
    # Expand only recognizable report-layout tables; keep experimental tables intact.
    for table in list(content):
        if table.tag != 'table':
            continue
        rows = table.xpath('./tr | ./tbody/tr | ./thead/tr')
        cells_by_row = [row.xpath('./td | ./th') for row in rows]
        header = bool(cells_by_row and [text(c) for c in cells_by_row[0]] == ['項目', '內容'])
        body_rows = cells_by_row[1:] if header else cells_by_row
        known = all(len(c) == 2 and 0 < len(text(c[0])) <= 40 and
                    re.search('研究|背景|方法|模型|架構|演算法|實驗|結果|結論|限制|概述|相關|解決|討論|心得', text(c[0]))
                    for c in body_rows)
        if not body_rows or not (header or known) or any(len(c) != 2 for c in body_rows):
            continue
        position = content.index(table)
        for cells in body_rows:
            heading = etree.Element('h2')
            heading.text = text(cells[0])
            content.insert(position, heading)
            position += 1
            for child in cells[1]:
                content.insert(position, deepcopy(child))
                position += 1
        content.remove(table)
    toc = []
    for node in list(content):
        if node.tag in {'h1', 'h2'}:
            node.tag = 'h2'
            anchor = 'section-' + str(len(toc) + 1)
            node.set('id', anchor)
            node.set('tabindex', '-1')
            toc.append((anchor, text(node)))
        elif node.tag == 'p' and re.match(r'^\d+\.\d+\s+', text(node)) and len(text(node)) < 100:
            node.tag = 'h3'
    if not toc:
        heading = etree.Element('h2', id='section-1', tabindex='-1')
        heading.text = '報告正文'
        content.insert(0, heading)
        toc.append(('section-1', '報告正文'))
    for table in list(content.iter('table')):
        parent = table.getparent()
        wrapper = etree.Element('div', {'class': 'table-wrap'})
        parent.replace(table, wrapper)
        wrapper.append(table)
    body = ''.join(lh.tostring(node, encoding='unicode') for node in content)
    toc_html = ''.join(f'<li><a href="#{a}">{html.escape(t)}</a></li>' for a, t in toc)
    meta_html = ''.join(f'<div><dt>{html.escape(k)}</dt><dd>{html.escape(v)}</dd></div>' for k, v in metadata)
    page = f'''<!doctype html>
<html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}｜每週論文報告</title><link rel="stylesheet" href="../assets/site.css">
<style>.imported-article img{{max-width:100%;height:auto;vertical-align:middle}}.imported-article>h2{{margin-top:2.6rem}}
.imported-article td,.imported-article th{{white-space:normal;min-width:6rem}}.metadata dd{{overflow-wrap:anywhere}}</style></head>
<body><a class="skip-link" href="#main">跳至主要內容</a>
<header class="masthead"><div class="frame masthead-inner"><a class="brand" href="../index.html">每週論文報告</a><a href="../index.html">返回首頁</a></div></header>
<main class="frame report-main" id="main"><header class="report-header"><time datetime="{date}">{date}</time>
<h1>{html.escape(title)}</h1><p class="subtitle">{html.escape(subtitle)}</p></header>
<div class="report-grid"><nav class="toc" aria-label="章節目錄"><h2>章節目錄</h2><ol>{toc_html}</ol></nav>
<div class="reading"><dl class="metadata">{meta_html}</dl><article class="report-body imported-article" aria-label="報告正文">{body}</article></div></div>
</main></body></html>'''
    return page, title, subtitle
