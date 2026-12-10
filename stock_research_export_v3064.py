"""Reuse branded PNG exporter; explicitly label reported financial evidence."""
from stock_research_dashboard_v3064 import format_pct,excerpts,plain

def build_model(model,manual,metrics,period):
    out=dict(model)
    out['subtitle']='RESEARCH NOTE · '+('Cập nhật '+manual['updated'] if manual.get('updated') else 'Chưa ghi ngày cập nhật')
    out['metrics']=[(label,format_pct(metrics[key])) for key,label in [('revenue_vnd','DT quý YoY'),('parent_profit_vnd','LNST mẹ YoY'),('profit_vnd','LNST hợp nhất YoY')] if metrics.get(key) is not None]
    out['metric_date']=period
    out['sources']=list(model['sources'])+(['Vietcap · theo tệp xuất, chưa đối chiếu BCTC gốc'] if out['metrics'] else [])+['Nhận định theo tác giả MIN Trading']
    # Topic labels preserve author's own text, not invented investment summaries.
    return out

def download_research(st,model,manual,metrics,period):
    from client_presentation_v30553 import download
    download(st,build_model(model,manual,metrics,period),'research')
