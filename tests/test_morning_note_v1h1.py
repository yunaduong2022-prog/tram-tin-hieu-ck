import tempfile, unittest
from datetime import timedelta, datetime
from pathlib import Path
from unittest.mock import MagicMock, patch
import morning_note_v1 as m
import morning_note_history_v1h1 as h
from morning_note_archive_v1b import snapshot, save_once
from morning_note_editor_v1h import draft_notice
from test_morning_note_v1b import D,S,C,row

class V1H1(unittest.TestCase):
    def fixture(self):
        q={code:dict(price=1556.94,points=-16.2,change=-1.03,day=str(S),source='TEST') for code,_ in m.LABELS}
        g=m.stories([row('Phố Wall giảm điểm, cổ phiếu công nghệ bị bán'),row('Lãi suất liên ngân hàng giảm'),row('FPT công bố lợi nhuận')],C,{'FPT'})
        return q,g
    def test_history_real_dates_and_order(self):
        q,g=self.fixture();now=C+timedelta(days=1)
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);save_once(root,snapshot(D,C,q,S,[],g,'Bản phục dựng',now))
            (root/'2026-12-27.json').write_text('{}');(root/'research_editorial.json').write_text('{}')
            entries=h.history([root],now)
            self.assertEqual(list(entries),[D]);self.assertIn('1.556,94',entries[D]['brief']);self.assertEqual(h.default_day(entries,now),D)
            self.assertEqual(h.default_day({},now),now.date())
    def test_root_priority_and_immutable(self):
        q,g=self.fixture();now=C+timedelta(days=1)
        with tempfile.TemporaryDirectory() as a,tempfile.TemporaryDirectory() as b:
            for root,status in [(a,'repo'),(b,'local')]:save_once(root,snapshot(D,C,q,S,[],g,status,now))
            self.assertEqual(h.load_day([a,b],D,now)['status'],'repo')
            self.assertEqual(h.load_day([b],D,now)['status'],'local')
            with self.assertRaises(FileExistsError):h.persist(b,D,C,q,S,[],g,'new',now,[],[])
            self.assertEqual(h.load_day([b],D,now)['status'],'local')
    def test_cutoff_and_save_gate(self):
        q,g=self.fixture();now=C+timedelta(days=1)
        self.assertEqual(h.cutoff_for(D,now),C);self.assertEqual(h.cutoff_for(D,C-timedelta(minutes=1)),C-timedelta(minutes=1))
        self.assertTrue(h.can_save(D,C,q,S,g,5,5,now));self.assertFalse(h.can_save(D,C,q,S,g,4,5,now));self.assertFalse(h.can_save(D,C,q,S,g,5,5,C-timedelta(seconds=1)))
        self.assertFalse(h.can_save(D,C,q,S,{**g,'world':[]},5,5,now))
        with tempfile.TemporaryDirectory() as td:
            save_once(td,snapshot(D,C-timedelta(minutes=1),q,S,[],g,'preview',C))
            self.assertIsNone(h.load_day([td],D,now))
    def test_no_future_data_and_reconstruction_label(self):
        rows=[dict(ok=True,symbol='^DJI',days=[str(S-timedelta(days=1)),str(S),str(D)],points=[100,110,999])]
        q=m.international(rows,D)['^DJI'];self.assertEqual(q['price'],110);self.assertEqual(q['day'],str(S))
        groups=m.stories([row('Fed giữ lãi suất',6),row('Fed giảm lãi suất',8)],C,set());self.assertEqual(len(groups['world']),1);self.assertIn('giữ',groups['world'][0]['title'])
        self.assertIn('phục dựng',draft_notice('Bản phục dựng'));self.assertNotIn('phục dựng',draft_notice('Bản lưu'))
    def test_opt_in_local_storage(self):
        with patch.dict('os.environ',{'MIN_MN_LOCAL_ARCHIVE':''}):self.assertIsNone(h.local_root())
        with tempfile.TemporaryDirectory() as td,patch.dict('os.environ',{'MIN_MN_LOCAL_ARCHIVE':td}):self.assertEqual(h.local_root(),Path(td))
    def test_render_historical_loaders_and_archive_priority(self):
        q,g=self.fixture();now=C+timedelta(days=1)
        st=MagicMock();st.columns.side_effect=lambda spec,**kw:[MagicMock() for _ in range(len(spec) if isinstance(spec,list) else spec)];st.button.return_value=False;st.toggle.return_value=False
        intl=MagicMock(return_value=([dict(ok=True,symbol='^DJI',days=[str(S-timedelta(days=1)),str(S),str(D)],points=[100,110,999])],''))
        rss=MagicMock(return_value=([row('Fed giữ lãi suất',6),row('Fed giảm lãi suất',8)],[],5,5))
        research=MagicMock(return_value=([],[])); index=MagicMock()
        with tempfile.TemporaryDirectory() as td,patch.object(m,'indices',return_value=({k:v for k,v in q.items() if k in ('VNINDEX','VN30')},S)),patch.object(m,'load_index_frame'),patch.object(m,'market',return_value=[]),patch.object(m,'rss_cached',rss),patch.object(m,'research_cached',research),patch('morning_note_export_v1b.export',return_value=(b'png',b'pdf')):
            root=Path(td);m._render_day(st,index,intl,{'FPT'},False,None,None,None,D,now,root,None)
            intl.assert_called_once();rss.assert_called_once();research.assert_called_once_with(D)
            article=st.html.call_args.args[0];self.assertIn('110,00',article);self.assertNotIn('999,00',article);self.assertIn('phục dựng',article);self.assertIn('Fed giữ',article);self.assertNotIn('Fed giảm',article)
            save_once(root,snapshot(D,C,q,S,[],g,'repo',now));intl.reset_mock();rss.reset_mock();research.reset_mock()
            m._render_day(st,index,intl,{'FPT'},False,None,None,None,D,now,root,None)
            intl.assert_not_called();rss.assert_not_called();research.assert_not_called()

if __name__=='__main__':unittest.main()
