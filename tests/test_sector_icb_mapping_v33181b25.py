import copy
import unittest
from unittest.mock import patch
import sector_master_v33181b2 as M
import sector_icb_mapping_v33181b25 as B
import sector_universe_v33181 as U

class Crosswalk(unittest.TestCase):
    def test_exact_complete_paths(self):
        self.assertEqual(len(B.RULES),31)
        for path,parent in B._RULES:
            with self.subTest(code=path[-1][1]):
                self.assertEqual(M.legacy_mapping(path)[2],'unmapped_icb')
                self.assertEqual(M.mapping(path),(parent,U.NO_CHILD,'min_label'))
                self.assertNotEqual(M.mapping(path[:-1]),(parent,U.NO_CHILD,'min_label'))
                altered=path[:-1]+((4,path[-1][1],'Unknown fixture'),)
                self.assertEqual(M.mapping(altered),M.legacy_mapping(altered))
                wrong_code=path[:-1]+((4,'9999',path[-1][2]),)
                self.assertEqual(M.mapping(wrong_code),M.legacy_mapping(wrong_code))
    def test_core_parent_semantics(self):
        expected={'1757':'Thép','2353':'Vật liệu xây dựng','7535':'Điện','7573':'Dầu khí','7577':'Nước & tiện ích khác','4535':'Y tế','5759':'Du lịch & giải trí','8773':'Tài chính phi ngân hàng'}
        for path,parent in B._RULES:
            if path[-1][1] in expected:self.assertEqual(parent,expected[path[-1][1]])
    def test_legacy_and_version(self):
        path=next(p for p,parent in B._RULES if parent=='Điện')
        s=[dict(symbol='AAA',exchange='HOSE',type='s'),dict(symbol='BBB',exchange='UPCOM',type='s')]
        v=[dict(r,type='stock') for r in s]
        i=[dict(code=x,**{'icbLv'+str(n):dict(code=c,name=l) for n,c,l in path}) for x in ('AAA','BBB')]
        with patch.object(M,'MIN_REFERENCE',2):
            d=M.collect(s,v,i,'2026-12-27T01:00:00+07:00')
            self.assertEqual(d['mapping_revision'],B.REVISION);M.validate(d)
            old=copy.deepcopy(d);old.pop('mapping_revision')
            for r in old['rows']:r['parent'],r['child'],r['mapping']=M.legacy_mapping(r['icb'])
            M.validate(old)
            bad=copy.deepcopy(d);bad['mapping_revision']='unknown'
            self.assertRaisesRegex(ValueError,'revision',M.validate,bad)
            bad=copy.deepcopy(d);bad.pop('mapping_revision')
            self.assertRaisesRegex(ValueError,'mapping',M.validate,bad)
    def test_existing_label_precedence(self):
        p=((1,'T','Technology'),(2,'SW','Software and Computer Services'))
        self.assertEqual(M.mapping(p),M.legacy_mapping(p))
        self.assertEqual(M.mapping([]),M.legacy_mapping([]))
