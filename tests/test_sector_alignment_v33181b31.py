import unittest
import pandas as pd
from min_table_alignment_v33181b31 import native_alignment, sector_display
import sector_preview_ui_v33181b28 as UI


class Alignment(unittest.TestCase):
    def setUp(self):
        self.df=pd.DataFrame({'Ngành':['Điện','Thép','Dầu khí','Khác'],'% kỳ':[10.2,-2.,2.,None],'RS kỳ':[0.,2.,-1.,None],'Độ phủ':['20/26','8/12','1/2','0/2']})

    def test_native_alignment_all_columns(self):
        config=native_alignment(self.df)
        self.assertEqual(set(config),set(self.df.columns))
        self.assertTrue(all(c['alignment']=='left' for c in config.values()))

    def test_preserve_config(self):
        existing={'Ngành':{'width':'large','pinned':True},'% kỳ':{'format':'%.2f'},'RS kỳ':None,'Độ phủ':'Đủ giá'}
        result=native_alignment(self.df,existing)
        self.assertEqual(result['Ngành'],{'width':'large','pinned':True,'alignment':'left'})
        self.assertIsNone(result['RS kỳ']);self.assertEqual(result['Độ phủ']['label'],'Đủ giá')
        self.assertNotIn('alignment',existing['Ngành'])

    def test_numeric_sort_and_no_mutation(self):
        before=self.df.copy(deep=True);style=sector_display(self.df,UI._SIGNED)
        self.assertEqual(style.data.sort_values('% kỳ')['Ngành'].tolist(),['Thép','Dầu khí','Điện','Khác'])
        pd.testing.assert_frame_equal(before,self.df)
        self.assertTrue(pd.isna(style.data.loc[3,'% kỳ']))

    def test_colors_and_format(self):
        style=sector_display(self.df,UI._SIGNED);style._compute()
        self.assertIn(('color','#29a87d'),style.ctx[(0,1)])
        self.assertIn(('color','#d95b68'),style.ctx[(1,1)])
        self.assertIn(('color','#8b95a5'),style.ctx[(3,1)])
        self.assertEqual(style._display_funcs[(0,1)](10.2),'+10.20')
        self.assertEqual(style._display_funcs[(3,1)](float('nan')),'—')
        self.assertEqual(style._display_funcs[(0,2)](0),'+0.00')

    def test_native_selection_passthrough(self):
        class Fake:
            def dataframe(self,style,**kwargs):self.style=style;self.kwargs=kwargs
        fake=Fake();cb=lambda:None
        UI._frame(fake,self.df,key='grid',on_select=cb,selection_mode='single-row')
        self.assertIs(fake.kwargs['on_select'],cb)
        self.assertEqual(fake.kwargs['key'],'grid');self.assertEqual(fake.kwargs['selection_mode'],'single-row')
        self.assertEqual(fake.kwargs['width'],'stretch')
        self.assertEqual(fake.kwargs['column_config']['% kỳ']['alignment'],'left')
        self.assertEqual(fake.style.data['Ngành'].tolist(),self.df['Ngành'].tolist())

    def test_empty_frame(self):
        class Fake:
            def info(self,msg):self.msg=msg
        fake=Fake();UI._frame(fake,self.df.iloc[:0]);self.assertTrue(fake.msg)

    def test_nullable_signed_and_zero(self):
        df=pd.DataFrame({'% kỳ':pd.Series([0,pd.NA],dtype='Float64')})
        s=sector_display(df,UI._SIGNED);s._compute()
        self.assertEqual(s.data.iloc[0,0],0);self.assertTrue(pd.isna(s.data.iloc[1,0]))

if __name__=='__main__':unittest.main()
