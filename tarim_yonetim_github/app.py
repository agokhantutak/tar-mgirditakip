import streamlit as st
import sqlite3, os
from pathlib import Path
from datetime import date
import pandas as pd

APP_DIR = Path(__file__).resolve().parent
DB_PATH = Path(os.getenv('TARIM_DB_PATH', str(APP_DIR / 'tarim_yonetim_v2.db')))
AREA_M2_PER_DONUM = 2500.0  # Kullanıcının Excel'indeki özel kabul: 1 dönüm = 2.500 m²
st.set_page_config(page_title='Tarım Yönetim V2.1', page_icon='🌾', layout='wide', initial_sidebar_state='expanded')

CATEGORIES = ['Kira','Tohum','Gübre','Bitki besleme','Bitki koruma','Sulama / su','Yakıt','İşçilik','Toprak işleme','Ekim','Hasat','Nakliye','Pazarlama / komisyon','Finansman faizi','Bakım-onarım','Yatırım / ekipman','Vergi / harç','Diğer']
ACTIVITIES = ['Toprak işleme','Ekim','Gübreleme','İlaçlama','Sulama','Ara sürüm / çapalama','Hasat','Taşıma','Toprak / bitki gözlemi','Diğer']

@st.cache_resource
def connect():
    con = sqlite3.connect(DB_PATH, check_same_thread=False)
    con.row_factory = sqlite3.Row
    con.execute('PRAGMA foreign_keys = ON')
    con.executescript('''
    CREATE TABLE IF NOT EXISTS fields(
      id INTEGER PRIMARY KEY, code TEXT UNIQUE NOT NULL, name TEXT NOT NULL, location TEXT DEFAULT '',
      area_donum REAL NOT NULL CHECK(area_donum>0), crop TEXT NOT NULL, season INTEGER NOT NULL,
      ownership TEXT DEFAULT 'Belirtilmedi', soil TEXT DEFAULT '', irrigation TEXT DEFAULT '', notes TEXT DEFAULT '', created_at TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS transactions(
      id INTEGER PRIMARY KEY, tx_date TEXT NOT NULL, field_id INTEGER, kind TEXT NOT NULL CHECK(kind IN ('Gider','Gelir','Yatırım','Destek')),
      category TEXT NOT NULL, description TEXT NOT NULL, amount REAL NOT NULL CHECK(amount>=0), quantity REAL, unit TEXT,
      counterparty TEXT DEFAULT '', due_date TEXT, payment_type TEXT NOT NULL DEFAULT 'Belirtilmedi', document_no TEXT DEFAULT '', notes TEXT DEFAULT '', created_at TEXT NOT NULL,
      FOREIGN KEY(field_id) REFERENCES fields(id));
    CREATE TABLE IF NOT EXISTS payments(
      id INTEGER PRIMARY KEY, tx_id INTEGER NOT NULL, payment_date TEXT NOT NULL, amount REAL NOT NULL CHECK(amount>0), method TEXT DEFAULT '', reference TEXT DEFAULT '', notes TEXT DEFAULT '',
      FOREIGN KEY(tx_id) REFERENCES transactions(id) ON DELETE CASCADE);
    CREATE TABLE IF NOT EXISTS activities(
      id INTEGER PRIMARY KEY, field_id INTEGER NOT NULL, activity_date TEXT NOT NULL, activity_type TEXT NOT NULL,
      product TEXT DEFAULT '', dose REAL, dose_unit TEXT DEFAULT '', water_m3 REAL, fuel_l REAL, labor_hours REAL, machine_hours REAL, irrigation_hours REAL DEFAULT 0,
      weather TEXT DEFAULT '', observation TEXT DEFAULT '', cost_tx_id INTEGER, created_at TEXT NOT NULL,
      FOREIGN KEY(field_id) REFERENCES fields(id), FOREIGN KEY(cost_tx_id) REFERENCES transactions(id));
    CREATE TABLE IF NOT EXISTS harvests(
      id INTEGER PRIMARY KEY, field_id INTEGER NOT NULL, harvest_date TEXT NOT NULL, gross_kg REAL NOT NULL CHECK(gross_kg>=0),
      net_kg REAL NOT NULL CHECK(net_kg>=0), moisture_pct REAL, quality TEXT DEFAULT '', storage_kg REAL DEFAULT 0,
      notes TEXT DEFAULT '', created_at TEXT NOT NULL, FOREIGN KEY(field_id) REFERENCES fields(id));
    CREATE TABLE IF NOT EXISTS sales(
      id INTEGER PRIMARY KEY, field_id INTEGER NOT NULL, sale_date TEXT NOT NULL, quantity_kg REAL NOT NULL CHECK(quantity_kg>0),
      price_tl_kg REAL NOT NULL CHECK(price_tl_kg>=0), deductions_tl REAL DEFAULT 0, buyer TEXT DEFAULT '', document_no TEXT DEFAULT '',
      due_date TEXT, notes TEXT DEFAULT '', created_at TEXT NOT NULL, FOREIGN KEY(field_id) REFERENCES fields(id));
    CREATE TABLE IF NOT EXISTS collections(
      id INTEGER PRIMARY KEY, sale_id INTEGER NOT NULL, collection_date TEXT NOT NULL, amount REAL NOT NULL CHECK(amount>0), method TEXT DEFAULT '', notes TEXT DEFAULT '',
      FOREIGN KEY(sale_id) REFERENCES sales(id) ON DELETE CASCADE);
    CREATE TABLE IF NOT EXISTS assets(
      id INTEGER PRIMARY KEY, asset_date TEXT NOT NULL, name TEXT NOT NULL, category TEXT NOT NULL, purchase_cost REAL NOT NULL CHECK(purchase_cost>=0),
      useful_life_years REAL, field_id INTEGER, notes TEXT DEFAULT '', FOREIGN KEY(field_id) REFERENCES fields(id));
    CREATE TABLE IF NOT EXISTS audit_log(
      id INTEGER PRIMARY KEY, event_time TEXT NOT NULL, table_name TEXT NOT NULL, record_id INTEGER, action TEXT NOT NULL, summary TEXT NOT NULL);
    ''')
    # Şema yükseltmeleri: mevcut kullanıcı verisini silmeden yeni alanlar ekle.
    tx_cols = {row[1] for row in con.execute('PRAGMA table_info(transactions)').fetchall()}
    if 'payment_type' not in tx_cols:
        con.execute("ALTER TABLE transactions ADD COLUMN payment_type TEXT NOT NULL DEFAULT 'Belirtilmedi'")
    act_cols = {row[1] for row in con.execute('PRAGMA table_info(activities)').fetchall()}
    if 'irrigation_hours' not in act_cols:
        con.execute('ALTER TABLE activities ADD COLUMN irrigation_hours REAL DEFAULT 0')
    con.commit()
    return con

