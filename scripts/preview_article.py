"""Package a generated report and its local assets as one portable preview HTML."""
import argparse
import base64
import mimetypes
import re
from pathlib import Path


def package(page, output):
    page, output = Path(page).resolve(), Path(output).resolve()
    site = page.parent.parent
    document = page.read_text(encoding='utf-8')

    def local_asset(relative):
        path = (page.parent / relative).resolve()
        if not path.is_relative_to(site) or not path.is_file():
            raise ValueError(f'預覽資產缺失或超出網站範圍：{relative}')
        return path

    def css(match):
        return '<style>\n' + local_asset(match[1]).read_text(encoding='utf-8') + '\n</style>'

    def image(match):
        path = local_asset(match[1])
        mime = mimetypes.guess_type(path.name)[0] or 'application/octet-stream'
        encoded = base64.b64encode(path.read_bytes()).decode('ascii')
        return 'src="data:' + mime + ';base64,' + encoded + '"'

    document = re.sub(r'<link rel="stylesheet" href="([^"]+)">', css, document)
    document = re.sub(r'src="(\.\./assets/[^"]+)"', image, document)
    document = document.replace('href="../index.html"',
        'href="https://alex156291.github.io/paper-report-library/"')
    output.write_text(document, encoding='utf-8')
    print(output)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('page', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    package(args.page, args.output)
