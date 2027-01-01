"""Regression for the public, unsaved Morning Note route."""
import ast
import inspect
import os
import tempfile
import textwrap
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import MagicMock, patch
from contextlib import ExitStack
import morning_note_v1 as m
import morning_note_twostage_v1j2 as v


class ReachedGate(Exception):
    pass


class V1J10J4Public(unittest.TestCase):
    def test_cutoff_bound_before_conditional_paths(self):
        body=ast.parse(textwrap.dedent(inspect.getsource(m._render_day))).body[0].body
        if isinstance(body[0],ast.Expr) and isinstance(body[0].value,ast.Constant) and isinstance(body[0].value.value,str):
            body=body[1:]
        stmt=body[0]
        self.assertIsInstance(stmt,ast.ImportFrom)
        self.assertEqual(stmt.module,'morning_note_twostage_v1j2')
        self.assertTrue(any(a.name=='cutoff' and a.asname=='scheduled_cutoff' for a in stmt.names))

    def test_public_unsaved_reaches_validation_gate(self):
        # Stop at the existing validation gate; no network or write/publish actions.
        for day in (date(2026,12,31),date(2027,1,1)):
            for minutes in (-1,1):
                with self.subTest(day=day,minutes=minutes), tempfile.TemporaryDirectory() as td, ExitStack() as stack:
                    now=v.cutoff(day)+timedelta(minutes=minutes)
                    st=MagicMock()
                    st.columns.side_effect=lambda spec,**kw:[st]*(len(spec) if isinstance(spec,(list,tuple)) else spec)
                    for action in ('checkbox','button','toggle'):
                        getattr(st,action).return_value=False
                    groups={'world':[],'macro':[],'company':[],'watch':[]}
                    stack.enter_context(patch.dict(os.environ,{'MIN_MN_LOCAL_CATCHUP':'','MIN_MN_LOCAL_ARCHIVE':'','MIN_MN_OWNER_EDIT':'false','MIN_MN_AUTO_PUBLISH_ENABLED':'false'}))
                    mocks={
                        'morning_note_history_v1h1.load_day':None,
                        'morning_note_editions_v1j7.load_editions':[],
                        'morning_note_v1i.previous_stories':[],
                        'morning_note_v1.indices':({},day-timedelta(days=1)),
                        'morning_note_v1.archived':(groups,True),
                        'morning_note_v1.market':[],
                        'morning_note_v1.research_cached':([],[]),
                        'morning_note_v1i.with_liquidity':[],
                        'morning_note_v1i.with_foreign':[],
                        'morning_note_editor_v1h.display_groups':groups,
                        'morning_note_editor_v1h.public_backfill':(groups,False),
                        'morning_note_v1i.filter_groups':groups,
                        'morning_note_v1.international':{},
                    }
                    for name,value in mocks.items():
                        stack.enter_context(patch(name,return_value=value))
                    gate=stack.enter_context(patch('morning_note_v1i.gate',side_effect=ReachedGate))
                    with self.assertRaises(ReachedGate):
                        m._render_day(st,lambda:None,lambda:([],[]),[],False,None,None,None,day,now,Path(td)/'public',None,index_frame=object())
                    gate.assert_called_once()
