import tempfile, unittest, io
from pathlib import Path
from PIL import Image
from openpyxl import load_workbook
from messledger.service import Ledger
from messledger.workbook import synthetic_template, DEFAULT_LAYOUT
class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.ledger=Ledger(self.tmp.name)
        p=Path(self.tmp.name)/"sample.xlsx"; synthetic_template(p)
        self.template=self.ledger.template(p.read_bytes())
        image=io.BytesIO(); Image.new("RGB",(50,50),"pink").save(image,"PNG")
        self.raw=image.getvalue(); self.id=self.ledger.ingest(self.raw,"manual")["id"]
        self.record={"date":"2027-02-01","bill_total":"1025","rows":[{"item":"alu","quantity":"50","rate":"20.50","amount":"1025"}]}
    def tearDown(self): self.tmp.cleanup()
    def test_workflow(self):
        self.assertTrue(self.ledger.ingest(self.raw,"manual")["duplicate"])
        with self.assertRaises(ValueError): self.ledger.export("2027-02",self.template,DEFAULT_LAYOUT)
        self.assertEqual(self.ledger.review(self.id,self.record,True)["errors"],[])
        with self.assertRaises(ValueError): self.ledger.export("2027-02",self.template,DEFAULT_LAYOUT)
        for d in range(2,29): self.ledger.zero(f"2027-02-{d:02}",True)
        out=self.ledger.export("2027-02",self.template,DEFAULT_LAYOUT)
        self.assertEqual(out["total"],"1025.00")
        wb=load_workbook(self.ledger.local("exports",out["file"]))
        self.assertEqual(wb["Book1 (1)"]["F4"].value,"=ROUND(D4*E4,2)")
        self.assertIsNone(wb["Book1 (29)"]["B1"].value)
        self.assertEqual(wb["Database"]["B2"].value,20.5)
        self.assertTrue(wb["Summary"]["B1"].value.startswith("=SUM(")); wb.close()
    def test_invalid_and_path(self):
        self.record["bill_total"]="10"
        self.assertTrue(self.ledger.review(self.id,self.record,True)["errors"])
        self.assertFalse(self.ledger.list()[0]["approved"])
        with self.assertRaises(ValueError): self.ledger.local("inbox","../secret")
    def test_catalog(self):
        self.assertEqual(self.ledger.catalog(self.template,DEFAULT_LAYOUT)[0]["item"],"alu")
