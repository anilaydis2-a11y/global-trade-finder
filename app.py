import datetime, io
from urllib.parse import quote_plus
import pandas as pd
import pycountry
import streamlit as st
from trade import *
st.set_page_config(page_title='Global Trade Finder',page_icon='🌐',layout='wide')
st.title('Global Trade Finder')
st.caption('GTİP bazlı ticaret istihbaratı | Hibrit veri altyapısı')
cs={c.alpha_2:c for c in pycountry.countries if hasattr(c,'numeric')}
tr={'TR':'Türkiye','RO':'Romanya','DE':'Almanya','US':'ABD','CN':'Çin','GB':'Birleşik Krallık','FR':'Fransa','IT':'İtalya'}
keys=sorted(cs,key=lambda k:tr.get(k,cs[k].name))
def label(k): return f'{tr.get(k,cs[k].name)} ({k})'
def secret(k):
    try: return st.secrets.get(k,'')
    except Exception: return ''
with st.sidebar:
    st.header('Sorgu filtreleri')
    hs=st.text_input('GTİP / HS','392490')
    origin=st.selectbox('Çıkış ülkesi',keys,index=keys.index('TR'),format_func=label)
    dest=st.selectbox('Varış ülkesi',keys,index=keys.index('RO'),format_func=label)
    now=datetime.date.today().year
    years=st.slider('Yıl aralığı',2000,now,(now-3,now-1))
    mode=st.radio('Firma verisi',['CSV / Excel yükle','Lisanslı API','Firma verisi yok'])
    upload=st.file_uploader('Lisanslı sevkiyat dosyası',type=['csv','xlsx']) if mode.startswith('CSV') else None
    mirror=st.checkbox('İthalatçı ülkenin ayna verisini de getir',value=True)
    run=st.button('Sorgula',type='primary',use_container_width=True)
    st.caption('API anahtarları sunucuda saklanır. Hassas verileri yalnızca yetkili özel uygulamada kullanın.')
@st.cache_data(ttl=3600,show_spinner=False)
def cached_market(h,o,d,y,f): return market(h,o,d,y,f)
if run:
    try:
        h=hs6(hs)
        if origin==dest: raise ValueError('Ülkeler farklı olmalı.')
        if years[1]-years[0]>4: raise ValueError('Tek sorguda en fazla 5 yıl seçin.')
        ys=list(range(years[0],years[1]+1)); errors=[]; markets={}; df=normalize(pd.DataFrame(columns=COLS))
        with st.spinner('Kaynaklar sorgulanıyor…'):
            for f in (['X','M'] if mirror else ['X']):
                parts=[]
                for year in ys:
                    try:
                        part=cached_market(h,cs[origin].numeric,cs[dest].numeric,(year,),f)
                        if part.empty: errors.append(f'Comtrade {f} / {year}: kayıt dönmedi; sıfır ticaret anlamına gelmez.')
                        parts.append(part)
                    except requests.HTTPError as e:
                        status=e.response.status_code if e.response is not None else 'bilinmiyor'
                        errors.append(f'Comtrade {f} / {year}: HTTP {status} — veri alınamadı.')
                    except Exception as e: errors.append(f'Comtrade {f} / {year}: {type(e).__name__} — veri alınamadı.')
                if parts: markets[f]=pd.concat(parts,ignore_index=True)
            try:
                if upload is not None:
                    raw=pd.read_csv(upload,dtype=str,keep_default_na=False) if upload.name.lower().endswith('.csv') else pd.read_excel(upload,dtype=str,keep_default_na=False)
                    df=filter_shipments(normalize(raw),h,origin,dest,ys)
                elif mode=='Lisanslı API':
                    url,token=secret('SHIPMENT_API_URL'),secret('SHIPMENT_API_TOKEN')
                    if not url or not token: raise ValueError('API ayarları eksik.')
                    df=filter_shipments(licensed_api(url,token,h,origin,dest,ys),h,origin,dest,ys)
            except ValueError as e: errors.append('Firma kaynağı: '+str(e))
            except Exception as e: errors.append('Firma kaynağı: '+type(e).__name__)
        st.session_state.result=(h,origin,dest,ys,markets,df,errors,mode)
    except ValueError as e: st.error(str(e))
