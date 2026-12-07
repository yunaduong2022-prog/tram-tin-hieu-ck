"""Standard-library preflight using staged source from the checkout."""
import ast, importlib, sys, tempfile, unittest
from pathlib import Path
import patch2811 as p
ROOT=Path(__file__).resolve().parent
BEFORE=ROOT/'before'; AFTER=ROOT/'after'
sys.path.insert(0,str(AFTER))
H=importlib.import_module(p.NEW_HM[:-3])
OLD_TEXT=p.norm((BEFORE/p.OLD_HM).read_bytes())
NEW_TEXT=p.norm((AFTER/p.NEW_HM).read_bytes())
APP=p.norm((AFTER/'app.py').read_bytes())

class Tests(unittest.TestCase):
    def test_fa_status_real(self):
        values=['Đủ chỉ tiêu FA','Đủ chỉ tiêu',' ĐỦ  CHỈ TIÊU FA ','Đủ điểm theo ngành · EOD ước tính','Tham khảo · BANK FA ước tính','Chưa đủ dữ liệu',None,'Đủ chỉ tiêu FA · Tham khảo']
        rows=[dict(s=80,g='Tốt',t=v) for v in values]
        r=H.fa_summary(rows,'s','g','t')
        self.assertEqual(r['full'],3);self.assertEqual(r['total'],8);self.assertEqual(sum(r['statuses'].values()),8)
        self.assertIn('3/8',H.fa_summary_html(r,True))
    def test_fa_missing_and_zero(self):
        r=H.fa_summary([{'s':None,'g':'Chưa đánh giá','t':None},{'s':0,'g':'Yếu','t':'Chưa đủ dữ liệu'},{'s':float('nan'),'g':'Chưa đánh giá','t':'nan'}],'s','g','t')
        self.assertEqual((r['scored'],r['full'],r['total']),(1,0,3))
        self.assertEqual(H.fa_summary([], 's','g','t')['full'],0)
    def test_heatmap_only_fa_change(self):
        self.assertEqual(NEW_TEXT,p.patch_heatmap(OLD_TEXT))
        self.assertEqual(NEW_TEXT.replace("if ' '.join(label.casefold().split()) in ('đủ chỉ tiêu','đủ chỉ tiêu fa'):full+=1","if label=='Đủ chỉ tiêu':full+=1"),OLD_TEXT)
    def test_imports(self):
        self.assertEqual(APP.count('import advanced_heatmap_ui2811 as HM'),2)
        self.assertNotIn('import advanced_heatmap_ui2810 as HM',APP)
        for n in ('prepare','render','fa_summary','trend_html','fa_styler','scale_html','order_sectors'):
            self.assertTrue(callable(getattr(H,n)))
    def test_cache_caps(self):
        for f,caps in p.CAPS.items():
            s=p.norm((AFTER/f).read_bytes())
            for n,c in caps.items():
                d=p.fn(s,n).decorator_list[0]
                self.assertEqual(next(ast.literal_eval(k.value) for k in d.keywords if k.arg=='max_entries'),c)
                before=p.fn(p.norm((BEFORE/f).read_bytes()),n).decorator_list[0]
                self.assertEqual({k.arg:ast.dump(k.value) for k in d.keywords if k.arg!='max_entries'},{k.arg:ast.dump(k.value) for k in before.keywords if k.arg!='max_entries'})
    def test_unchanged_other_functions(self):
        for f in p.MODIFIED:
            before=ast.parse(p.norm((BEFORE/f).read_bytes()));after=ast.parse(p.norm((AFTER/f).read_bytes()))
            old={n.name:ast.dump(ast.Module(body=n.body,type_ignores=[])) for n in before.body if isinstance(n,ast.FunctionDef)}
            new={n.name:ast.dump(ast.Module(body=n.body,type_ignores=[])) for n in after.body if isinstance(n,ast.FunctionDef)}
            self.assertEqual(old.keys(),new.keys())
            for n in old:
                if f=='app.py' and n in ('build_frames','drop_small_caps','_fp288_view','_fp26_extra_view'):continue
                if f=='min_t2_swing.py':continue
                self.assertEqual(old[n],new[n],(f,n))
    def test_retention(self):
        for k in ('DAILY_KEEP','W_KEEP','KEEP_F64'):
            def value(s):return ast.dump(next(n.value for n in ast.parse(s).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==k for t in n.targets)))
            self.assertEqual(value(APP),value(p.norm((BEFORE/'app.py').read_bytes())))
    def test_prepared_and_cache(self):
        self.assertIn('load_eod.clear()',APP);self.assertIn('if data_mode == MODE_EOD:\n    _PREPARED = SC.load_if_valid()',APP)
        self.assertIn('min_memory_ui2811.py',(AFTER/'startup_accel.py').read_text(encoding='utf8'))
    def test_fail_closed(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            for f in p.MODIFIED+(p.OLD_HM,): (root/f).write_bytes((BEFORE/f).read_bytes())
            (root/p.OLD_HM).write_text('unexpected',encoding='utf8')
            with self.assertRaises(ValueError):p.stage(root,root/'stage')
            self.assertFalse((root/'stage'/'after').exists())
    def test_crlf_stage(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            for f in p.MODIFIED+(p.OLD_HM,): (root/f).write_bytes((BEFORE/f).read_bytes())
            (root/'app.py').write_bytes(p.norm((BEFORE/'app.py').read_bytes()).replace('\n','\r\n').encode('utf-8-sig'))
            self.assertEqual(p.stage(root,root/'stage'),'READY')
            b=(root/'stage'/'after'/'app.py').read_bytes();self.assertTrue(b.startswith(b'\xef\xbb\xbf'));self.assertNotIn(b'\n',b.replace(b'\r\n',b''))
    def test_compilation(self):
        for f in p.MODIFIED+p.NEW:compile(p.norm((AFTER/f).read_bytes()),f,'exec')

if __name__=='__main__':unittest.main()
