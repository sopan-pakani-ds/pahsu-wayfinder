import streamlit as st
import pandas as pd
import re, io
import qrcode

APP_URL = "https://hsu-wayfinder.streamlit.app"

st.set_page_config(page_title="WayFinder", page_icon="📍", layout="centered", initial_sidebar_state="collapsed")
st.markdown("""
<style>
.card{background:white;color:#111827;padding:16px;border-radius:12px;margin-bottom:12px;border-left:5px solid #1e3a8a;box-shadow:0 2px 8px rgba(0,0,0,0.08)}
.card div{color:#111827 !important}
.room{font-size:22px;font-weight:800;color:#111827 !important}
.badge{background:#dbeafe;color:#1e3a8a !important;padding:5px 12px;border-radius:20px;font-size:12px;font-weight:700}
.dir{background:#f1f5f9;color:#111827 !important;padding:10px;border-radius:8px;margin-top:8px;font-size:14px}
.big-title{font-size:52px !important;font-weight:900 !important;text-align:center;background:linear-gradient(90deg,#1e3a8a,#2563eb,#06b6d4);-webkit-background-clip:text;-webkit-text-fill-color:transparent}
.big-sub{text-align:center;font-size:15px;font-weight:700;color:#475569}
.hero{background:linear-gradient(135deg,#1e3a8a,#2563eb);color:white;padding:18px;border-radius:14px;margin-bottom:12px;text-align:center}
.hero b{color:white !important}
.stButton > button { width:100% !important; min-height:48px !important; font-size:16px !important; border-radius:10px !important; }
</style>
""", unsafe_allow_html=True)

COLUMNS = ["post","names","building","floor","direction","direction_marathi","direction_hindi","room no","latitude","longitude"]

def dummy_locations():
    return [{"post":"Library","names":"Library","building":"Building C","floor":"ground floor","direction":"near reading hall","direction_marathi":"वाचन कक्षाजवळ","direction_hindi":"रीडिंग हॉल के पास","room no":"101","latitude":17.6601,"longitude":75.9066},
            {"post":"Director","names":"Dr. Sample","building":"Building A","floor":"2nd floor","direction":"right side last cabin","direction_marathi":"उजवीकडे शेवटची केबिन","direction_hindi":"दाईं ओर आखिरी केबिन","room no":"215","latitude":17.6599,"longitude":75.9064},
            {"post":"Physics Dept","names":"Physics Department","building":"Science Block","floor":"1st floor","direction":"left side","direction_marathi":"डावीकडे","direction_hindi":"बाईं ओर","room no":"105","latitude":17.6602,"longitude":75.9067},
            {"post":"Canteen","names":"Canteen","building":"Main Building","floor":"ground floor","direction":"right side from gate","direction_marathi":"Gate पासून उजवीकडे","direction_hindi":"Gate से दाईं ओर","room no":"10","latitude":17.6597,"longitude":75.9062}]

if "places_db" not in st.session_state:
    st.session_state.places_db = {"demo_college":{"name":"Demo College","city":"Solapur","type":"Campus","gate":"Main Gate","map_link":"https://www.google.com/maps","admin_user":"demo_admin","admin_pass":"admin123","locations":dummy_locations()}}
if "users_db" not in st.session_state: st.session_state.users_db = {}
st.session_state.users_db["owner"] = {"password":"owner123","role":"owner","place_id":None}
for pid,p in st.session_state.places_db.items():
    st.session_state.users_db[p["admin_user"]] = {"password":p["admin_pass"],"role":"admin","place_id":pid}
if "logged_in" not in st.session_state:
    st.session_state.logged_in=False; st.session_state.role="visitor"; st.session_state.current_user=None; st.session_state.place_id=None
if "easy" not in st.session_state: st.session_state.easy=12

def make_qr(link):
    qr=qrcode.QRCode(box_size=10,border=2); qr.add_data(link); qr.make(fit=True)
    img=qr.make_image(fill_color="black",back_color="white")
    buf=io.BytesIO(); img.save(buf,format="PNG"); return buf.getvalue()

