import io, re
import pandas as pd
import requests

BASE='https://comtradeapi.un.org/public/v1/preview/C/A/HS'
COLS=['date','hs','origin','destination','exporter','importer','value_usd','net_kg','exporter_website','exporter_email','importer_website','importer_email','source','record_id']

def hs6(code):
    code=re.sub(r'[.\s]','',str(code))
    if not re.fullmatch(r'\d{6}(?:\d{2}|\d{4}|\d{6})?',code): raise ValueError('GTİP 6, 8, 10 veya 12 haneli olmalı.')
    return code[:6]

def market(hs,origin,dest,years,flow='X'):
    reporter,partner=(origin,dest) if flow=='X' else (dest,origin)
    rows=[]
    for year in years:
        r=requests.get(BASE,params={'reporterCode':int(reporter),'partnerCode':int(partner),'period':str(year),'cmdCode':hs6(hs),'flowCode':flow,'partner2Code':0,'customsCode':'C00','motCode':0,'maxRecords':500},timeout=35)
        r.raise_for_status()
        payload=r.json(); batch=payload.get('data')
        if not isinstance(batch,list): raise ValueError('Comtrade geçerli veri listesi döndürmedi.')
        rows.extend(batch)
    out=pd.DataFrame(rows).reindex(columns=['period','reporterDesc','partnerDesc','cmdCode','cmdDesc','primaryValue','netWgt','isNetWgtEstimated','flowCode'])
    out=out.rename(columns={'period':'year','primaryValue':'value_usd','netWgt':'net_kg'})
    for c in ['value_usd','net_kg']: out[c]=pd.to_numeric(out[c],errors='coerce')
    out['usd_per_kg']=out.value_usd/out.net_kg.where(out.net_kg>0)
    out['source']='UN Comtrade'; return out

def normalize(df):
    required=['date','hs','origin','destination','exporter','importer','source','record_id']
    missing=set(required)-set(df.columns)
    if missing: raise ValueError('Eksik sütunlar: '+', '.join(sorted(missing)))
    df=df.reindex(columns=COLS).copy()
    for c in required: df[c]=df[c].fillna('').astype(str).str.strip()
    df['hs']=df.hs.map(hs6); df['date']=pd.to_datetime(df.date,errors='coerce',utc=True).dt.tz_localize(None)
    for c in ['origin','destination']: df[c]=df[c].str.upper()
    for c in ['value_usd','net_kg']: df[c]=pd.to_numeric(df[c],errors='coerce').where(lambda x:x>=0)
    valid=df.date.notna() & df.origin.str.fullmatch('[A-Z]{2}') & df.destination.str.fullmatch('[A-Z]{2}')
    for c in ['exporter','importer','source','record_id']: valid &= df[c].ne('')
    if not valid.all(): raise ValueError('Bazı kayıtlarda tarih, ülke, firma, kaynak veya kayıt numarası geçersiz.')
    return df.drop_duplicates(['source','record_id']).reset_index(drop=True)

def filter_shipments(df,hs,origin,dest,years):
    return df[(df.hs==hs6(hs)) & (df.origin==origin) & (df.destination==dest) & df.date.dt.year.isin(years)].copy()

def licensed_api(url,token,hs,origin,dest,years):
    # Normalleştirilmiş özel API sözleşmesi; sağlayıcıya özel uyarlayıcı gerekir.
    if not url.startswith('https://'): raise ValueError('API HTTPS olmalı.')
    r=requests.get(url,headers={'Authorization':'Bearer '+token},params={'hs':hs6(hs),'origin':origin,'destination':dest,'start_date':f'{min(years)}-01-01','end_date':f'{max(years)}-12-31'},timeout=40,allow_redirects=False)
    r.raise_for_status(); p=r.json()
    if not isinstance(p.get('records'),list): raise ValueError('API records listesi döndürmeli.')
    if p.get('next') or p.get('has_more'): raise ValueError('API sayfalama tamamlanmamış; adaptörü güncelleyin.')
    return normalize(pd.DataFrame(p['records'],columns=COLS)) if not p['records'] else normalize(pd.DataFrame(p['records']))

def pairs(df):
    if df.empty: return pd.DataFrame(columns=['exporter','importer','records','value_usd','net_kg','usd_per_kg'])
    g=df.groupby(['exporter','importer'],as_index=False).agg(records=('record_id','size'),value_usd=('value_usd',lambda s:s.sum(min_count=1)),net_kg=('net_kg',lambda s:s.sum(min_count=1)))
    # Birim fiyat yalnızca hem değer hem ağırlığı bulunan aynı kayıtlar üzerinden.
    valid=df[df.value_usd.notna() & df.net_kg.gt(0)]
    v=valid.groupby(['exporter','importer']).agg(v=('value_usd','sum'),w=('net_kg','sum')); v['usd_per_kg']=v.v/v.w
    return g.merge(v[['usd_per_kg']],on=['exporter','importer'],how='left').sort_values('records',ascending=False)

def excel(sheets):
    buf=io.BytesIO()
    with pd.ExcelWriter(buf,engine='openpyxl') as writer:
        for name,df in sheets.items():
            safe=df.copy()
            for col in safe.select_dtypes(include=['object','string']).columns:
                safe[col]=safe[col].map(lambda x: "'"+x if isinstance(x,str) and x.startswith(('=','+','-','@','\t','\r')) else x)
            safe.to_excel(writer,sheet_name=name[:31],index=False)
            ws=writer.sheets[name[:31]]; ws.freeze_panes='A2'; ws.auto_filter.ref=ws.dimensions
            for cells in ws.columns:
                ws.column_dimensions[cells[0].column_letter].width=min(48,max(12,max(len(str(c.value or '')) for c in cells)+2))
    return buf.getvalue()
