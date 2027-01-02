import json, tempfile, unittest
from pathlib import Path
from datetime import timedelta
from unittest.mock import patch, MagicMock
from copy import deepcopy
import morning_note_archive_sync_v1j10k as k
from morning_note_archive_v1b import snapshot,save_once
from morning_note_editions_v1j7 import OFFICIAL,marker
from test_morning_note_v1j2_twostage import DAY,F,SESSION,payload

class ArchiveSync(unittest.TestCase):
    def fixture(self, root,version=1):
        p=payload(); now=F+timedelta(days=1)
        doc=snapshot(DAY,F,p['quotes'],SESSION,p['facts'],p['groups'],marker(OFFICIAL),now)
        doc.update(opinion='**Quan điểm MIN**',v1j7=dict(version=version,owner_confirmed=True,approved_at=now.isoformat(),reconstructed=False,previous_edition=None),research_health=[{'private':'do not export'}],secret='private')
        save_once(root/'manual_editions_v1j7'/str(DAY)/f'{version:03}',doc)
        return now,doc
    def test_round_trip_and_history(self):
        with tempfile.TemporaryDirectory() as td:
            a=Path(td)/'private';b=Path(td)/'public';now,doc=self.fixture(a)
            raw,row=k.approved_doc(a,DAY,now); target,new=k.sync_into(b,DAY,now,raw,row)
            self.assertTrue(new);self.assertNotIn('private',target.read_text(encoding='utf-8'))
            r=k.editions_for_render(b,None,DAY,now)[0]
            self.assertEqual(k.signature(DAY,r),k.signature(DAY,row));self.assertIn(DAY,k.public_history(b,now))
            before=target.read_bytes();self.assertFalse(k.sync_into(b,DAY,now,raw,row)[1]);self.assertEqual(before,target.read_bytes())
    def test_unapproved_not_public(self):
        with tempfile.TemporaryDirectory() as td:
            a=Path(td);p=payload();now=F+timedelta(days=1)
            save_once(a,snapshot(DAY,F,p['quotes'],SESSION,p['facts'],p['groups'],'Bản nháp',F))
            self.assertIsNone(k.approved_doc(a,DAY,now));self.assertNotIn(DAY,k.public_history(a,now))
    def test_no_overwrite_and_no_downgrade(self):
        with tempfile.TemporaryDirectory() as td:
            a=Path(td)/'private';b=Path(td)/'public';now,doc=self.fixture(a);raw,row=k.approved_doc(a,DAY,now)
            target,_=k.sync_into(b,DAY,now,raw,row);before=target.read_bytes();different=deepcopy(raw);different['opinion']='Other'
            with self.assertRaises(ValueError):k.sync_into(b,DAY,now,different,row)
            self.assertEqual(before,target.read_bytes())
            self.fixture(a,2);raw2,row2=k.approved_doc(a,DAY,now);k.sync_into(b,DAY,now,raw2,row2)
            with self.assertRaises(ValueError):k.sync_into(b,DAY,now,raw,row)
            self.assertEqual(k.editions_for_render(b,None,DAY,now)[0]['edition']['version'],2)
    def test_failed_serialization_never_written(self):
        with tempfile.TemporaryDirectory() as td:
            a=Path(td)/'private';b=Path(td)/'public';now,_=self.fixture(a);raw,row=k.approved_doc(a,DAY,now)
            raw['company'][0]['source']=''
            with self.assertRaises(ValueError):k.sync_into(b,DAY,now,raw,row)
            self.assertFalse(b.exists())
    def test_demo_shape_guard(self):
        with self.assertRaises(ValueError):k.check_demo(k.DEMO,dict(groups={'world':[],'macro':[],'company':[]}))
    def test_cloud_render_uses_archive_reader_and_guards_missing(self):
        import inspect, morning_note_v1 as m
        self.assertIn('editions_for_render(archive_root,local,day,now)',inspect.getsource(m._render_day))
        self.assertIn('public_history(archive_root,now)',inspect.getsource(m.render))
        self.assertIn('local is None and day not in entries',inspect.getsource(m.render))

    def test_reviewed_seven_company_snapshot(self):
        from morning_note_unified_v1j10j import project
        from test_morning_note_v1j10j_unified import fixture,C
        from test_morning_note_v1j9 import p31
        p=p31();g=fixture();g['world']=[dict(title=f'World {i}',summary='Economic output increased by 15 percent compared with the previous reporting period.',url=f'https://cafef.vn/world-{i}.chn',source='CafeF',published_at='2026-12-30T19:00:00+07:00',symbol='') for i in range(3)]
        g['macro']=[dict(title=f'Macro {i}',summary='Economic output increased by 15 percent compared with the previous reporting period.',url=f'https://cafef.vn/macro-{i}.chn',source='CafeF',published_at='2026-12-30T19:00:00+07:00',symbol='') for i in range(4)]
        # Use distinct headlines to avoid the existing editorial duplicate filter.
        for row,title in zip(g['world'],['Wall Street giảm điểm','Giá vàng thế giới giảm','Fed công bố biên bản']):row['title']=title
        for row,title in zip(g['macro'],['TP HCM thu hút vốn FDI','Thu ngân sách tăng','Xuất khẩu tăng mạnh','Lãi suất liên ngân hàng']):row['title']=title
        for group in ('world','macro'):
            for row in g[group]:row['summary']=row['title']+' trong kỳ báo cáo, theo số liệu công bố mức thay đổi đạt 15% so với cùng kỳ.'
        by={x['symbol']:x for x in project(g,C.date(),C)['company']};g['company']=[by[x] for x in k.EXPECTED];g['watch']=[]
        for key,val in {'VNINDEX':1574.46,'VN30':1670.04,'DX-Y.NYB':107.02,'GC=F':3541.70}.items():p['quotes'][key]['price']=val
        now=C+timedelta(days=1);day=C.date()
        with tempfile.TemporaryDirectory() as td:
            a=Path(td)/'private';b=Path(td)/'public';doc=snapshot(day,C,p['quotes'],day-timedelta(days=1),p['facts'],g,marker(OFFICIAL),now)
            doc.update(opinion='**Quan điểm MIN**',v1j7=dict(version=1,owner_confirmed=True,approved_at=now.isoformat(),reconstructed=False,previous_edition=None))
            save_once(a/'manual_editions_v1j7'/str(day)/'001',doc)
            raw,row=k.approved_doc(a,day,now);target,_=k.sync_into(b,day,now,raw,row)
            reread=k.editions_for_render(b,None,day,now)[0];self.assertEqual(k.signature(day,reread),k.signature(day,row));self.assertEqual([r['symbol'] for r in reread['groups']['company']],k.EXPECTED)

    def test_public_route_does_not_render_unpublished_date(self):
        import os, morning_note_v1 as m
        from unittest.mock import patch,MagicMock
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);st=MagicMock();st.columns.return_value=[st,st]
            with patch.dict(os.environ,{'MIN_MN_LOCAL_CATCHUP':'','MIN_MN_OWNER_EDIT':'false'}), patch.object(m,'ROOT',root), patch('morning_note_history_v1h1.local_root',return_value=None), patch('morning_note_history_v1h1.select_day',return_value=DAY), patch.object(m,'load_index_frame',return_value=None), patch.object(m,'_render_day') as render:
                m.render(st,lambda:None,lambda:None,[],False)
                render.assert_not_called();st.info.assert_called_once()
                self.fixture(root/'data'/'min_morning_note')
                m.render(st,lambda:None,lambda:None,[],False)
                render.assert_called_once()
