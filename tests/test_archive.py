import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from core import safe_name, validate_roots, export_copy, cached_analysis, database, scan
from documents import duplicates, propose_groups, export_document

class ArchiveTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.source = self.root / "source"
        self.source.mkdir()
        self.output = self.root / "output"
        self.a = self.source / "IMG2.jpg"
        self.b = self.source / "IMG10.jpg"
        self.a.write_bytes(b"a")
        self.b.write_bytes(b"b")
        self.meta = {"title":"Algebra","kind":"exam","date":"","review":False}

    def test_natural_order(self):
        self.assertEqual(scan(self.source), [self.a,self.b])

    def test_duplicates(self):
        self.b.write_bytes(b"a")
        self.assertEqual(duplicates([self.a,self.b]),{self.b:self.a})

    def test_nested_output_rejected(self):
        with self.assertRaises(ValueError):
            validate_roots(self.source,self.source/"output")

    def test_copy_no_overwrite(self):
        a = export_copy(self.a,self.source,self.output,self.meta)
        b = export_copy(self.b,self.source,self.output,self.meta)
        self.assertNotEqual(a,b)
        self.assertEqual(a.read_bytes(),b"a")
        self.assertEqual(b.read_bytes(),b"b")
        self.assertEqual(self.a.read_bytes(),b"a")
        self.assertEqual(export_copy(self.a,self.source,self.output,self.meta),a)

    def test_names(self):
        self.assertEqual(safe_name("CON"),"Untitled_CON")
        self.assertNotIn("/",safe_name("../a/b"))

    def test_grouping(self):
        rows = [(self.a,dict(self.meta,page_number=1)),(self.b,dict(self.meta,page_number=2))]
        self.assertEqual(len(propose_groups(rows)),1)
        rows[1][1]["page_number"]=None
        self.assertEqual(len(propose_groups(rows)),2)

    def test_resume(self):
        conn = database(self.root/"cache.sqlite")
        self.addCleanup(conn.close)
        with patch("core.analyze",return_value=self.meta) as ai:
            cached_analysis(conn,self.a,"Math","qwen3-vl:4b")
            cached_analysis(conn,self.a,"Math","qwen3-vl:4b")
            self.assertEqual(ai.call_count,1)
            self.a.write_bytes(b"changed")
            cached_analysis(conn,self.a,"Math","qwen3-vl:4b")
            self.assertEqual(ai.call_count,2)

    def test_pdf_group_export(self):
        def fake(paths,target,languages):
            self.assertEqual(paths,[self.a,self.b])
            target.write_bytes(b"test")
        with patch("documents.searchable_pdf",side_effect=fake):
            target = export_document([(self.a,self.meta),(self.b,self.meta)],self.source,self.output)
            self.assertTrue(target.exists())
            with self.assertRaises(FileExistsError):
                export_document([(self.a,self.meta),(self.b,self.meta)],self.source,self.output)

if __name__ == "__main__":
    unittest.main()
