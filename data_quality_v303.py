"""Read-only EOD audit; logged errors do not prove delisting or trading suspension."""
from collections import Counter
from pathlib import Path
import re
import csv
import io

REASONS=('PRICE_BASELINE_MISMATCH','NO_OVERLAP_WITH_EXISTING_HISTORY','CHART_INSUFFICIENT_OVERLAP','TARGET_MISSING','EMPTY_STOCKINFO','CHART_LENGTH_MISMATCH')
LABELS={'PRICE_BASELINE_MISMATCH':'Lệch cơ sở giá – đối chiếu điều chỉnh/corporate action', 'NO_OVERLAP_WITH_EXISTING_HISTORY':'Không có đoạn lịch sử trùng – đối chiếu trước khi ghép', 'CHART_INSUFFICIENT_OVERLAP':'Lịch sử trùng không đủ – đối chiếu trước khi ghép', 'TARGET_MISSING':'Thiếu phiên mục tiêu – kiểm tra nguồn/trạng thái giao dịch', 'EMPTY_STOCKINFO':'Nguồn bảng giá rỗng – kiểm tra nguồn và lịch sử', 'CHART_LENGTH_MISMATCH':'Độ dài chuỗi không khớp – kiểm tra nguồn', 'OTHER':'Lỗi chưa phân loại – xem log'}

def failures(meta):
    out={}
    for line in meta.get('failed') or []:
        if not isinstance(line,str): continue
        code,sep,detail=line.partition(':'); code=code.strip().upper()
        if not sep or not re.fullmatch(r'[A-Z0-9]{1,12}',code): continue
        out.setdefault(code,[]).append(detail.strip())
    return {code:{'reason':next((x for x in REASONS if x in ' | '.join(errors)),'OTHER'),'detail':' | '.join(errors)} for code,errors in out.items()}

def audit(raw,meta,asof,root='data'):
    import pandas as pd
    target=pd.Timestamp(asof).normalize()
    logs=failures(meta); matched_meta=str(meta.get('latest_date',''))[:10]==target.date().isoformat()
    master={}; path=Path(root)/'security_master_audit.csv'
    if path.is_file():
        with path.open(encoding='utf-8-sig',newline='') as f:
            for r in csv.DictReader(f):
                if r.get('as_of')==target.date().isoformat():master[r['symbol']]=r
    grouped=raw.groupby('Mã')['Ngày'].agg(['max','size'])
    rows=[]
    for code in sorted(set(grouped.index)|set(logs)):
        g=grouped.loc[code] if code in grouped.index else None
        last=g['max'] if g is not None else None
        rec=logs.get(code,{}); m=master.get(code,{})
        fresh=last is not None and last==target
        rows.append({'Mã':code,'Phiên cuối':last.date().isoformat() if last is not None else '', 'Số nến':int(g['size']) if g is not None else 0,
            'Dữ liệu':'Cùng phiên' if fresh else ('Thiếu lịch sử' if last is None else 'Cũ hơn phiên kho'),
            'Lỗi ghi trong metadata':rec.get('reason',''), 'Chi tiết':rec.get('detail',''),
            'Ngày metadata lỗi':str(meta.get('latest_date','')), 'Sàn theo audit':m.get('exchange','Chưa rõ'),
            'Niêm yết theo audit':m.get('listing_status','Chưa rõ'),'Giao dịch theo audit':m.get('trading_status','Chưa rõ'), 'Nguồn audit':m.get('source',''),
            'Xử lý':LABELS.get(rec.get('reason'),'Kiểm tra phiên thiếu nếu cần' if not fresh else 'Không cần retry theo dữ liệu hiện có')})
    # Retry queue is a review list only. Never force refresh/change price bases.
    retry=[r['Mã'] for r in rows if matched_meta and r['Lỗi ghi trong metadata'] in ('TARGET_MISSING','EMPTY_STOCKINFO','CHART_LENGTH_MISMATCH') and r['Dữ liệu']!='Cùng phiên']
    return {'rows':rows,'counts':dict(Counter(x['reason'] for x in logs.values())), 'retry':retry,
            'metadata_matches':matched_meta,'logged':len(logs),'fresh':int((grouped['max']==target).sum()),'symbols':len(grouped),
            'stale':int((grouped['max']!=target).sum()),'duplicates':int(raw.duplicated(['Mã','Ngày']).sum())}

def render_sidebar(st,raw,meta,asof):
    with st.sidebar.expander('Data Center · kiểm soát EOD / tài chính'):
        if st.checkbox('Mở báo cáo chất lượng EOD',key='min303_quality'):
            report=audit(raw,meta,asof)
            st.caption(f"Kho: {report['symbols']} mã · cùng phiên: {report['fresh']} · cũ hơn: {report['stale']} · dòng trùng: {report['duplicates']}")
            st.caption(f"Metadata liệt kê {report['logged']} mã lỗi (có thể bị giới hạn danh sách); không đồng nghĩa số mã thiếu phiên.")
            if not report['metadata_matches']: st.warning('Ngày metadata và phiên kho khác nhau; danh sách retry không được tạo.')
            st.write(report['counts'])
            output=io.StringIO(); w=csv.DictWriter(output,fieldnames=list(report['rows'][0]) if report['rows'] else ['Mã']); w.writeheader(); w.writerows(report['rows'])
            st.download_button('Tải audit EOD CSV',output.getvalue().encode('utf-8-sig'),'min_eod_audit.csv','text/csv',key='min303_audit_dl')
            st.download_button('Tải mã cần kiểm tra lại',('\n'.join(report['retry'])+'\n').encode(),'min_eod_retry_review.txt','text/plain',key='min303_retry_dl')
            st.caption('Chỉ danh sách kiểm tra; không gọi API, không sửa giá, không bỏ mã khỏi rổ.')
        if st.checkbox('Mở độ phủ dữ liệu tài chính',key='min303_fund'):
            from financial_catalog_v303 import coverage
            import pandas as pd
            rows=coverage(raw['Mã'].unique())
            st.caption(f"{len(rows)} mã hợp lệ · {sum(r['Số nguồn FA']>0 for r in rows)} có chỉ tiêu tài chính · {sum(r['Quý tuyệt đối']>=8 for r in rows)} có ít nhất 8 quý tuyệt đối")
            st.download_button('Tải độ phủ tài chính CSV',pd.DataFrame(rows).to_csv(index=False).encode('utf-8-sig'),'min_financial_coverage.csv','text/csv',key='min303_fund_dl')