con = connect()
def log(table, rid, action, summary):
    con.execute('INSERT INTO audit_log(event_time,table_name,record_id,action,summary) VALUES(?,?,?,?,?)', (pd.Timestamp.now().isoformat(timespec='seconds'),table,rid,action,summary)); con.commit()
def df(sql, params=()): return pd.read_sql_query(sql, con, params=params)
def fields_df(): return df('SELECT * FROM fields ORDER BY season DESC, name')
def field_label(r): return f"{r['code']} · {r['name']} · {r['crop']} · {r['season']} ({r['area_donum']:g} dönüm)"
def field_map():
    f=fields_df(); return {field_label(r): int(r['id']) for _,r in f.iterrows()}
def tl(v): return f"₺{v:,.2f}".replace(',', 'X').replace('.', ',').replace('X','.')
def area_text(d): return f'{d:g} dönüm · {d*AREA_M2_PER_DONUM:,.0f} m²'.replace(',', '.')

st.markdown('''<style>
section[data-testid="stSidebar"] div[role="radiogroup"] label {border:1px solid rgba(128,128,128,.35); border-radius:10px; padding:9px 12px; margin:4px 0; background:rgba(128,128,128,.06); transition:all .15s ease;}
section[data-testid="stSidebar"] div[role="radiogroup"] label:hover {border-color:#2e8b57; background:rgba(46,139,87,.12);}
section[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) {border:1px solid #2e8b57; background:rgba(46,139,87,.18); font-weight:600;}
[data-testid="stMetric"] {border:1px solid rgba(128,128,128,.22); padding:12px 14px; border-radius:12px; background:rgba(128,128,128,.045);}
</style>''', unsafe_allow_html=True)
st.title('🌾 Tarım Yönetim V2.1')
st.caption('Tarla, faaliyet, maliyet, borç, hasat, stok, satış ve tahsilatı tek sistemde takip et. Alan dönüşümü: 1 dönüm = 2.500 m² (bu dosyaya özgü kabul).')
with st.sidebar:
    st.header('Tarım Yönetim V2.1')
    page=st.radio('Ana panel' ,['Özet Panel','Tarla / Sezon','Gider-Gelir ve Ödeme','Tarla Faaliyeti','Hasat ve Stok','Satış ve Tahsilat','Varlıklar','2026 Excel Denetimi','Veri Kalitesi','Dışa Aktarma / Yedek'])
    st.divider(); st.caption('Bu uygulama kayıt ve yönetim aracıdır; resmî muhasebe veya vergi beyanı yerine geçmez.')

