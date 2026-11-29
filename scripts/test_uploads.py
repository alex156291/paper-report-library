import json
import shutil
import tempfile
import unittest
import zipfile
from pathlib import Path

from pypdf import PdfWriter
from build_uploads import build, identify


class UploadTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / 'project'
        for folder in ('assets', 'reports', 'data', 'uploads', '每週論文'):
            (self.root / folder).mkdir(parents=True)
        (self.root / 'assets/site.css').write_text('body{}')
        (self.root / 'reports/old.html').write_text('old report')
        (self.root / '每週論文/private.pdf').write_text('private')
        (self.root / 'data/reports.json').write_text('private metadata')
        (self.root / 'data/reports.public.json').write_text(json.dumps([
            dict(id='old', title='Old report', date='2026-11-15', tags=[], page='reports/old.html')]))
        (self.root / 'index.html').write_text('<script id="report-index" type="application/json">[]</script>')

    def pdf(self, name):
        path = self.root / 'uploads' / name
        writer = PdfWriter()
        writer.add_blank_page(width=300, height=400)
        with path.open('wb') as file:
            writer.write(file)
        return path

    def output(self, name='site'):
        return Path(self.tmp.name) / name

    def test_build_preserves_legacy_and_pdf_and_is_repeatable(self):
        source = self.pdf('20261129_測試 & report.pdf')
        before = source.read_bytes()
        build(self.root, self.output())
        build(self.root, self.output('again'))
        first = self.output()
        data = json.loads((first / 'data/reports.public.json').read_text(encoding='utf-8'))
        self.assertEqual(len(data), 2)
        self.assertEqual(data[0]['date'], '2026-11-29')
        self.assertEqual((first / 'documents' / (data[0]['id'] + '.pdf')).read_bytes(), before)
        self.assertEqual(source.read_bytes(), before)
        self.assertEqual((first / 'reports/old.html').read_text(), 'old report')
        self.assertFalse((first / '每週論文').exists())
        self.assertFalse((first / 'data/reports.json').exists())
        self.assertFalse((first / 'uploads').exists())
        self.assertIn('測試 &amp; report', (first / data[0]['page']).read_text(encoding='utf-8'))
        for file in first.rglob('*'):
            if file.is_file():
                self.assertEqual(file.read_bytes(), (self.output('again') / file.relative_to(first)).read_bytes())

    def test_invalid_date_and_naming(self):
        for name in ('20260230_test.pdf', 'report.pdf', '20261129_.pdf'):
            with self.assertRaises(ValueError):
                identify(Path(name))

    def test_same_title_two_formats_fails_without_output(self):
        self.pdf('20261129_test.pdf')
        (self.root / 'uploads/20261129_test.docx').touch()
        with self.assertRaisesRegex(ValueError, '重複'):
            build(self.root, self.output())
        self.assertFalse(self.output().exists())

    def test_replacement_and_removal(self):
        source = self.pdf('20261129_test.pdf')
        build(self.root, self.output())
        writer = PdfWriter()
        writer.add_blank_page(width=500, height=600)
        writer.add_blank_page(width=500, height=600)
        with source.open('wb') as file:
            writer.write(file)
        build(self.root, self.output('updated'))
        old = json.loads((self.output() / 'data/reports.public.json').read_text())
        new = json.loads((self.output('updated') / 'data/reports.public.json').read_text())
        self.assertEqual(old, new)
        self.assertIn('2 頁', (self.output('updated') / new[0]['page']).read_text(encoding='utf-8'))
        source.unlink()
        build(self.root, self.output('removed'))
        self.assertEqual(len(json.loads((self.output('removed') / 'data/reports.public.json').read_text())), 1)

    def test_corrupt_pdf_fails_without_output(self):
        (self.root / 'uploads/20261129_bad.pdf').write_bytes(b'not a PDF')
        with self.assertRaises(Exception):
            build(self.root, self.output())
        self.assertFalse(self.output().exists())

    def test_real_docx_conversion(self):
        source = self.root / 'uploads/20261129_word.docx'
        with zipfile.ZipFile(source, 'w') as doc:
            doc.writestr('[Content_Types].xml', '''<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>''')
            doc.writestr('_rels/.rels', '''<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>''')
            doc.writestr('word/document.xml', '''<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>Report conversion test 中文測試</w:t></w:r></w:p></w:body></w:document>''')
        build(self.root, self.output())
        records = json.loads((self.output() / 'data/reports.public.json').read_text())
        page = (self.output() / records[0]['page']).read_text(encoding='utf-8')
        self.assertIn('Report conversion test 中文測試', page)
        self.assertIn('章節目錄', page)
        self.assertNotIn('<iframe', page)


if __name__ == '__main__':
    unittest.main()
