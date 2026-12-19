import streamlit as st
import pandas as pd
import re, io
import qrcode

APP_URL = "https://tumhara-app.streamlit.app"  # <-- Apna asli link dalo

st.set_page_config(page_title="WayFinder", page_icon="📍", layout="centered", initial_sidebar_state="collapsed")
st.markdown("""
<style>
.card{background:white;padding:16px;border-radius:12px;margin-bottom:12px;border-left:5px solid #1e3a8a;box-shadow:0 2px 8px rgba(0,0,0,0.08)}
.room{font-size:22px;font-weight:800;color:#111827}
.badge{background:#dbeafe;color:#1e3a8a;padding:5px 12px;border-radius:20px;font-size:12px;font-weight:700}
.dir{background:#f1f5f9;padding:10px;border-radius:8px;margin-top:8px;font-size:14px}
.big-title{font-size:52px !important;font-weight:900 !important;line-height:1.0;text-align:center;background:linear-gradient(90deg,#1e3a8a,#2563eb,#06b6d4);-webkit-background-clip:text;-webkit-text-fill-color:transparent;letter-spacing:1px;margin-bottom:2px}
.big-sub{text-align:center;font-size:15px;font-weight:700;color:#475569;margin-bottom:10px}
.hero{background:linear-gradient(135deg,#1e3a8a,#2563eb);color:white;padding:18px;border-radius:14px;margin-bottom:12px;text-align:center}
.stButton > button { width:100% !important; min-height:48px !important; font-size:16px !important; border-radius:10px !important; }
.stTextInput input { font-size:16px !important; min-height:52px !important; border-radius:12px !important; }
@media (max-width: 768px){ .block-container{padding:10px !important;} .big-title{font-size:42px !important;} }
</style>
""", unsafe_allow_html=True)

COLUMNS = ["post","names","building","floor","direction","direction_marathi","direction_hindi","room no","latitude","longitude"]

def dummy_locations():
    return [
        {"post":"Director","names":"Dr. Sample Director","building":"Building A","floor":"2nd floor","direction":"2nd floor right side last cabin","direction_marathi":"2nd मजला उजवीकडे शेवटची केबिन","direction_hindi":"2nd मंजिल दाईं ओर आखिरी केबिन","room no":"215","latitude":17.6599,"longitude":75.9064},
        {"post":"Library","names":"Library","building":"Building C","floor":"ground floor","direction":"near reading hall","direction_marathi":"वाचन कक्षाजवळ","direction_hindi":"रीडिंग हॉल के पास","room no":"101","latitude":17.6601,"longitude":75.9066},
        {"post":"Physics Dept","names":"Physics Department","building":"Science Block","floor":"1st floor","direction":"Science Block 1st floor left","direction_marathi":"Science Block 1st मजला डावीकडे","direction_hindi":"Science Block 1st मंजिल बाईं ओर","room no":"105","latitude":17.6602,"longitude":75.9067},
        {"post":"Canteen","names":"Canteen","building":"Main Building","floor":"ground floor","direction":"right side from gate","direction_marathi":"Gate पासून उजवीकडे","direction_hindi":"Gate से दाईं ओर","room no":"10","latitude":17.6597,"longitude":75.9062},
    ]

if "places_db" not in st.session_state:
    st.session_state.places_db = {"demo_college":{"name":"Demo College","city":"Solapur","type":"Campus","gate":"Main Gate","map_link":"https://www.google.com/maps","admin_user":"demo_admin","admin_pass":"admin123","locations":dummy_locations()}}
if "users_db" not in st.session_state: st.session_state.users_db = {}
st.session_state.users_db["owner"] = {"password":"owner123","role":"owner","place_id":None}
for pid,p in st.session_state.places_db.items():
    st.session_state.users_db[p["admin_user"]] = {"password":p["admin_pass"],"role":"admin","place_id":pid}
if "logged_in" not in st.session_state:
    st.session_state.logged_in=False; st.session_state.role="visitor"; st.session_state.current_user=None; st.session_state.place_id=None
if "easy" not in st.session_state: st.session_state.easy=12
if "hard" not in st.session_state: st.session_state.hard=1

def make_qr(link):
    qr=qrcode.QRCode(box_size=10,border=2); qr.add_data(link); qr.make(fit=True)
    img=qr.make_image(fill_color="black",back_color="white")
    buf=io.BytesIO(); img.save(buf,format="PNG"); return buf.getvalue()

qr_place = st.query_params.get("place", None)
lang = st.radio("Language", ["English","मराठी","हिंदी"], horizontal=True)
def t(en,mr,hi): return mr if lang=="मराठी" else hi if lang=="हिंदी" else en

