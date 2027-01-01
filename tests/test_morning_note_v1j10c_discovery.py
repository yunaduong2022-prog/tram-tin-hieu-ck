import unittest
from urllib.parse import urlsplit,parse_qs
from xml.sax.saxutils import escape
from morning_note_news_v1j10 import discover,url_kind,listing_articles
from test_morning_note_v1j10_news import NOW,html

CODES=['GVR','PVS','HDG']
URLS={code:f'https://cafef.vn/{code.lower()}-cong-bo-du-an-188261210120000001.chn' for code in CODES}
PROFILE='https://finance.vietstock.vn/HDG-ctcp-tap-doan-ha-do.htm'
NAV='https://banggia.vietstock.vn/bang-gia/hose'
HOME='https://vnexpress.net/'

def rss(*links):
    return '<rss><channel>'+''.join('<item><link>'+escape(u)+'</link></item>' for u in links)+'</channel></rss>'

class DiscoveryRecovery(unittest.TestCase):
    def test_audit_non_article_urls(self):
        for u in [PROFILE,'https://finance.vietstock.vn/HDG/ho-so-doanh-nghiep.htm','https://cafef.vn/du-lieu/hose/hdg-tin-tuc.chn']:
            self.assertEqual(url_kind(u),'listing')
        for u in [NAV,HOME,'https://cafef.vn/thi-truong-chung-khoan.chn','https://finance.vietstock.vn/']:
            self.assertEqual(url_kind(u),'navigation')
        self.assertEqual(url_kind(URLS['HDG']),'article')
        self.assertEqual(url_kind('https://example.org/news.htm'),'blocked')

    def test_listing_links_need_matching_issuer_and_article(self):
        markup=f'<a href="{URLS["HDG"]}">HDG công bố dự án mới</a><a href="{URLS["PVS"]}">PVS ký hợp đồng</a><a href="{NAV}">HDG bảng giá</a>'
        self.assertEqual(listing_articles(markup,PROFILE,'HDG'),[URLS['HDG']])

    def test_each_issuer_gets_direct_search_and_listing_expansion(self):
        calls=[]
        def reader(url,search=False):
            calls.append((url,search))
            if search:
                q=parse_qs(urlsplit(url).query)['q'][0]
                if q.startswith('GVR '):return rss(URLS['GVR'],NAV,HOME)
                if q.startswith('PVS '):return rss(URLS['PVS'])
                if q.startswith('HDG '):return rss(PROFILE,NAV)
                return rss()
            if url==PROFILE:return f'<a href="{URLS["HDG"]}">HDG công bố dự án</a>'
            if url in URLS.values():
                code=next(k for k,v in URLS.items() if v==url)
                return html(title=f'{code} công bố kế hoạch doanh thu',body=f'{code} dự kiến doanh thu năm 2027 đạt 25.000 tỷ đồng, tăng 10% so với kế hoạch năm trước.',description=f'{code} công bố kế hoạch hoạt động năm tới.',datePublished='2026-12-12T08:00:00+07:00')
            raise AssertionError('Should not fetch navigation '+url)
        rows,errors,audit=discover([],CODES,NOW,reader=reader,include_topics=False)
        self.assertEqual(audit['watch_verified'],CODES[:1]+['HDG','PVS'])
        self.assertEqual(len(rows),3);self.assertEqual(audit['engine_version'],'V1J10G')
        self.assertEqual(len(audit['search_diagnostics']),12)
        self.assertTrue(any(x['state']=='expanded' and x['url']==PROFILE for x in audit['listing_diagnostics']))
        self.assertTrue(all(x['article_urls']==1 and x['verified']==1 for x in audit['watch_coverage'].values()))
        self.assertNotIn((HOME,False),calls);self.assertNotIn((NAV,False),calls)

    def test_zero_results_visible_per_issuer(self):
        _,_,audit=discover([],CODES,NOW,reader=lambda u,search=False:rss(),include_topics=False)
        self.assertEqual(audit['watch_verified'],[])
        self.assertEqual(len(audit['search_diagnostics']),12)
        self.assertTrue(all(x['state']=='no_candidate' for x in audit['search_diagnostics']))
        self.assertTrue(all(x['article_urls']==0 for x in audit['watch_coverage'].values()))
