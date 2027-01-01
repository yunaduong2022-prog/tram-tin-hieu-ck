import unittest
from copy import deepcopy
from datetime import datetime
from unittest.mock import patch
from morning_note_quality_v1j10g import (compatible, alignment, domestic_upgrade, company_weight, article_meta, repair_selected, FDI, BUDGET, FTSE, ASIA, GOLD)
from morning_note_news_v1j10 import lead

CUT=datetime.fromisoformat('2026-12-31T09:53:43+07:00')
FDI_TITLE='TP HCM thu hút gần 22 tỷ USD vốn FDI năm 2026'
BUDGET_TITLE='Thu ngân sách lần đầu vượt 3 triệu tỷ đồng'
FTSE_TITLE='Dự báo vốn thụ động FTSE giải ngân 2,2 tỷ USD, MSCI đưa vào theo dõi nâng hạng trong tháng 6/2027'
DISBURSE='Đến hết ngày 25/12, giải ngân đầu tư công vượt 100% kế hoạch Chính phủ giao, đạt hơn 148.130 tỷ đồng.'
FDI_BODY='Vốn FDI vào TP HCM năm 2026 dự kiến đạt gần 22 tỷ USD, gấp đôi kế hoạch.'
BUDGET_BODY='Thu ngân sách năm 2026 ước đạt 3,134 triệu tỷ đồng, vượt dự toán 23,9%.'

def row(title,summary,url,published='2026-12-30T15:57:00+07:00'):
    return dict(title=title,summary=summary,url=url,published_at=published,source='publisher',symbol='')

def fixture():
    return dict(world=[row('Wall Street đồng loạt giảm','Chứng khoán Mỹ giảm điểm trong phiên 30/12.','https://finance.yahoo.com/quote/%5EDJI/history/'),row('Chứng khoán châu Á diễn biến trái chiều trước các thông tin về AI và Fed','Thị trường chờ biên bản cuộc họp Fed.',ASIA),row(FTSE_TITLE,'VNDIRECT kỳ vọng Việt Nam vào danh sách theo dõi MSCI.',FTSE,'2026-12-31T07:51:00+07:00')],macro=[row(FDI_TITLE,DISBURSE,FDI),row(BUDGET_TITLE,DISBURSE,BUDGET),row('Lãi suất và tăng trưởng lợi nhuận','Tăng trưởng lợi nhuận có thể hỗ trợ định giá thị trường.','https://vneconomy.vn/phan-tich.htm')],company=[],watch=[])