if 'result' not in st.session_state:
    st.info('Sol menüden sorgu oluşturun. Firma isimleri yalnızca yüklenen veya lisanslı sevkiyat kaynağından gelir.')
    st.download_button('Boş CSV şablonu',pd.DataFrame(columns=COLS).to_csv(index=False),'shipment_template.csv','text/csv'); st.stop()
h,o,d,ys,markets,df,errors,mode=st.session_state.result
st.subheader(f'{label(o)} → {label(d)} | HS {h} | {min(ys)}–{max(ys)}')
for e in errors: st.warning(e)
st.caption('Uluslararası HS6 kullanılır; ülkeye özgü ek haneler sorguya dahil edilmez. Sonuçlar son çalıştırılan sorguya aittir.')
p=pairs(df); tabs=st.tabs(['Pazar analizi','Firma kayıtları','Rakip / müşteri','İletişim','Excel'])
with tabs[0]:
    for f,m in markets.items():
        st.markdown('**İhracatçı beyanı (X)**' if f=='X' else '**İthalatçı beyanı (M / ayna veri)**')
        if m.empty: st.info('Kayıt dönmedi; sıfır ticaret anlamına gelmez.'); continue
        st.dataframe(m,use_container_width=True,hide_index=True)
        if not m.year.duplicated().any(): st.bar_chart(m.set_index('year')['value_usd'])
    st.caption('X ve M değerleri ayrı raporlanır, toplanmaz. USD/kg birim değeridir; gerçek satış fiyatı değildir. FOB/CIF ve ağırlık tahminleri farklılık yaratabilir.')
with tabs[1]:
    st.warning('Firma kayıtları sağlayıcı / yükleyen beyanıdır; bağımsız doğrulama yapılmaz. Kayıt sayısı fiziksel sevkiyat sayısı olmayabilir.')
    a,b,c=st.columns(3); a.metric('İhracatçı',df.exporter.nunique()); b.metric('İthalatçı',df.importer.nunique()); c.metric('Kayıt',len(df))
    if df.empty: st.info('Firma kaydı bulunamadı veya kaynak bağlı değil. Bu, ticaret olmadığı anlamına gelmez.')
    st.dataframe(df,use_container_width=True,hide_index=True)
with tabs[2]:
    st.dataframe(p,use_container_width=True,hide_index=True)
    if not p.empty:
        rival=st.selectbox('Rakip ihracatçı',sorted(p.exporter.unique())); st.dataframe(p[p.exporter==rival],hide_index=True)
        buyer=st.selectbox('İthalatçı / müşteri',sorted(p.importer.unique())); st.dataframe(p[p.importer==buyer],hide_index=True)
    st.caption('Yalnızca seçilen veri kapsamındaki ilişkiler; şirket adları kesin eşleşme ile gruplanır.')
with tabs[3]:
    contacts=[]
    for role in ['exporter','importer']:
        for _,r in df[[role,role+'_website',role+'_email']].drop_duplicates().iterrows():
            contacts.append({'role':role,'company':r[role],'website':r[role+'_website'],'email':r[role+'_email'],'research':'https://www.google.com/search?q='+quote_plus(str(r[role])+' '+label(o if role=='exporter' else d)+' official website contact')})
    contact=pd.DataFrame(contacts,columns=['role','company','website','email','research'])
    st.dataframe(contact,column_config={'research':st.column_config.LinkColumn('İnternette araştır')},hide_index=True)
    st.caption('Web sitesi ve e-posta yalnızca kaynakta varsa gösterilir. Araştırma bağlantıları doğrulanmış iletişim bilgisi değildir.')
with tabs[4]:
    sheets={'Sorgu':pd.DataFrame([{'hs':h,'origin':o,'destination':d,'years':str(ys),'firm_source':mode,'warnings':' | '.join(errors)}]),'Firma kayıtları':df,'Ticari ilişkiler':p,'İletişim':contact,**{'Pazar '+f:m for f,m in markets.items()}}
    st.download_button('Excel raporunu indir',excel(sheets),'global_trade_report.xlsx','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
