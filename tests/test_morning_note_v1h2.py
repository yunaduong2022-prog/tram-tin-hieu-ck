import tempfile, unittest
from datetime import date, datetime, timedelta
from pathlib import Path
import pandas as pd
from unittest.mock import patch
import morning_note_v1 as m
from morning_note_history_v1h2 import entries_from_eod
from morning_note_history_v1h1 import default_day
from morning_note_archive_v1b import snapshot,save_once
from morning_note_editor_v1h import display_groups,complete_lead
from test_morning_note_v1b import D,S,C,row

class V1H2(unittest.TestCase):
    def frame(self):
        dates=['2026-12-23','2026-12-24','2026-12-25','2026-12-28']
        return pd.DataFrame({'Mã':['VNINDEX']*4,'Ngày':dates,'Giá đóng cửa':[1600,1560,1573.14,1556.94]})
    def test_history_without_json(self):
        now=datetime(2026,12,30,0,40,tzinfo=m.VN)
        with tempfile.TemporaryDirectory() as td:
            out=entries_from_eod(self.frame(),now,[],Path(td))
        self.assertEqual(list(out),[D,S,date(2026,12,25),date(2026,12,24)])
        self.assertEqual(out[D]['session'],S)
        self.assertIn('giảm 16,20 điểm',out[D]['title']);self.assertIn('1.556,94',out[D]['brief']);self.assertIn('-1,03%',out[D]['brief'])
        self.assertEqual(out[S]['session'],date(2026,12,25));self.assertEqual(default_day(out,now),D)
        self.assertTrue(out[D]['provisional']);self.assertNotIn(date(2026,12,26),out)
    def test_cutoff_future_and_gap(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); frame=self.frame(); out=entries_from_eod(frame,C-timedelta(seconds=1),[],root)
            self.assertNotIn(D,out)
            out=entries_from_eod(frame,C+timedelta(days=7),[],root)
            self.assertEqual(max(out),D) # no fictional dates after stale EOD
            self.assertNotIn(D,entries_from_eod(frame,C-timedelta(days=1),[],root))
    def test_conflict_no_false_return(self):
        frame=pd.concat([self.frame(),pd.DataFrame({'Mã':['VNINDEX'],'Ngày':['2026-12-25'],'Giá đóng cửa':[999]})])
        with tempfile.TemporaryDirectory() as td:
            out=entries_from_eod(frame,C,[],Path(td))
        self.assertNotIn(S,out);self.assertNotIn('%',out[D]['brief'])
    def test_archive_priority_and_summary(self):
        q={code:dict(price=1556.94,change=-1.03,points=-16.2,day=str(S),source='TEST') for code,_ in m.LABELS}
        groups=m.stories([row('Fed giữ lãi suất',desc='Fed giữ nguyên lãi suất trong tháng.')],C,set())
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);save_once(root,snapshot(D,C,q,S,[],groups,'Bản phục dựng',C))
            out=entries_from_eod(self.frame(),C,[root],root)
            self.assertTrue(out[D]['saved']);self.assertEqual(out[D]['title'],'Fed giữ lãi suất');self.assertIn('giữ nguyên',out[D]['brief'])
    def test_same_session_facts(self):
        with tempfile.TemporaryDirectory() as td,patch.object(m,'market',side_effect=lambda session,price,root: [('Độ rộng HOSE','108 tăng · 398 giảm · 57 đứng giá','TEST')] if session==S else []):
            out=entries_from_eod(self.frame(),C,[],Path(td))
        self.assertIn('398 mã giảm',out[D]['brief']);self.assertNotIn('398',out[S]['brief'])
    def test_summary_recovery_no_invention(self):
        lead='Fed giữ nguyên lãi suất trong bối cảnh thị trường chờ thêm các dữ liệu kinh tế quan trọng và đánh giá triển vọng lạm phát. '
        long='Fed giữ nguyên lãi suất '+('trong bối cảnh thị trường còn nhiều bất định và các nhà đầu tư tiếp tục theo dõi dữ liệu kinh tế ' * 4)+'.'
        self.assertEqual(complete_lead(long),long)
        groups=m.stories([row('Fed giữ lãi suất',desc=long)],C,set()); self.assertEqual(groups['world'][0]['summary'],long)
        self.assertEqual(complete_lead('Một đoạn chưa hoàn chỉnh…'),'')
        self.assertEqual(complete_lead(lead+'Đoạn bị cắt...'),lead.strip())
        raw={'world':[dict(title='Tin',summary='Góc nhìn từ nguồn tin: Một đoạn bị cắt... (Xem bài gốc)')]}
        self.assertEqual(display_groups(raw)['world'],[])
        self.assertIn('Góc nhìn',raw['world'][0]['summary'])

if __name__=='__main__':unittest.main()