def dummy_excel_bytes():
    buf=io.BytesIO()
    campus_df=pd.DataFrame([{"campus_name":"ABC College","city":"Pune","type":"Campus","gate":"Main Gate","map_link":"https://www.google.com/maps","admin_user":"abc_admin","admin_pass":"abc123"}])
    loc_df=pd.DataFrame(dummy_locations(),columns=COLUMNS)
    with pd.ExcelWriter(buf,engine="openpyxl") as w:
        campus_df.to_excel(w,index=False,sheet_name="Campus")
        loc_df.to_excel(w,index=False,sheet_name="Locations")
    return buf.getvalue()

qr_place = st.query_params.get("place", None)
lang = st.radio("Language", ["English","मराठी","हिंदी"], horizontal=True)
def t(en,mr,hi): return mr if lang=="मराठी" else hi if lang=="हिंदी" else en

st.markdown('<div class="big-title">📍 WayFinder</div>', unsafe_allow_html=True)
st.markdown('<div class="big-sub">One QR for Full Campus - All India</div>', unsafe_allow_html=True)
st.markdown(f"""<div class="hero"><b>{t('1 QR = Full Campus. Scan -> Search -> Reach','1 QR = पूर्ण Campus. Scan -> Search -> पोहोचा','1 QR = पूरा Campus. Scan -> Search -> पहुंचो')}</b></div>""", unsafe_allow_html=True)

# QR LOCK - sirf wahi campus
if qr_place and qr_place in st.session_state.places_db:
    current_pid=qr_place
    st.success(f"✅ QR Scan Successful! {st.session_state.places_db[current_pid]['name']}")
else:
    if qr_place: st.error("Ye QR galat hai")
    current_pid=st.selectbox("🏫 Campus Chuno",list(st.session_state.places_db.keys()),
        format_func=lambda x:f"{st.session_state.places_db[x]['name']} - {st.session_state.places_db[x]['city']}")
place=st.session_state.places_db[current_pid]
st.caption(f"🏫 {place['name']} | {place['city']} | 🚪 {place['gate']} | 👍 {st.session_state.easy}")

