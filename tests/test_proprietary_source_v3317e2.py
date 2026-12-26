import ast
from pathlib import Path
import unittest
import pandas as pd

def load_label(path):
    tree=ast.parse(Path(path).read_text(encoding="utf-8-sig"))
    funcs=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="source_label"]
    if len(funcs)!=1: raise AssertionError("SOURCE_LABEL_CONTRACT_CHANGED")
    ns={}
    exec(compile(ast.Module(body=funcs,type_ignores=[]),str(path),"exec"),ns)
    return ns["source_label"]

class Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.label=staticmethod(load_label(Path(__file__).resolve().parents[1]/"proprietary_dashboard.py"))
    def check(self, sources, expected):
        self.assertEqual(self.label(pd.DataFrame({"data_source":pd.Series(sources,dtype=str)})),expected)
    def test_hose(self): self.check(["HOSE_PROPRIETARY_REPORT_VND"],"HOSE")
    def test_cafef(self): self.check(["CAFEF_X"],"CafeF")
    def test_vci(self): self.check(["VNSTOCK_X"],"VNStock/VCI")
    def test_unknown(self): self.check(["UNKNOWN"],"Other source")
    def test_mixed(self): self.check(["CAFEF_X","VNSTOCK_X","HOSE_PROPRIETARY_REPORT_VND","UNKNOWN"],"CafeF / VNStock/VCI / HOSE / Other source")
    def test_empty(self): self.check([],"Unknown")
    def test_unknown_hose_not_mislabeled(self): self.check(["HOSE_UNVERIFIED"],"Other source")
if __name__=="__main__": unittest.main()