st.markdown('<div class="big-title">📍 WayFinder</div>', unsafe_allow_html=True)
st.markdown('<div class="big-sub">Indoor + Outdoor Navigation - One QR for Full Campus</div>', unsafe_allow_html=True)
st.markdown(f"""<div class="hero"><b>{t('1 QR = Full Campus. No App Download. Scan -> Search -> Reach in 30 Seconds.','1 QR = पूर्ण Campus. App Download नाही. Scan -> Search -> 30 सेकंदात पोहोचा.','1 QR = पूरा Campus. App Download नहीं. Scan -> Search -> 30 सेकंड में पहुंचो.')}</b><br>✅ Mobile + Laptop | ✅ मराठी + हिंदी + English</div>""", unsafe_allow_html=True)

# ===== QR LOCK - Scan kiya toh sirf wahi campus, dropdown gayab =====
if qr_place and qr_place in st.session_state.places_db:
    current_pid = qr_place
    st.success(f"✅ QR Scan Successful! {st.session_state.places_db[current_pid]['name']}")
else:
    if qr_place: st.error("Ye QR galat hai ya campus delete ho gaya")
    current_pid = st.selectbox("🏫 Campus Chuno", list(st.session_state.places_db.keys()),
                               format_func=lambda x: f"{st.session_state.places_db[x]['name']} - {st.session_state.places_db[x]['city']}")
place = st.session_state.places_db[current_pid]
st.caption(f"🏫 {place['name']} | {place['city']} | 🚪 {place['gate']} | 👍 {st.session_state.easy} People Reached Easily")
st.divider()

