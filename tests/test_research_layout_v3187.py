import re,unittest
from datetime import datetime
from stock_research_unified_v3172 import load_parts
from stock_research_professional_v3171 import project_tracker
from compact_research_v3177 import business_html
from research_design_v3180 import land_labels
from emerald_research_v3179 import plan_html
from stock_research_premium_v3172 import earnings_without_chart
from research_refinement_v3185 import broker_gap_html
from research_layout_v3187 import business_layout,split_section,broker_layout,news_grid,flow_kpis
from news_sources_v3185 import validated_export,enrich,render_article,SEED
from stock_news_v3184 import VN

class Layout(unittest.TestCase):
    def setUp(self):self.parts=load_parts()[1]
    def test_business_preserves_tables_and_sources(self):
        s=land_labels(business_html(project_tracker(self.parts['business'])))
        out=business_layout(s)
        self.assertIn('v3187-donut',out);self.assertIn('ha cao su tại Việt Nam',out)
        self.assertIn('33,3%',out);self.assertIn('66,7%',out)
        self.assertEqual(re.findall(r'<table>.*?</table>',s,re.S),re.findall(r'<table>.*?</table>',out,re.S))
        self.assertEqual(re.findall(r'href="[^"]+"',s),re.findall(r'href="[^"]+"',out))
        self.assertIn('không phải toàn bộ đất KCN đã phê duyệt',out)
        self.assertIn('không phải số phải thu',out)
        self.assertEqual(business_layout(s.replace('~15.000 ha','~16.000 ha')),s.replace('~15.000 ha','~16.000 ha'))
    def test_earnings_preserves_all_cells_and_note(self):
        s=plan_html(earnings_without_chart(self.parts['earnings']))
        head,body=split_section(s)
        self.assertEqual(head.removesuffix('</section>')+body+'</section>',s)
        self.assertIn('id="phr-snapshot-minkq"',head)
        self.assertIn('phr-snapshot-financialtable',body)
        self.assertIn('Nhận định:',body)
    def test_broker_full_rows_and_computed_summary(self):
        s=broker_gap_html(self.parts['broker'],28150,'2026-12-18')
        h,b,r=broker_layout(s,28150,'2026-12-18')
        for v in ('35.925','+27,6%','2/3','28.150','2 báo cáo có giá mục tiêu'):self.assertIn(v,h)
        for v in ('34.750','37.100','+23,4%','+31,8%','1.598','1.947','481','1.397','499','559','1.589','1.852','<td>—</td>','WiData','Không phải mức sinh lời cam kết'):self.assertIn(v,b)
        self.assertEqual(b.count('<table>'),2);self.assertIn('34.750–37.100',r)
        for price,day in ((None,None),(0,'2026-12-18'),(float('nan'),'2026-12-18'),(28150,'2026-12-15')):
            h,b,r=broker_layout(broker_gap_html(self.parts['broker'],price,day),price,day)
            self.assertNotIn('+27,6%',h);self.assertIn('Chưa có giá phù hợp',h);self.assertNotIn('28.150',r)
    def test_news_order_and_links(self):
        now=datetime(2026,12,18,18,tzinfo=VN);rows,_=validated_export(SEED,'PHR',now);rows=enrich(rows,30,now)
        cards=[render_article(r) for r in rows];out=news_grid(cards)
        self.assertEqual(out.count('<article'),len(cards));self.assertEqual(out.split('<div class="min3187-news-grid">',1)[1],''.join(cards)+'</div>')
        self.assertIn('repeat(2,minmax(0,1fr))',out);self.assertIn('@media(max-width:800px)',out)
    def test_flow_missing_not_zero(self):
        for dark in (True,False):
            h=flow_kpis({'values':(-300e6,-1.98e9,None)},dark)
            for v in ('-0,30 tỷ','-1,98 tỷ','Chưa đủ dữ liệu','20 phiên liền kề'):self.assertIn(v,h)
            self.assertNotIn('0,00 tỷ',h)
            self.assertIn('0,00 tỷ',flow_kpis({'values':(0,None,None)},dark))
if __name__=='__main__':unittest.main()
