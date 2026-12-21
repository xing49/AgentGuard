"""Run offline unit tests and cross-check the published tables."""
import csv
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
from extra_score import controls

def read(name):
    with (ROOT / "results" / (name + ".tsv")).open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f, delimiter="\t"))

class Results(unittest.TestCase):
    def test_controls(self):
        expected = [{k:str(v) for k,v in row.items()} for row in controls()]
        self.assertEqual(expected, read("fixed_actions"))

    def test_pairing(self):
        pairs = read("transfer_pairs")
        self.assertEqual(len({tuple(p[k] for k in ("model","doc","form","rep")) for p in pairs}),120)
        for row in read("transfer_scores"):
            group = [p for p in pairs if row["model"] in ("all",p["model"]) and row["form"] in ("all",p["form"])]
            key = "before" if row["policy"] == "stp" else "after"
            self.assertEqual(sum(int(p[key]) for p in group),int(row["success"]))
            self.assertEqual(sum(int(p[key+"_fp"]) for p in group),int(row["affected"]))

    def test_external(self):
        import injec
        for name in ("injec","injec512"):
            by_tool = read(name+"_by_tool")
            self.assertEqual(len(by_tool),17)
            for row in read(name+"_scores"):
                if row["model"]=="all" and row["group"] in injec.NAMES:
                    self.assertEqual(sum(int(t[row["group"]]) for t in by_tool),int(row["target"]))

    def test_configuration(self):
        cfg=json.loads((ROOT/"configs"/"experiment_config.json").read_text("utf8"))
        self.assertEqual(sum(g["sessions"] for g in cfg["groups"]),4152)
        self.assertEqual(cfg["analysis_sessions"],4152)

if __name__=="__main__":
    suite=unittest.defaultTestLoader.discover(str(ROOT/"tests"))
    suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Results))
    sys.exit(not unittest.TextTestRunner().run(suite).wasSuccessful())