# ===== SIDEBAR - Owner/Admin Panel Hide =====
with st.sidebar:
    st.header("⚙️ Menu")
    if not st.session_state.logged_in:
        st.subheader("🔐 Owner / Admin Login")
        user=st.text_input("Username"); pwd=st.text_input("Password",type="password")
        if st.button("Login",type="primary"):
            u=st.session_state.users_db.get(user.strip())
            if u and u["password"]==pwd.strip():
                st.session_state.logged_in=True; st.session_state.current_user=user.strip()
                st.session_state.role=u["role"]; st.session_state.place_id=u["place_id"]; st.rerun()
            else: st.error("Wrong Username / Password")
        st.info("Student ko login nahi karna hai")
    else:
        st.success(f"{st.session_state.current_user} ({st.session_state.role})")
        if st.button("Logout"):
            st.session_state.logged_in=False; st.session_state.role="visitor"; st.rerun()

    if st.session_state.role=="owner" and st.session_state.logged_in:
        st.divider(); st.subheader("👑 OWNER PANEL")
        st.download_button("⬇️ Dummy Excel Download",dummy_excel_bytes(),"ABC_College.xlsx",
                           "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        st.write("**Excel Paste Karo -> Campus + QR Banega**")
        st.caption("2 Sheet: Campus aur Locations")
        up=st.file_uploader("College ki Excel Upload",type=["xlsx"],key="owner_upload")
        if up:
            try:
                campus_df=pd.read_excel(up,sheet_name="Campus")
                loc_df=pd.read_excel(up,sheet_name="Locations")
                row=campus_df.iloc[0]
                pid="".join(c for c in str(row["campus_name"]).strip().lower().replace(" ","_") if c.isalnum() or c=="_")
                st.session_state.places_db[pid]={
                    "name":str(row["campus_name"]),"city":str(row["city"]),"type":str(row.get("type","Campus")),
                    "gate":str(row.get("gate","Main Gate")),"map_link":str(row.get("map_link","")),
                    "admin_user":str(row["admin_user"]),"admin_pass":str(row["admin_pass"]),
                    "locations":loc_df.fillna("").to_dict("records")}
                st.success(f"✅ {row['campus_name']} ban gaya! QR neeche hai")
            except Exception as e:
                st.error(f"Excel galat hai: {e}")
        st.subheader("🏫 Saare Campus + QR")
        for pid,p in st.session_state.places_db.items():
            link=f"{APP_URL}/?place={pid}"
            st.write(f"**{p['name']}** - {p['city']} | Admin: `{p['admin_user']}`")
            st.code(link)
            qr_bytes=make_qr(link); st.image(qr_bytes,width=160)
            st.download_button(f"⬇️ QR - {p['name']}",qr_bytes,f"QR_{pid}.png","image/png",key=f"qr_{pid}")
            st.divider()

    if st.session_state.role=="admin" and st.session_state.logged_in:
        pid=st.session_state.place_id; ap=st.session_state.places_db[pid]
        st.divider(); st.subheader(f"🛠️ ADMIN - {ap['name']}")
        up=st.file_uploader("Locations Excel Upload",type=["xlsx"],key="admin_upload")
        if up:
            try: loc_df=pd.read_excel(up,sheet_name="Locations")
            except: loc_df=pd.read_excel(up)
            ap["locations"]=loc_df.fillna("").to_dict("records")
            st.success(f"✅ {len(loc_df)} locations save!"); st.rerun()
        st.dataframe(pd.DataFrame(ap["locations"],columns=COLUMNS))

# ===== STUDENT SEARCH =====
st.divider()
df=pd.DataFrame(place["locations"],columns=COLUMNS) if place["locations"] else pd.DataFrame(columns=COLUMNS)
st.subheader(t("🔍 Search Person / Room","🔍 शोधा","🔍 खोजें"))
query=st.text_input("Search",placeholder="Library / Director / 215",label_visibility="collapsed").lower().strip()
filtered=df.copy()
if query and len(filtered)>0:
    q=query.replace("room","").strip(); nums=re.findall(r"\d+",q)
    if nums and q==nums[0]:
        filtered=filtered[filtered['room no'].astype(str).str.strip()==nums[0]]
    else:
        filtered=filtered[filtered['post'].astype(str).str.lower().str.contains(q,na=False)|filtered['names'].astype(str).str.lower().str.contains(q,na=False)|filtered['building'].astype(str).str.lower().str.contains(q,na=False)]
st.write(f"**Found {len(filtered)} locations in {place['name']}**")
for i,row in filtered.iterrows():
    direction=row.get('direction_marathi','') if lang=="मराठी" else row.get('direction_hindi','') if lang=="हिंदी" else row.get('direction','')
    st.markdown(f"""<div class="card"><span class="badge">{row.get('floor','')} • {row.get('building','')}</span>
    <div class="room">📍 Room {row.get('room no','')}</div>
    <div style="font-weight:700">{row.get('post','')} - {row.get('names','')}</div>
    <div class="dir">🧭 {direction}</div></div>""",unsafe_allow_html=True)
    try: map_link=f"https://www.google.com/maps?q={float(row.get('latitude'))},{float(row.get('longitude'))}"
    except: map_link=place.get("map_link","https://www.google.com/maps")
    c1,c2=st.columns(2)
    with c1: st.link_button("🌍 Maps",map_link,use_container_width=True)
    with c2:
        if st.button("🏢 Indoor Steps",key=f"btn_{current_pid}_{i}",use_container_width=True):
            st.success(f"1. Enter {row.get('building','')} from {place['gate']}\n2. Go to {row.get('floor','')}\n3. {direction}"); st.balloons()
st.info(f"🔳 {place['name']} - One QR for all departments")