if page=='Özet Panel':
    st.subheader('İşletme görünümü')
    f=fields_df()
    if f.empty: st.info('Başlangıç için Tarla / Sezon bölümünden tarla ekle.')
    else:
        years=sorted(f.season.unique(), reverse=True); year=st.selectbox('Üretim yılı', years)
        fy=f[f.season==year]; ids=tuple(int(x) for x in fy.id)
        marks=','.join('?'*len(ids))
        tx=df(f'SELECT * FROM transactions WHERE field_id IN ({marks}) OR field_id IS NULL',ids) if ids else pd.DataFrame()
        p=df(f'''SELECT p.amount FROM payments p JOIN transactions t ON p.tx_id=t.id WHERE t.field_id IN ({marks}) OR t.field_id IS NULL''',ids) if ids else pd.DataFrame()
        hv=df(f'SELECT * FROM harvests WHERE field_id IN ({marks})',ids) if ids else pd.DataFrame()
        sales=df(f'SELECT * FROM sales WHERE field_id IN ({marks})',ids) if ids else pd.DataFrame()
        collections=df(f'''SELECT c.amount FROM collections c JOIN sales s ON c.sale_id=s.id WHERE s.field_id IN ({marks})''',ids) if ids else pd.DataFrame()
        area=fy.area_donum.sum(); costs=tx.loc[tx.kind.eq('Gider'),'amount'].sum() if not tx.empty else 0
        investments=tx.loc[tx.kind.eq('Yatırım'),'amount'].sum() if not tx.empty else 0
        revenue= (sales.quantity_kg*sales.price_tl_kg-sales.deductions_tl).sum() if not sales.empty else 0
        paid=p.amount.sum() if not p.empty else 0; collected=collections.amount.sum() if not collections.empty else 0
        harvest=hv.net_kg.sum() if not hv.empty else 0; debt=max(0,tx.loc[tx.kind.isin(['Gider','Yatırım']),'amount'].sum()-paid) if not tx.empty else 0
        activities=df(f'SELECT a.* FROM activities a JOIN fields f ON f.id=a.field_id WHERE f.season=?', (int(year),))
        total_labor=float(activities.labor_hours.fillna(0).sum()) if not activities.empty else 0.0
        total_machine=float(activities.machine_hours.fillna(0).sum()) if not activities.empty else 0.0
        total_work=total_labor+total_machine
        total_fuel=float(activities.fuel_l.fillna(0).sum()) if not activities.empty else 0.0
        total_irrigation=float(activities.irrigation_hours.fillna(0).sum()) if not activities.empty else 0.0
        profit=revenue-costs
        c1,c2,c3,c4=st.columns(4); c1.metric('Alan',area_text(area)); c2.metric('Kayıtlı üretim gideri',tl(costs)); c3.metric('Satış net tutarı',tl(revenue)); c4.metric('Kayıtlı hasat',f'{harvest:,.0f} kg'.replace(',','.'))
        c1,c2,c3,c4=st.columns(4); c1.metric('Toplam kâr (basit)',tl(profit),help='Kayıtlı net satış tutarı eksi kayıtlı üretim giderleri. Yatırım, finansman, vergiler ve eksik kayıtlar nedeniyle kesin muhasebe kârı değildir.'); c2.metric('Toplam çalışma saati',f'{total_work:,.1f} saat'.replace(',','.')); c3.metric('Toplam yakıt tüketimi',f'{total_fuel:,.1f} L'.replace(',','.')); c4.metric('Toplam sulama saati',f'{total_irrigation:,.1f} saat'.replace(',','.'))
        st.caption(f'Çalışma saati hesabı: işçilik {total_labor:,.1f} saat + makine {total_machine:,.1f} saat. Aynı zaman aralığı iki kayıtta da yer alıyorsa toplam şişebilir. Sulama saati yalnızca yeni girilen sulama süresi kayıtlarından hesaplanır.'.replace(',','.'))
        st.metric('Ayrı kaydedilen yatırım tutarı',tl(investments))
        c1,c2,c3,c4=st.columns(4); c1.metric('Kaydedilen ödemeler',tl(paid)); c2.metric('Gider kayıtlarına göre kalan',tl(debt)); c3.metric('Satışlardan tahsilat',tl(collected)); c4.metric('Satış alacağı (yaklaşık)',tl(max(0,revenue-collected)))
        # Vade/Cari borç listesi: bakiye, vade tarihi ve karşı taraf ayrı gösterilir.
        open_debts=df('''SELECT t.id,t.tx_date,t.due_date,t.payment_type,t.counterparty,t.description,t.amount,COALESCE(p.paid,0) paid, t.amount-COALESCE(p.paid,0) balance
          FROM transactions t LEFT JOIN (SELECT tx_id,SUM(amount) paid FROM payments GROUP BY tx_id) p ON p.tx_id=t.id
          WHERE (t.field_id IN ('''+marks+''') OR t.field_id IS NULL) AND t.kind IN ('Gider','Yatırım') AND t.payment_type IN ('Vade','Cari') AND t.amount-COALESCE(p.paid,0)>0.009
          ORDER BY t.due_date ASC''',ids) if ids else pd.DataFrame()
        st.subheader('Vadeli / cari borçlar')
        if open_debts.empty:
            st.success('Bu üretim yılı için açık Vade/Cari borç kaydı bulunmuyor. Eski kayıtların ödeme türü belirtilmemişse onları ayrıca kontrol et.')
        else:
            st.metric('Toplam vadeli / cari borç bakiyesi',tl(open_debts.balance.sum()))
            today=date.today().isoformat()
            open_debts['Durum']=open_debts.due_date.apply(lambda x:'Vadesi geçmiş' if x and x<today else ('Bugün' if x==today else 'Vadesi gelmemiş'))
            st.dataframe(open_debts[['due_date','counterparty','description','amount','paid','balance','Durum']].rename(columns={'due_date':'Vade tarihi','counterparty':'Kime','description':'Açıklama','amount':'İşlem tutarı (TL)','paid':'Ödenen (TL)','balance':'Kalan borç (TL)'}),use_container_width=True,hide_index=True)
        st.warning('Bu özet yalnızca sisteme girilmiş kayıtları toplar. Kayıt eksikliği varsa tutarlar gerçek kâr veya kesin borç bakiyesi değildir.')
        st.subheader('Tarla / ürün performansı')
        rows=[]
        for _,r in fy.iterrows():
            cost=df("SELECT COALESCE(SUM(amount),0) v FROM transactions WHERE field_id=? AND kind='Gider'",(int(r.id),)).iloc[0,0]
            invest=df("SELECT COALESCE(SUM(amount),0) v FROM transactions WHERE field_id=? AND kind='Yatırım'",(int(r.id),)).iloc[0,0]
            rev=df('SELECT COALESCE(SUM(quantity_kg*price_tl_kg-deductions_tl),0) v FROM sales WHERE field_id=?',(int(r.id),)).iloc[0,0]
            qty=df('SELECT COALESCE(SUM(net_kg),0) v FROM harvests WHERE field_id=?',(int(r.id),)).iloc[0,0]
            rows.append({'Tarla':r['name'],'Ürün':r['crop'],'Alan (dönüm)':r['area_donum'],'Alan (m²)':r['area_donum']*AREA_M2_PER_DONUM,'Üretim gideri (TL)':cost,'Yatırım (TL)':invest,'Hasat (kg)':qty,'Satış neti (TL)':rev,'Basit fark (TL)':rev-cost,'Verim (kg/dönüm)':qty/r['area_donum'] if r['area_donum'] else 0})
        st.dataframe(pd.DataFrame(rows),use_container_width=True,hide_index=True)