# ===== SIDEBAR LOGIN + PANEL =====
with st.sidebar:
    st.header("⚙️ Menu")
    if not st.session_state.logged_in:
        st.subheader("🔐 Owner / Admin Login")
        user = st.text_input("Username"); pwd = st.text_input("Password", type="password")
        if st.button("Login"):
            u = st.session_state.users_db.get(user.strip())
            if u and u["password"]==pwd.strip():
                st.session_state.logged_in=True; st.session_state.current_user=user.strip()
                st.session_state.role=u["role"]; st.session_state.place_id=u["place_id"]; st.rerun()
            else: st.error("Wrong Username / Password")
        st.info("Student ko login nahi karna hai")
    else:
        st.success(f"{st.session_state.current_user} ({st.session_state.role})")
        if st.button("Logout"):
            st.session_state.logged_in=False; st.session_state.role="visitor"; st.session_state.current_user=None; st.rerun()

    if st.session_state.role=="owner" and st.session_state.logged_in:
        st.divider(); st.subheader("👑 OWNER PANEL")
        with st.expander("➕ Naya Campus Add Karo", expanded=True):
            np_name=st.text_input("Campus Name *",key="np_name"); np_city=st.text_input("City *",key="np_city")
            np_type=st.selectbox("Type",["Campus","Hospital","Govt Office"],key="np_type")
            np_gate=st.text_input("Gate Name",value="Main Gate",key="np_gate")
            np_map=st.text_input("Campus Google Maps Link",key="np_map")
            np_user=st.text_input("Admin Username *",key="np_user"); np_pass=st.text_input("Admin Password *",key="np_pass")
            if st.button("💾 Save + QR Banao",type="primary"):
                if not np_name or not np_city or not np_user or not np_pass: st.error("Star * wale bharo")
                else:
                    pid="".join(c for c in np_name.strip().lower().replace(" ","_") if c.isalnum() or c=="_")
                    if pid in st.session_state.places_db: st.error("Ye campus pehle se hai")
                    elif np_user.strip() in st.session_state.users_db: st.error("Admin username pehle se hai")
                    else:
                        st.session_state.places_db[pid]={"name":np_name.strip(),"city":np_city.strip(),"type":np_type,"gate":np_gate,"map_link":np_map,"admin_user":np_user.strip(),"admin_pass":np_pass.strip(),"locations":dummy_locations()}
                        st.success(f"✅ {np_name} save! QR neeche ban gaya"); st.rerun()
        st.subheader("🏫 Saare Campus + QR - Sirf Owner Download")
        for pid,p in st.session_state.places_db.items():
            link=f"{APP_URL}/?place={pid}"
            st.write(f"**{p['name']}** - {p['city']}"); st.code(link)
            qr_bytes=make_qr(link); st.image(qr_bytes,width=160)
            st.download_button(f"⬇️ QR Download - {pid}",qr_bytes,f"QR_{pid}.png","image/png",key=f"qr_{pid}")
            st.divider()

    if st.session_state.role in ["admin","owner"] and st.session_state.logged_in:
        # Owner college chun ke usi ki Excel dalega, Admin sirf apni
        if st.session_state.role=="owner":
            edit_pid = st.selectbox("📂 Kis College ki Excel dalni hai?", list(st.session_state.places_db.keys()),
                                    format_func=lambda x: st.session_state.places_db[x]["name"], key="excel_college")
        else:
            edit_pid = st.session_state.place_id
        edit_place = st.session_state.places_db[edit_pid]
        st.divider(); st.subheader(f"📊 Excel - {edit_place['name']}")
        st.caption("Har college ki alag Excel file yaha paste karo")
        df_edit = pd.DataFrame(edit_place["locations"], columns=COLUMNS)
        edited = st.data_editor(df_edit, num_rows="dynamic", use_container_width=True, key=f"editor_{edit_pid}")
        if st.button("💾 EXCEL SAVE",type="primary"):
            edit_place["locations"]=edited.fillna("").to_dict("records"); st.success("Saved!"); st.rerun()
        buf=io.BytesIO()
        with pd.ExcelWriter(buf,engine="openpyxl") as w: df_edit.to_excel(w,index=False,sheet_name="Locations")
        st.download_button("⬇️ Dummy Excel Download",buf.getvalue(),f"{edit_pid}.xlsx","application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        up=st.file_uploader(f"⬆️ {edit_place['name']} ki Excel Upload",type=["xlsx"],key=f"up_{edit_pid}")
        if up:
            edit_place["locations"]=pd.read_excel(up).fillna("").to_dict("records")
            st.success(f"✅ {edit_place['name']} ki Excel lag gayi!"); st.rerun()

# ===== SEARCH - Sirf current campus me =====
df = pd.DataFrame(place["locations"], columns=COLUMNS) if place["locations"] else pd.DataFrame(columns=COLUMNS)
st.subheader(t("🔍 Search Person / Room","🔍 Person / Room शोधा","🔍 Person / Room खोजें"))
query = st.text_input("Search Box",placeholder="Director / Library / Room 215...",label_visibility="collapsed").lower().strip()
filtered = df.copy()
if query and len(filtered)>0:
    q=query.replace("room no.","").replace("room no","").replace("room","").strip()
    nums=re.findall(r"\d+",q)
    if nums and q==nums[0]:
        filtered=filtered[filtered['room no'].astype(str).str.strip()==nums[0]]
    else:
        filtered=filtered[filtered['post'].astype(str).str.lower().str.contains(q,na=False)|filtered['names'].astype(str).str.lower().str.contains(q,na=False)|filtered['room no'].astype(str).str.lower().str.contains(q,na=False)|filtered['building'].astype(str).str.lower().str.contains(q,na=False)]
st.write(f"**Found {len(filtered)} locations in {place['name']}**")

for i,row in filtered.iterrows():
    direction = row.get('direction_marathi','') if lang=="मराठी" else row.get('direction_hindi','') if lang=="हिंदी" else row.get('direction','')
    st.markdown(f"""<div class="card"><span class="badge">{row.get('floor','')} • Building: {row.get('building','')}</span>
    <div class="room">📍 Room {row.get('room no','')}</div>
    <div style="font-weight:700;margin-top:4px">{row.get('post','')} - {row.get('names','')}</div>
    <div class="dir">🧭 <b>Indoor Direction:</b> {direction}<br>🏢 {row.get('building','')}, {row.get('floor','')}</div></div>""",unsafe_allow_html=True)
    try:
        lat,lon=float(row.get('latitude')),float(row.get('longitude')); map_link=f"https://www.google.com/maps?q={lat},{lon}"
    except:
        map_link=place.get("map_link","https://www.google.com/maps")
    c1,c2,c3=st.columns(3)
    with c1: st.link_button("🌍 Maps",map_link,use_container_width=True)
    with c2:
        if st.button("🏢 Indoor Steps",key=f"btn_{current_pid}_{i}",use_container_width=True):
            st.success(f"**{row.get('post','')} - {row.get('names','')}**\n\n📍 Room: {row.get('room no','')}\n🏢 {row.get('building','')}, {row.get('floor','')}\n\n1. Enter {row.get('building','')} from {place['gate']}\n2. Go to {row.get('floor','')}\n3. {direction}"); st.balloons()
    with c3:
        if st.button("📡 Beacon",key=f"beacon_{current_pid}_{i}",use_container_width=True):
            st.info(f"📡 You are at {row.get('building','')} - {row.get('floor','')} Corridor.")
    f1,f2=st.columns([1,3])
    with f1:
        if st.button("👍 Easy",key=f"yes_{current_pid}_{i}"): st.session_state.easy+=1; st.success("Thanks!")
    with f2:
        if st.button("👎 Difficult",key=f"no_{current_pid}_{i}"): st.session_state.hard+=1; st.warning("We will improve!")

st.divider()
st.markdown("**How It Works:** **1.** Gate pe QR Scan → **2.** Naam / Room Search → **3.** Indoor Steps Follow - Pahoch Gaye!")
st.info(f"🔳 **{place['name']} Gate ke liye:** One QR for all departments.")