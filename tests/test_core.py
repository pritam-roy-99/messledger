import unittest
from messledger.core import validate, match_item, parse_ocr
class CoreTests(unittest.TestCase):
    def test_bengali_decimal(self):
        r=validate({"date":"2027-01-01","bill_total":"১০.০৫","rows":[{"item":"আলু","quantity":"০.৫","rate":"২০.১০","amount":"১০.০৫"}]})
        self.assertEqual(r["errors"],[]); self.assertEqual(r["total"],"10.05")
    def test_wrong_amount(self):
        r=validate({"date":"2027-01-01","bill_total":"5","rows":[{"item":"alu","quantity":"2","rate":"5","amount":"5"}]})
        self.assertTrue(r["errors"])
    def test_formula_injection(self):
        self.assertTrue(validate({"date":"2027-01-01","bill_total":"1","rows":[{"item":"=1+1","quantity":"1","rate":"1","amount":"1"}]})["errors"])
    def test_match(self):
        self.assertEqual(match_item(" ALU ",[{"item":"alu","rate":"20"}])["status"],"exact")
        self.assertEqual(match_item("alu",[{"item":"alu"},{"item":"alu"}])["status"],"ambiguous")
    def test_parser(self):
        p=parse_ocr("2027-01-01\nalu ৫০ ২০.৫ ১০২৫\nTotal 1025\nunknown")
        self.assertEqual(p["rows"][0]["quantity"],"50"); self.assertEqual(p["unparsed"],["unknown"])
    def test_unit_date_and_alias(self):
        p=parse_ocr("Date: 05 Jan 2027\n1. Potato 2 kg 20.00 40.00\nমোট ৪০")
        self.assertEqual(p["date"],"2027-01-05")
        self.assertEqual(p["rows"][0]["unit"],"kg")
        self.assertEqual(p["bill_total"],"40")
        self.assertEqual(match_item("আলু",[{"item":"Potato"}])["status"],"suggestion")