elif page=='Tarla / Sezon':
    st.subheader('Tarla / sezon kartı')
    with st.form('field_form',clear_on_submit=True):
        a,b,c=st.columns(3); code=a.text_input('Benzersiz tarla kodu',placeholder='CUM-001'); name=b.text_input('Tarla / mevki adı'); loc=c.text_input('Konum / ada-parsel')
        d,e,fcol=st.columns(3); area=d.number_input('Alan (bu dosyada dönüm)',min_value=0.01,value=1.0,step=0.5); season=e.number_input('Üretim yılı',min_value=2000,max_value=2100,value=date.today().year); crop=fcol.text_input('Ürün',placeholder='Mısır')
        g,h,i=st.columns(3); ownership=g.selectbox('Mülkiyet', ['Kendi','Kiralanmış','Ortak / yarıcılık','Belirtilmedi']); soil=h.text_input('Toprak yapısı'); irrigation=i.selectbox('Sulama', ['Damlama','Yağmurlama','Salma','Kuru tarım','Diğer / belirtilmedi'])
        notes=st.text_area('Notlar'); st.info(f'Girilen alanın karşılığı: {area*AREA_M2_PER_DONUM:,.0f} m²'.replace(',','.'))
        ok=st.form_submit_button('Tarlayı kaydet')
        if ok:
            if not code.strip() or not name.strip() or not crop.strip(): st.error('Tarla kodu, adı ve ürün zorunlu.')
            else:
                try:
                    cur=con.execute('INSERT INTO fields(code,name,location,area_donum,crop,season,ownership,soil,irrigation,notes,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?)',(code.strip().upper(),name.strip(),loc.strip(),area,crop.strip(),int(season),ownership,soil.strip(),irrigation,notes.strip(),pd.Timestamp.now().isoformat(timespec='seconds'))); con.commit(); log('fields',cur.lastrowid,'CREATE',f'{code} {name}'); st.success('Tarla kaydedildi.')
                except sqlite3.IntegrityError: st.error('Bu tarla kodu zaten kullanılıyor veya alan değeri geçersiz.')
    f=fields_df()
    if not f.empty:
        view=f.copy(); view['alan_m2']=(view.area_donum*AREA_M2_PER_DONUM).round(0).astype(int); st.dataframe(view,use_container_width=True,hide_index=True)
        with st.expander('Tarla kartını sil (ilişkili kayıt varsa engellenir)'):
            del_id=st.selectbox('Tarla',f.id.tolist(),format_func=lambda x: next((field_label(r) for _,r in f.iterrows() if int(r.id)==x),str(x)))
            if st.button('Seçili tarlayı sil',type='secondary'):
                try: con.execute('DELETE FROM fields WHERE id=?',(del_id,)); con.commit(); log('fields',del_id,'DELETE','Tarla kartı silindi'); st.success('Silindi.')
                except sqlite3.IntegrityError: st.error('Bu tarlaya bağlı faaliyet/gider/hasat/satış kayıtları var. Önce ilişkili kayıtları arşivleyin; otomatik silme yapılmadı.')

