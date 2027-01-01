import inspect
import unittest
from datetime import date
from unittest.mock import MagicMock, patch
import morning_note_v1 as m

class ExportToolbar(unittest.TestCase):
    def test_downloads_include_opinion_and_draft(self):
        st=MagicMock(); cols=[MagicMock() for _ in range(3)]; st.columns.return_value=cols
        day=date(2026,12,29); html='<article>Quan điểm hệ thống</article>'
        with patch('morning_note_export_v1b.export',return_value=(b'png',b'pdf')) as export:
            m._render_downloads(st,day,{},day,[],{},True,'Bản nháp','Ý kiến',html,True)
        export.assert_called_once_with(day,{},day,[],{},'Bản nháp',dark=True,opinion='Ý kiến')
        for col,ext in zip(cols,['png','pdf','html']):
            self.assertEqual(col.download_button.call_args.kwargs['file_name'],f'MIN_Morning_Note_{day}_DRAFT.{ext}')
        self.assertIn(html,cols[2].download_button.call_args.kwargs['data'])
    def test_failure_keeps_html_and_warning(self):
        st=MagicMock(); cols=[MagicMock() for _ in range(3)]; st.columns.return_value=cols
        with patch('morning_note_export_v1b.export',side_effect=ValueError):
            m._render_downloads(st,date(2026,12,29),{},None,[],{},False,'','','<article/>')
        cols[2].download_button.assert_called_once();st.warning.assert_called_once()
        self.assertIn('ValueError',st.warning.call_args.args[0])
        self.assertNotIn('_DRAFT',cols[2].download_button.call_args.kwargs['file_name'])
    def test_toolbar_before_article(self):
        src=inspect.getsource(m._render_day)
        self.assertLess(src.index('_render_downloads(st,'),src.index('st.html(html)'))
        self.assertLess(src.index('st.html(html)'),src.index('Nguồn nghiên cứu ·'))

if __name__=='__main__':unittest.main()
