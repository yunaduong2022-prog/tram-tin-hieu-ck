"""Display-only native grid convention. Streamlit canvas headers are left aligned.

No global monkey patch, no data/engine writes. Callers can opt in to the same
alignment helper. Explicit widths, formats, pinned columns and hidden columns
are preserved.
"""
from collections.abc import Mapping
import pandas as pd


def native_alignment(frame, existing=None):
    config=dict(existing or {})
    for pos,col in enumerate(frame.columns):
        if not isinstance(col,str):
            continue
        key=col if col in config or pos not in config else pos
        if key in config and config[key] is None:  # hidden column
            continue
        old=config.get(key,{})
        if isinstance(old,str):
            old={'label':old}
        if not isinstance(old,Mapping):
            continue
        config[key]={**old,'alignment':'left'}
    return config


def sector_display(table,signed):
    view=table.copy()
    formats={}
    for c in view:
        if c in signed:
            # Signed columns are measurements. Do not turn numbers into strings.
            view[c]=pd.to_numeric(view[c],errors='raise')
            formats[c]='{:+.2f}'
        elif pd.api.types.is_numeric_dtype(view[c]) and not pd.api.types.is_bool_dtype(view[c]):
            formats[c]='{:,.0f}' if c in {'Số mã','Có nhóm','Không chia','Chờ rà soát','Ứng viên chưa xác minh độc lập'} else '{:,.2f}'
        else:
            # Preserve existing text placeholders without converting typed lists.
            if pd.api.types.is_object_dtype(view[c]) or pd.api.types.is_string_dtype(view[c]):
                view[c]=view[c].where(view[c].notna(),'—').replace('', '—')
    def colors(v):
        if pd.isna(v):return 'color: #8b95a5'
        if v>0:return 'color: #29a87d; font-weight:600'
        if v<0:return 'color: #d95b68; font-weight:600'
        return ''
    styler=view.style.format(formats,na_rep='—')
    subset=[c for c in view if c in signed]
    if subset:
        if hasattr(styler,'map'):styler=styler.map(colors,subset=subset)
        else:styler=styler.applymap(colors,subset=subset)
    return styler