elif page=='Gider-Gelir ve Ödeme':
    st.subheader('İşlem kaydı — borç doğuran işlem ile ödeme ayrı')
    fmap=field_map(); opts=['İşletme geneli / tarla seçilmedi']+list(fmap.keys())
    with st.form('tx_form',clear_on_submit=True):
        a,b,c=st.columns(3); dt=a.date_input('İşlem tarihi',value=date.today()); kind=b.selectbox('İşlem türü',['Gider','Gelir','Yatırım','Destek']); category=c.selectbox('Kategori',CATEGORIES)
        d,e,fcol=st.columns(3); flabel=d.selectbox('Tarla / sezon',opts); desc=e.text_input('Açıklama'); amount=fcol.number_input('Toplam tutar (TL)',min_value=0.0,step=100.0)
        g,h,i=st.columns(3); qty=g.number_input('Miktar (varsa)',min_value=0.0,step=1.0); unit=h.selectbox('Birim',['Belirtilmedi','kg','ton','litre','adet','saat','dönüm','sefer','m³']); payment_type=i.selectbox('Ödeme şekli',['Peşin','Vade','Cari'])
        if payment_type in ['Vade','Cari']:
            due=st.date_input('Vade tarihi',value=date.today())
        else:
            due=None
        j,k=st.columns(2); party=j.text_input('Tedarikçi / alıcı (borç kimin?)'); doc=k.text_input('Fatura / fiş / belge no'); notes=st.text_area('Not')
        paid_now=st.number_input('Bu işlem için bugün yapılan ödeme (TL)',min_value=0.0,step=100.0)
        method=st.selectbox('Ödeme yöntemi',['Belirtilmedi','Nakit','Banka','Kredi kartı','Mahsup','Diğer']); ref=st.text_input('Ödeme dekont / referans no')
        ok=st.form_submit_button('İşlemi kaydet')
        if ok:
            if not desc.strip(): st.error('Açıklama zorunlu.')
            elif paid_now>amount: st.error('İlk ödeme toplam işlem tutarını aşamaz.')
            elif amount<=0: st.error('Tutar sıfırdan büyük olmalı; ücretsiz/uygulanmayan işlem için ayrı faaliyet kaydı kullan.')
            else:
                fid=fmap.get(flabel); cur=con.execute('INSERT INTO transactions(tx_date,field_id,kind,category,description,amount,quantity,unit,counterparty,due_date,payment_type,document_no,notes,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(dt.isoformat(),fid,kind,category,desc.strip(),amount,qty,unit,party.strip(),due.isoformat() if due else None,payment_type,doc.strip(),notes.strip(),pd.Timestamp.now().isoformat(timespec='seconds'))); tid=cur.lastrowid
                if paid_now>0: con.execute('INSERT INTO payments(tx_id,payment_date,amount,method,reference,notes) VALUES(?,?,?,?,?,?)',(tid,dt.isoformat(),paid_now,method,ref.strip(),''))
                con.commit(); log('transactions',tid,'CREATE',f'{kind}: {desc} {amount} TL'); st.success(f'İşlem kaydedildi. Kalan bakiye: {tl(amount-paid_now)}')
    st.markdown('#### Açık bakiyeler ve kayıtlar')
    tx=df('''SELECT t.id,t.tx_date,t.kind,t.category,t.description,t.amount,COALESCE(p.paid,0) paid,t.amount-COALESCE(p.paid,0) balance,t.payment_type,t.due_date,t.counterparty,f.name field_name
      FROM transactions t LEFT JOIN fields f ON f.id=t.field_id LEFT JOIN (SELECT tx_id,SUM(amount) paid FROM payments GROUP BY tx_id) p ON p.tx_id=t.id ORDER BY t.tx_date DESC''')
    if not tx.empty:
        st.dataframe(tx,use_container_width=True,hide_index=True)
        with st.expander('Bir işleme ek ödeme gir'):
            tid=st.selectbox('İşlem ID',tx.id.tolist()); remaining=float(tx.loc[tx.id==tid,'balance'].iloc[0]); st.write('Kalan bakiye:',tl(remaining))
            with st.form('payment_form'):
                pdate=st.date_input('Ödeme tarihi',value=date.today()); pamount=st.number_input('Ödeme tutarı (TL)',min_value=0.01,step=100.0); pmeth=st.selectbox('Yöntem',['Nakit','Banka','Kredi kartı','Mahsup','Diğer']); pref=st.text_input('Dekont no'); pok=st.form_submit_button('Ödemeyi ekle')
                if pok:
                    if pamount>remaining: st.error('Ödeme kalan bakiyeyi aşıyor. Fazla ödeme/avans ayrı işlem olarak kaydedilmeli.')
                    else: con.execute('INSERT INTO payments(tx_id,payment_date,amount,method,reference) VALUES(?,?,?,?,?)',(tid,pdate.isoformat(),pamount,pmeth,pref.strip())); con.commit(); log('payments',tid,'CREATE',f'{pamount} TL ödeme'); st.success('Ödeme eklendi.')

elif page=='Tarla Faaliyeti':
    st.subheader('Günlük tarımsal faaliyet kaydı')
    fmap=field_map()
    if not fmap: st.info('Önce tarla ekleyin.')
    else:
        with st.form('activity_form',clear_on_submit=True):
            a,b,c=st.columns(3); flabel=a.selectbox('Tarla / sezon',list(fmap.keys())); dt=b.date_input('Faaliyet tarihi',value=date.today()); typ=c.selectbox('Faaliyet',ACTIVITIES)
            d,e,fcol=st.columns(3); product=d.text_input('Ürün / kullanılan girdi'); dose=e.number_input('Doz / miktar',min_value=0.0,step=0.1); unit=fcol.selectbox('Doz birimi',['','kg/da','L/da','kg','L','adet','m³'])
            g,h,i=st.columns(3); water=g.number_input('Su (m³)',min_value=0.0,step=1.0); fuel=h.number_input('Yakıt (L)',min_value=0.0,step=1.0); labor=i.number_input('İşçilik (saat)',min_value=0.0,step=0.5)
            j,k=st.columns(2); machine=j.number_input('Makine çalışma süresi (saat)',min_value=0.0,step=0.5); irrigation=k.number_input('Sulama süresi (saat)',min_value=0.0,step=0.5); weather=st.text_input('Hava / toprak koşulu'); observation=st.text_area('Gözlem / sonuç')
            ok=st.form_submit_button('Faaliyeti kaydet')
            if ok:
                cur=con.execute('INSERT INTO activities(field_id,activity_date,activity_type,product,dose,dose_unit,water_m3,fuel_l,labor_hours,machine_hours,irrigation_hours,weather,observation,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(fmap[flabel],dt.isoformat(),typ,product.strip(),dose,unit,water,fuel,labor,machine,irrigation,weather.strip(),observation.strip(),pd.Timestamp.now().isoformat(timespec='seconds'))); con.commit(); log('activities',cur.lastrowid,'CREATE',f'{typ} {flabel}'); st.success('Faaliyet kaydedildi.')
    act=df('SELECT a.*,f.name field_name,f.crop,f.season FROM activities a JOIN fields f ON f.id=a.field_id ORDER BY activity_date DESC')
    st.dataframe(act,use_container_width=True,hide_index=True)

elif page=='Hasat ve Stok':
    st.subheader('Hasat / stok kaydı')
    fmap=field_map()
    if not fmap: st.info('Önce tarla ekleyin.')
    else:
        with st.form('harvest_form',clear_on_submit=True):
            a,b,c=st.columns(3); flabel=a.selectbox('Tarla / sezon',list(fmap.keys())); dt=b.date_input('Hasat tarihi',value=date.today()); gross=c.number_input('Brüt hasat (kg)',min_value=0.0,step=100.0)
            d,e,fcol=st.columns(3); net=d.number_input('Net ürün (kg)',min_value=0.0,step=100.0); moisture=e.number_input('Nem (%)',min_value=0.0,max_value=100.0,step=0.5); quality=fcol.text_input('Kalite / sınıf')
            stock=st.number_input('Depoya giren miktar (kg)',min_value=0.0,step=100.0); notes=st.text_area('Tartım fişi, fire, randıman ve notlar'); ok=st.form_submit_button('Hasadı kaydet')
            if ok:
                if net>gross: st.error('Net ürün brüt hasattan fazla olamaz.')
                elif stock>net: st.error('Depoya giren miktar net üründen fazla olamaz.')
                else: cur=con.execute('INSERT INTO harvests(field_id,harvest_date,gross_kg,net_kg,moisture_pct,quality,storage_kg,notes,created_at) VALUES(?,?,?,?,?,?,?,?,?)',(fmap[flabel],dt.isoformat(),gross,net,moisture,quality.strip(),stock,notes.strip(),pd.Timestamp.now().isoformat(timespec='seconds'))); con.commit(); log('harvests',cur.lastrowid,'CREATE',f'Hasat {net} kg'); st.success('Hasat kaydedildi.')
    hv=df('SELECT h.*,f.name field_name,f.crop,f.season FROM harvests h JOIN fields f ON f.id=h.field_id ORDER BY harvest_date DESC'); st.dataframe(hv,use_container_width=True,hide_index=True)

elif page=='Satış ve Tahsilat':
    st.subheader('Satış partisi ve tahsilat')
    fmap=field_map()
    if not fmap: st.info('Önce tarla ekleyin.')
    else:
        with st.form('sale_form',clear_on_submit=True):
            a,b,c=st.columns(3); flabel=a.selectbox('Tarla / sezon',list(fmap.keys())); dt=b.date_input('Satış tarihi',value=date.today()); qty=c.number_input('Satılan miktar (kg)',min_value=0.01,step=100.0)
            d,e,fcol=st.columns(3); price=d.number_input('Fiyat (TL/kg)',min_value=0.0,step=0.1); deductions=e.number_input('Kesinti / komisyon (TL)',min_value=0.0,step=10.0); buyer=fcol.text_input('Alıcı')
            g,h=st.columns(2); due=g.date_input('Vade tarihi',value=date.today()); doc=h.text_input('Fatura / kantar no'); notes=st.text_area('Not'); ok=st.form_submit_button('Satışı kaydet')
            if ok:
                cur=con.execute('INSERT INTO sales(field_id,sale_date,quantity_kg,price_tl_kg,deductions_tl,buyer,document_no,due_date,notes,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)',(fmap[flabel],dt.isoformat(),qty,price,deductions,buyer.strip(),doc.strip(),due.isoformat(),notes.strip(),pd.Timestamp.now().isoformat(timespec='seconds'))); con.commit(); log('sales',cur.lastrowid,'CREATE',f'Satış {qty} kg x {price}'); st.success('Satış kaydedildi. Tahsilatı aşağıdaki bölümden ayrıca ekleyin.')
    sales=df('''SELECT s.*,f.name field_name, s.quantity_kg*s.price_tl_kg-s.deductions_tl net_amount,COALESCE(c.collected,0) collected,
        (s.quantity_kg*s.price_tl_kg-s.deductions_tl)-COALESCE(c.collected,0) receivable FROM sales s JOIN fields f ON f.id=s.field_id
        LEFT JOIN (SELECT sale_id,SUM(amount) collected FROM collections GROUP BY sale_id) c ON c.sale_id=s.id ORDER BY sale_date DESC''')
    st.dataframe(sales,use_container_width=True,hide_index=True)
    if not sales.empty:
        with st.expander('Satışa tahsilat ekle'):
            sid=st.selectbox('Satış ID',sales.id.tolist()); remaining=float(sales.loc[sales.id==sid,'receivable'].iloc[0]); st.write('Kalan alacak:',tl(remaining))
            with st.form('collection_form'):
                cd=st.date_input('Tahsilat tarihi',value=date.today()); ca=st.number_input('Tahsil edilen tutar (TL)',min_value=0.01,step=100.0); cm=st.selectbox('Yöntem',['Banka','Nakit','Mahsup','Diğer']); cn=st.text_input('Dekont / not'); ok=st.form_submit_button('Tahsilatı kaydet')
                if ok:
                    if ca>remaining: st.error('Tahsilat kalan alacağı aşıyor; avans ayrı kaydedilmeli.')
                    else: con.execute('INSERT INTO collections(sale_id,collection_date,amount,method,notes) VALUES(?,?,?,?,?)',(sid,cd.isoformat(),ca,cm,cn.strip())); con.commit(); log('collections',sid,'CREATE',f'{ca} TL tahsilat'); st.success('Tahsilat kaydedildi.')

elif page=='Varlıklar':
    st.subheader('Makine, ekipman ve yatırım varlıkları')
    fmap=field_map(); opts=['İşletme geneli']+list(fmap.keys())
    with st.form('asset_form',clear_on_submit=True):
        a,b,c=st.columns(3); dt=a.date_input('Alım tarihi',value=date.today()); name=b.text_input('Varlık adı'); category=c.selectbox('Kategori',['Sulama sistemi','Traktör / makine','Depo / yapı','Arazi iyileştirme','Diğer'])
        d,e,fcol=st.columns(3); cost=d.number_input('Alış maliyeti (TL)',min_value=0.0,step=1000.0); life=e.number_input('Tahmini ekonomik ömür (yıl)',min_value=0.0,value=5.0,step=1.0); flabel=fcol.selectbox('İlişkili tarla',opts)
        notes=st.text_area('Belge / not'); ok=st.form_submit_button('Varlığı kaydet')
        if ok:
            if not name.strip(): st.error('Varlık adı zorunlu.')
            else: cur=con.execute('INSERT INTO assets(asset_date,name,category,purchase_cost,useful_life_years,field_id,notes) VALUES(?,?,?,?,?,?,?)',(dt.isoformat(),name.strip(),category,cost,life,fmap.get(flabel),notes.strip())); con.commit(); log('assets',cur.lastrowid,'CREATE',name); st.success('Varlık kaydedildi.')
    assets=df('SELECT a.*,f.name field_name FROM assets a LEFT JOIN fields f ON f.id=a.field_id ORDER BY asset_date DESC'); st.dataframe(assets,use_container_width=True,hide_index=True)
    if not assets.empty:
        assets['yıllık_doğrusal_amortisman']=assets.apply(lambda r:r.purchase_cost/r.useful_life_years if r.useful_life_years and r.useful_life_years>0 else None,axis=1); st.caption('Amortisman tahmini yönetim amaçlıdır; vergi amortismanı hesabı değildir.'); st.dataframe(assets[['name','purchase_cost','useful_life_years','yıllık_doğrusal_amortisman']],use_container_width=True,hide_index=True)

elif page=='2026 Excel Denetimi':
    st.subheader('2026 Excel dosyası denetim planı ve bulgular')
    st.markdown('Bu modül, orijinal dosyayı otomatik değiştirmez. Denetim bulgularını çözümleyip doğrulanmış değerleri yeni sisteme aktarmak gerekir.')
    st.markdown('**Önceden belirlenen somut bulgular:**')
    findings=[
      ('Özet sayfası','G13 formülü =SUM(G5:G10); 7. tarla olan Bağlar çerezlik (satır 11) toplam maliyete dahil değil.'),
      ('Özet / kabak','Çakıllık kabak: özet maliyet 11 × 41.900 = 460.900 TL; detay sayfasında toplam 457.180 TL. Fark 3.720 TL.'),
      ('Özet / mısır','Çakıllık mısır: özet maliyet 13 × 29.000 = 377.000 TL; detay sayfasında 372.300 TL. Fark 4.700 TL.'),
      ('Özet / fiyat','Çakıllık kabakta özet 151,30 TL/kg, detayda 155 TL/kg; 3.300 kg için 12.210 TL hasılat farkı.'),
      ('Özet / fiyat','Çakıllık mısırda özet 15,50 TL/kg, detayda 15 TL/kg; 60.000 kg için 30.000 TL hasılat farkı.'),
      ('Genel özet formül kapsamı','G13 yalnızca G5:G10 aralığını alıyor; 7. tarla olan Bağlar çerezlik satır 11 toplam dışında kalıyor. Diğer toplam formüllerinin kapsamı da tutarlılık açısından denetlenmeli.'),
      ('Veri standardı','Ödeme sütunlarında EVET/HAYIR, sayısal tutar ve boş değer birlikte kullanılmış. Bunlar tek bir ödeme tutarı olarak toplanamaz.'),
      ('Maliyet sınıfı','Taş kırma, sulama sistemi/parçası gibi uzun ömürlü kalemler bazı ürün sayfalarında yıllık üretim giderleriyle karışmış.'),
      ('Sıfır / boş değer','Sıfır fiyat ve sıfır miktar bazen uygulanmayan gider, bazen eksik veri anlamına geliyor; kaynak belgeden doğrulanmalı.'),
      ('Dönüm tanımı','Bu uygulama 1 dönüm = 2.500 m² kabulünü korur. ÇKS/tapu alanlarıyla karşılaştırmada birim ayrıca doğrulanmalı.')]
    st.dataframe(pd.DataFrame(findings,columns=['Bölüm','Bulgu']),use_container_width=True,hide_index=True)
    st.warning('Bu liste ilk denetim bulgularıdır; tüm 9 sayfanın her satırını belgeye göre doğrulama işlemi tamamlanmış sayılmaz. Orijinal Excel üzerinde otomatik düzeltme yapılmıyor.')
    up=st.file_uploader('İstersen 2026 Excel dosyasını burada yeniden yükle (.xlsx)',type=['xlsx'])
    if up:
        try:
            import openpyxl, io
            wb=openpyxl.load_workbook(io.BytesIO(up.getvalue()),data_only=False)
            issues=[]
            for ws in wb.worksheets:
                for row in ws.iter_rows():
                    for cell in row:
                        v=cell.value
                        if isinstance(v,str) and v.startswith('='):
                            import re
                            for rng in re.findall(r'\$?[A-Z]{1,3}\$?\d+:\$?[A-Z]{1,3}\$?\d+',v.upper()):
                                end=rng.split(':')[1]; m=re.search(r'\$?([A-Z]{1,3})\$?(\d+)',end)
                                if m and int(m.group(2))<ws.max_row and any(ws.cell(int(m.group(2))+1,col).value is not None for col in range(1,ws.max_column+1)):
                                    issues.append({'Sayfa':ws.title,'Hücre':cell.coordinate,'Formül':v,'Kontrol':'Toplam aralığının altındaki satırlarda veri var; dışarıda kalmış olabilir.'})
            st.write(f'Otomatik tarama: {len(issues)} olası aralık riski bulundu. Bunlar otomatik olarak kesin hata kabul edilmemeli.')
            if issues: st.dataframe(pd.DataFrame(issues),use_container_width=True,hide_index=True)
        except Exception as ex: st.error(f'Dosya okunamadı: {ex}')

elif page=='Veri Kalitesi':
    st.subheader('Veri kalite kontrolleri')
    issues=[]
    tx=df('''SELECT t.id,t.tx_date,t.kind,t.category,t.description,t.amount,COALESCE(p.paid,0) paid,t.due_date,t.document_no
      FROM transactions t LEFT JOIN (SELECT tx_id,SUM(amount) paid FROM payments GROUP BY tx_id) p ON p.tx_id=t.id''')
    for _,r in tx.iterrows():
        if r['paid']>r['amount']+0.01: issues.append({'Seviye':'Kritik','Kayıt':f'İşlem #{r.id}','Sorun':'Ödemeler toplamı işlem tutarını aşıyor.'})
        if r['amount']>0 and not str(r['document_no']).strip(): issues.append({'Seviye':'Uyarı','Kayıt':f'İşlem #{r.id}','Sorun':'Belge numarası yok; fiş/fatura ile eşleştir.'})
        if r['due_date'] and r['due_date']<date.today().isoformat() and r['amount']>r['paid']+0.01: issues.append({'Seviye':'Uyarı','Kayıt':f'İşlem #{r.id}','Sorun':'Vadesi geçmiş açık bakiye var.'})
    hv=df('SELECT h.id,h.gross_kg,h.net_kg,h.storage_kg FROM harvests h')
    for _,r in hv.iterrows():
        if r.net_kg>r.gross_kg: issues.append({'Seviye':'Kritik','Kayıt':f'Hasat #{r.id}','Sorun':'Net miktar brüt miktarı aşıyor.'})
        if r.storage_kg>r.net_kg: issues.append({'Seviye':'Kritik','Kayıt':f'Hasat #{r.id}','Sorun':'Depoya giren miktar net ürünü aşıyor.'})
    sales=df('''SELECT s.id,s.quantity_kg,s.price_tl_kg,s.deductions_tl,COALESCE(c.collected,0) collected FROM sales s LEFT JOIN (SELECT sale_id,SUM(amount) collected FROM collections GROUP BY sale_id) c ON c.sale_id=s.id''')
    for _,r in sales.iterrows():
        net=r.quantity_kg*r.price_tl_kg-r.deductions_tl
        if r.deductions_tl>r.quantity_kg*r.price_tl_kg: issues.append({'Seviye':'Kritik','Kayıt':f'Satış #{r.id}','Sorun':'Kesintiler satış tutarını aşıyor.'})
        if r.collected>net+0.01: issues.append({'Seviye':'Kritik','Kayıt':f'Satış #{r.id}','Sorun':'Tahsilatlar net satış tutarını aşıyor.'})
    if issues: st.dataframe(pd.DataFrame(issues),use_container_width=True,hide_index=True)
    else: st.success('Şu anki otomatik kurallarda sorun bulunmadı. Bu, tüm kayıtların doğru olduğu anlamına gelmez; belge ve fiilî miktar kontrolü gerekir.')
    st.caption('Kontroller: negatif tutarlar, ödeme bakiyesi, vadesi geçen borç, belge numarası eksikliği, hasat miktarları ve satış/tahsilat sınırları.')

else:
    st.subheader('Dışa aktarma ve yedek')
    tables=['fields','transactions','payments','activities','harvests','sales','collections','assets','audit_log']
    for table in tables:
        data=df(f'SELECT * FROM {table}')
        if not data.empty: st.download_button(f'{table}.csv indir',data.to_csv(index=False).encode('utf-8-sig'),f'{table}.csv','text/csv',key=f'dl_{table}')
    st.warning(f'Veritabanı dosyası: {DB_PATH}. Düzenli yedek için uygulamayı kapatıp bu dosyayı güvenli bir yere kopyala. Bulut sunucuya kurulumda kalıcı disk ve erişim güvenliği ayrıca ayarlanmalıdır.')
    st.markdown('**Canlı kullanıma geçmeden önce:** HTTPS, kullanıcı girişi, otomatik yedek, rol/yetki, kayıt düzeltme geçmişi ve mobil cihaz testi eklenmelidir.')

st.divider()
st.caption('Tarım Yönetim V2.1 · Alan dönüşümü sabit: 1 dönüm = 2.500 m² · Kayıtlar belgeyle doğrulanmadan finansal karar alınmamalıdır.')