class EditorialQuality(unittest.TestCase):
    def test_fdi_not_disbursement(self):
        self.assertFalse(compatible(FDI_TITLE,DISBURSE))
        self.assertTrue(compatible(FDI_TITLE,FDI_BODY))
        self.assertEqual(lead(FDI_TITLE,'',[DISBURSE,FDI_BODY]),FDI_BODY)
        self.assertEqual(lead(FDI_TITLE,'',[DISBURSE]),'')
    def test_budget_not_disbursement(self):
        self.assertFalse(compatible(BUDGET_TITLE,DISBURSE))
        self.assertEqual(lead(BUDGET_TITLE,'',[DISBURSE,BUDGET_BODY]),BUDGET_BODY)
    def test_ftse_both_subjects(self):
        self.assertFalse(compatible(FTSE_TITLE,'Việt Nam có thể vào danh sách MSCI tháng 6/2027.'))
        self.assertTrue(compatible(FTSE_TITLE,'VNDIRECT dự báo 2,2 tỷ USD theo FTSE; Việt Nam có thể được MSCI đưa vào danh sách theo dõi.'))
        self.assertTrue(domestic_upgrade(row(FTSE_TITLE,'Việt Nam được kỳ vọng nâng hạng.',FTSE)))
        self.assertFalse(domestic_upgrade(row('MSCI tăng điểm tại Mỹ','Chứng khoán Mỹ tăng.',FTSE)))
    def test_rank_routes_upgrade_to_domestic(self):
        from morning_note_news_v1b import rank
        title=FTSE_TITLE
        body='VNDIRECT dự báo vốn thụ động theo FTSE khoảng 2,2 tỷ USD; Việt Nam có thể được MSCI đưa vào danh sách theo dõi.'
        data=[dict(title=title,desc=body,link=FTSE,date=CUT,source='VnEconomy'),dict(title=FDI_TITLE,desc=DISBURSE,link=FDI,date=CUT,source='VnExpress')]
        groups=rank(data,CUT,set())
        self.assertEqual([x['url'] for x in groups['macro']],[FTSE])
        self.assertFalse(groups['world'])
    def test_priority(self):
        self.assertGreater(company_weight({'title':'PVS công bố hợp đồng','summary':'Hợp đồng 2.000 tỷ đồng.'}),company_weight({'title':'PNJ gửi giấy mời họp','summary':'Gửi 3 thông báo.'}))
    def test_meta(self):
        self.assertEqual(article_meta(row('a','b',FDI)),'30/12/2026 · publisher')
        self.assertEqual(article_meta({'missing':True}),'')
        self.assertEqual(article_meta({'source':'Yahoo Finance','published_at':CUT.isoformat()}),'Mốc tổng hợp 31/12/2026 · Yahoo Finance')
    def test_selected_repair_idempotent(self):
        groups=fixture();original=deepcopy(groups)
        revised,audit=repair_selected(groups,CUT,CUT.date())
        self.assertEqual(groups,original);self.assertEqual(revised['company'],groups['company']);self.assertEqual(revised['watch'],groups['watch'])
        self.assertEqual((len(revised['world']),len(revised['macro'])),(3,4))
        self.assertTrue(audit['reclassified_ftse']);self.assertIn(GOLD,[r['url'] for r in revised['world']])
        for r in revised['macro']:
            self.assertTrue(compatible(r['title'],r['summary']))
        again,report=repair_selected(revised,CUT,CUT.date());self.assertEqual(revised,again);self.assertFalse(report['corrected_urls'])
    def test_cutoff_and_date(self):
        g=fixture();g['macro'][0]['published_at']='2027-01-01T00:00:00+07:00'
        with self.assertRaises(ValueError):repair_selected(g,CUT,CUT.date())
        with self.assertRaises(ValueError):repair_selected(fixture(),CUT,'2027-01-01')
    def test_real_revision_store_preserves_non_news(self):
        from test_morning_note_v1j10a_draft import SelectedDraft,LATE,RevisionStore,v,r,DAY
        case=SelectedDraft('test_no_write_when_existing_archive');case.setUp()
        try:
            old=deepcopy(case.original['payload']);old['groups']=fixture()
            from morning_note_watch_v1j10d import REVIEWED
            old['groups']['watch']=[dict(symbol=c,story=dict(REVIEWED[c],symbol=c)) for c in ('GVR','PVS','HDG')]
            old['groups']['company']=[row('Doanh nghiệp công bố kết quả','Doanh thu đạt 1.000 tỷ đồng.','https://cafef.vn/doanh-nghiep.chn')]
            from morning_note_opinion_v1j6 import owner_store,save,latest
            opinion_store=owner_store(case.archive);opinion=save(opinion_store,DAY,'**Quan điểm MIN** Giữ nguyên nội dung.',LATE)
            path=case.stages/case.base.key(DAY,'morning');path.unlink()
            initial=v.stage_doc('morning',DAY,CUT,old,catchup=True);case.base.put(DAY,'morning',initial)
            with patch('morning_note_news_v1j10.refresh_payload',side_effect=AssertionError('No live refresh')):
                result=r.refresh_existing(case.stages,case.archive,DAY,root=case.data,editorial_only=True,now_fn=lambda:LATE)
            self.assertTrue(result['ok'],result);self.assertEqual(result['after']['macro'],4)
            final=RevisionStore(case.base).get(DAY,'morning');self.assertEqual(final['observed_at'],initial['observed_at'])
            self.assertEqual(final['payload']['facts'],old['facts']);self.assertEqual(final['payload']['quotes'],old['quotes']);self.assertEqual(final['payload']['session'],old['session']);self.assertEqual(case.base.get(DAY,'morning'),initial)
            self.assertEqual(final['payload']['groups']['watch'],old['groups']['watch']);self.assertEqual(final['payload']['groups']['company'],old['groups']['company'])
            self.assertEqual(latest(opinion_store,DAY),opinion)
            self.assertFalse((case.archive/f'{DAY}.json').exists())
        finally:case.doCleanups()
