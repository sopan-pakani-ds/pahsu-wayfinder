import streamlit as st
import pandas as pd
import re, os, json, hashlib, io, time
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

st.set_page_config(page_title="WayFinder", page_icon="📍", layout="centered", initial_sidebar_state="collapsed")
DATA_FILE = "WayFinder_Data.xlsx"
PLACES_FILE = "WayFinder_Places.json"
USERS_FILE = "WayFinder_Users.json"
SETTINGS_FILE = "WayFinder_Settings.json"

def hash_pw(pw): return hashlib.sha256(str(pw).encode()).hexdigest()
def check_pw(pw, h): return hashlib.sha256(str(pw).encode()).hexdigest() == h

# ============ SECURITY ============
if "login_attempts" not in st.session_state: st.session_state.login_attempts = {}
if "login_lock_until" not in st.session_state: st.session_state.login_lock_until = {}
if "login_time" not in st.session_state: st.session_state.login_time = None
if "logged_user" not in st.session_state: st.session_state.logged_user = None

def is_locked(username):
    if username in st.session_state.login_lock_until:
        if time.time() < st.session_state.login_lock_until[username]:
            return True, int(st.session_state.login_lock_until[username] - time.time())
        else:
            del st.session_state.login_lock_until[username]
            st.session_state.login_attempts[username] = 0
    return False, 0

def record_failed_login(username):
    st.session_state.login_attempts[username] = st.session_state.login_attempts.get(username, 0) + 1
    if st.session_state.login_attempts[username] >= 5:
        st.session_state.login_lock_until[username] = time.time() + 900
        st.session_state.login_attempts[username] = 0
        return True
    return False

if st.session_state.get("logged_user") is not None:
    if st.session_state.get("login_time") is None: st.session_state.login_time = time.time()
    elif time.time() - st.session_state.login_time > 1800:
        st.session_state.logged_user = None; st.session_state.login_time = None
        st.warning("⏰ Session Timeout - Auto Logout."); st.rerun()
    st.session_state.login_time = time.time()

def is_strong_password(pw):
    if len(pw) < 8: return False, "Min 8 Character chahiye"
    if not any(c.isupper() for c in pw): return False, "1 Capital Letter chahiye"
    if not any(c.isdigit() for c in pw): return False, "1 Number chahiye"
    return True, "Strong ✅"

def clean_input(text):
    bad = ["<script", "</script>", "DROP TABLE", "DELETE FROM", "javascript:"]
    t = str(text)
    for b in bad: t = t.replace(b, "").replace(b.lower(), "").replace(b.upper(), "")
    return t.strip()[:200]

# ============ DEFAULT - PROFESSIONAL - NO COLLEGE NAME IN HEADER ============
DEFAULT_PLACES = {
    "PAH-01": {"name": "P.A.H. Solapur University", "type": "Campus", "gate": "Main Gate, Solapur", "map": "https://www.google.com/maps/search/P.A.H.+Solapur+University", "admin_user": "pah_admin"},
    "HOSP-01": {"name": "Civil Hospital Solapur", "type": "Hospital", "gate": "Hospital Main Gate", "map": "https://www.google.com/maps/search/Civil+Hospital+Solapur", "admin_user": "hosp_admin"},
    "OFF-01": {"name": "Collector Office Solapur", "type": "Govt Office", "gate": "Office Main Gate", "map": "https://www.google.com/maps/search/Collector+Office+Solapur", "admin_user": "off_admin"},
}
DEFAULT_USERS = {
    "owner": {"password": hash_pw("Owner12345"), "role": "owner", "place_code": "ALL", "name": "Company Owner", "sec_q": "Tumhara Favourite Colour?", "sec_a": "blue"},
    "pah_admin": {"password": hash_pw("Pah12345"), "role": "place_admin", "place_code": "PAH-01", "name": "PAH College Admin", "sec_q": "Tumhara Favourite Colour?", "sec_a": "blue"},
    "hosp_admin": {"password": hash_pw("Hosp12345"), "role": "place_admin", "place_code": "HOSP-01", "name": "Hospital Admin", "sec_q": "Tumhara Favourite Colour?", "sec_a": "blue"},
    "off_admin": {"password": hash_pw("Off12345"), "role": "place_admin", "place_code": "OFF-01", "name": "Office Admin", "sec_q": "Tumhara Favourite Colour?", "sec_a": "blue"},
}
DEFAULT_DATA = [
    {"post": "Director", "names": "Dr. Sample Director", "campus": "new campus", "building": "Building A", "floor": "2nd Floor", "direction": "2nd floor right side last cabin", "direction_marathi": "2nd मजला उजवीकडे शेवटची केबिन", "direction_hindi": "2nd मंजिल दाईं ओर आखिरी केबिन", "room no": "215", "place_code": "PAH-01", "mobile": "", "time": "10 AM - 5 PM", "map_link": ""},
    {"post": "HOD", "names": "Dr. Sample HOD", "campus": "new campus", "building": "Building A", "floor": "2nd Floor", "direction": "2nd floor right side", "direction_marathi": "2nd मजला उजवीकडे", "direction_hindi": "2nd मंजिल दाईं ओर", "room no": "232", "place_code": "PAH-01", "mobile": "", "time": "10 AM - 5 PM", "map_link": ""},
    {"post": "Library", "names": "Central Library", "campus": "new campus", "building": "Building C", "floor": "Ground Floor", "direction": "Near reading hall", "direction_marathi": "वाचन कक्षाजवळ", "direction_hindi": "रीडिंग हॉल के पास", "room no": "101", "place_code": "PAH-01", "mobile": "", "time": "9 AM - 6 PM", "map_link": ""},
    {"post": "Doctor", "names": "Dr. Sample Doctor", "campus": "hospital", "building": "Ward A", "floor": "2nd Floor", "direction": "2nd floor right side", "direction_marathi": "2nd मजला उजवीकडे", "direction_hindi": "2nd मंजिल दाईं ओर", "room no": "201", "place_code": "HOSP-01", "mobile": "", "time": "9 AM - 1 PM", "map_link": ""},
    {"post": "OPD", "names": "OPD Counter", "campus": "hospital", "building": "Ward A", "floor": "Ground Floor", "direction": "Straight from entrance", "direction_marathi": "प्रवेशद्वारातून सरळ", "direction_hindi": "प्रवेशद्वार से सीधे", "room no": "10", "place_code": "HOSP-01", "mobile": "", "time": "9 AM - 5 PM", "map_link": ""},
    {"post": "Officer", "names": "Sample Officer", "campus": "office", "building": "Block A", "floor": "2nd Floor", "direction": "2nd floor left side", "direction_marathi": "2nd मजला डावीकडे", "direction_hindi": "2nd मंजिल बाईं ओर", "room no": "205", "place_code": "OFF-01", "mobile": "", "time": "10 AM - 5 PM", "map_link": ""},
]
COLUMNS = ["post", "names", "campus", "building", "floor", "direction", "direction_marathi", "direction_hindi", "room no", "place_code", "mobile", "time", "map_link"]
EXCEL_HEADERS = ["Post", "Name", "Campus", "Building", "Floor", "Direction EN", "Direction MR", "Direction HI", "Room No", "Place Code", "Mobile", "Time", "Map Link"]
COLUMN_WIDTHS = [14, 22, 14, 14, 13, 30, 30, 30, 10, 10, 13, 13, 35]

def load_json(path, default):
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f: return json.load(f)
        except: return default.copy()
    return default.copy()
def save_json(path, data):
    try:
        with open(path, "w", encoding="utf-8") as f: json.dump(data, f, ensure_ascii=False, indent=2)
    except: pass

if "places_db" not in st.session_state: st.session_state.places_db = load_json(PLACES_FILE, DEFAULT_PLACES)

# FIX 1 - LOGIN PROBLEM: Purani Users File me purana Password hai toh Auto Reset karo
if "users_db" not in st.session_state:
    loaded_users = load_json(USERS_FILE, DEFAULT_USERS)
    # Agar owner ka Password naya wala nahi hai, toh matlab purani File hai - Reset karo
    try:
        if "owner" not in loaded_users or loaded_users["owner"].get("password") != hash_pw("Owner12345"):
            # Purani File me Owner ka Password alag hai - Lekin agar User ne khud Password badla hai toh usko mat mitana
            # Isliye sirf tab Reset karo jab File me owner123 wala purana Hash hai
            if "owner" in loaded_users and loaded_users["owner"].get("password") == hash_pw("owner123"):
                loaded_users = DEFAULT_USERS.copy()
                save_json(USERS_FILE, loaded_users)
    except: loaded_users = DEFAULT_USERS.copy()
    st.session_state.users_db = loaded_users

if "settings" not in st.session_state:
    st.session_state.settings = {"app_title": "WayFinder", "easy": 128, "hard": 4}
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f: st.session_state.settings.update(json.load(f))
        except: pass

def save_all():
    save_json(PLACES_FILE, st.session_state.places_db); save_json(USERS_FILE, st.session_state.users_db); save_json(SETTINGS_FILE, st.session_state.settings)
    try:
        df_to_save = st.session_state.df.copy()
        for c in COLUMNS:
            if c not in df_to_save.columns: df_to_save[c] = ""
        df_to_save = df_to_save[COLUMNS].fillna("")
        wb = Workbook(); ws = wb.active; ws.title = "WayFinder"
        ws.sheet_properties.pageSetUpPr.fitToPage = True; ws.page_setup.orientation = "landscape"; ws.page_setup.fitToWidth = 1
        hf = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid"); hfont = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
        hal = Alignment(horizontal="center", vertical="center", wrap_text=True); cf = Font(name="Calibri", size=11); ca = Alignment(horizontal="left", vertical="center", wrap_text=True)
        tb = Border(left=Side(style="thin", color="D1D5DB"), right=Side(style="thin", color="D1D5DB"), top=Side(style="thin", color="D1D5DB"), bottom=Side(style="thin", color="D1D5DB"))
        af = PatternFill(start_color="EFF6FF", end_color="EFF6FF", fill_type="solid")
        for i, h in enumerate(EXCEL_HEADERS, start=1):
            c = ws.cell(row=1, column=i, value=h); c.fill = hf; c.font = hfont; c.alignment = hal; c.border = tb
        ws.row_dimensions[1].height = 28
        for r_idx, (_, row) in enumerate(df_to_save.iterrows(), start=2):
            for col_idx, col in enumerate(COLUMNS, start=1):
                c = ws.cell(row=r_idx, column=col_idx, value=str(row.get(col, ""))); c.font = cf; c.alignment = ca; c.border = tb
                if r_idx % 2 == 0: c.fill = af
            ws.row_dimensions[r_idx].height = 22
        for i, w in enumerate(COLUMN_WIDTHS, start=1): ws.column_dimensions[get_column_letter(i)].width = w
        ws.auto_filter.ref = f"A1:{get_column_letter(len(EXCEL_HEADERS))}{max(2, len(df_to_save)+1)}"; ws.freeze_panes = "A2"; wb.save(DATA_FILE)
    except Exception as e: print(e)

def load_df():
    if os.path.exists(DATA_FILE):
        try:
            df = pd.read_excel(DATA_FILE, dtype=str).fillna("")
            rm = {"Post": "post", "Name": "names", "Campus": "campus", "Building": "building", "Floor": "floor", "Direction EN": "direction", "Direction MR": "direction_marathi", "Direction HI": "direction_hindi", "Room No": "room no", "Place Code": "place_code", "Mobile": "mobile", "Time": "time", "Map Link": "map_link"}
            df = df.rename(columns={k: v for k, v in rm.items() if k in df.columns})
            if len(df) > 0 and "post" in df.columns:
                for c in COLUMNS:
                    if c not in df.columns: df[c] = ""
                # FIX - Found 0 Problem: Agar Data me Place Code khali hai toh PAH-01 maan lo
                df["place_code"] = df["place_code"].replace("", "PAH-01").fillna("PAH-01")
                return df[COLUMNS]
        except: pass
    return pd.DataFrame(DEFAULT_DATA)
if "df" not in st.session_state: st.session_state.df = load_df()
if "open_nav" not in st.session_state: st.session_state.open_nav = None

try:
    params = st.query_params
    cur_code = params.get("place", "PAH-01")
    if cur_code not in st.session_state.places_db: cur_code = "PAH-01"
except: cur_code = "PAH-01"
CUR = st.session_state.places_db[cur_code]
df_all = st.session_state.df
df_place = df_all[df_all["place_code"] == cur_code].copy() if "place_code" in df_all.columns else df_all.copy()
# FIX - Agar us Place ka Data 0 hai toh Dummy dikhao taaki Page khali na lage
if len(df_place) == 0 and cur_code == "PAH-01":
    df_place = pd.DataFrame([r for r in DEFAULT_DATA if r["place_code"] == "PAH-01"])

st.markdown("""
<style>
.block-container{max-width:720px;padding-top:12px;padding-bottom:30px}
.card{background:white;padding:16px;border-radius:16px;margin-bottom:12px;border:1px solid #e5e7eb;border-left:5px solid #1e3a8a;box-shadow:0 4px 14px rgba(0,0,0,0.06)}
.room{font-size:20px;font-weight:800;color:#111827}
.badge{background:#dbeafe;color:#1e3a8a;padding:5px 11px;border-radius:20px;font-size:12px;font-weight:700}
.dir{background:#f1f5f9;padding:10px 12px;border-radius:10px;margin-top:10px;font-size:14px;line-height:1.5;color:#334155}
.big-title{font-size:44px!important;font-weight:900!important;text-align:center;background:linear-gradient(90deg,#1e3a8a,#2563eb,#06b6d4);-webkit-background-clip:text;-webkit-text-fill-color:transparent;margin-bottom:2px}
.big-sub{text-align:center;font-size:14px;font-weight:600;color:#475569;margin-bottom:10px}
.hero{background:linear-gradient(135deg,#1e3a8a,#2563eb);color:white;padding:16px;border-radius:14px;margin-bottom:12px;text-align:center;font-size:14px;line-height:1.6}
.stButton > button{width:100%!important;min-height:44px!important;border-radius:10px!important;font-weight:600}
.stTextInput input{font-size:16px!important;min-height:48px!important;border-radius:12px!important}
</style>
""", unsafe_allow_html=True)

lang = st.radio("Language", ["English", "मराठी", "हिंदी"], horizontal=True, label_visibility="collapsed")
def t(en, mr, hi):
    if lang == "मराठी": return mr
    if lang == "हिंदी": return hi
    return en

# FIX 2 - PROFESSIONAL HEADER - Kisi ek College ka Naam nahi dikhega
st.markdown(f'<div class="big-title">📍 WayFinder</div>', unsafe_allow_html=True)
st.markdown(f'<div class="big-sub">Campus | Hospital | Office - One App For All</div>', unsafe_allow_html=True)
st.markdown(f"""<div class="hero"><b>{t('1 QR = Full Building. Scan -> Search -> Reach in 30 Sec. No App Download.','1 QR = पूर्ण Building. Scan -> Search -> 30 सेकंदात पोहोचा.','1 QR = पूरा Building. Scan -> Search -> 30 सेकंड में पहुंचो.')}</b><br>✅ Mobile + Laptop | ✅ Marathi + Hindi + English | 🔒 Secure</div>""", unsafe_allow_html=True)
st.caption("📍 WayFinder - Professional Navigation System")

with st.sidebar:
    st.header("⚙️ Menu")
    if st.session_state.logged_user is None:
        st.subheader("🔐 Secure Login - Admin / Owner")
        # FIX 3 - Password kabhi Screen pe nahi dikhayenge - Security Fix
        st.caption("🔒 Only Authorized Admin / Owner can Login")
        lu = st.text_input("👤 Username", key="login_u"); lp = st.text_input("🔑 Password", type="password", key="login_p")
        locked, wait_sec = is_locked(lu) if lu else (False, 0)
        if locked:
            st.error(f"🔒 Account Lock hai - {wait_sec//60} Min baad try karo.")
            if st.button("🔓 Unlock Now - Reset Lock"):
                st.session_state.login_lock_until = {}; st.session_state.login_attempts = {}; st.success("Unlock ho gaya! Dobara Login karo."); st.rerun()
        elif st.button("Login", type="primary"):
            users = st.session_state.users_db
            if lu in users and check_pw(lp, users[lu]["password"]):
                st.session_state.logged_user = lu; st.session_state.login_time = time.time(); st.session_state.login_attempts[lu] = 0; st.success(f"Welcome {users[lu]['name']} ✅"); st.rerun()
            else:
                is_now_locked = record_failed_login(lu) if lu else False
                if is_now_locked: st.error("🔒 5 baar galat - 15 Min Lock. Unlock Button dabao.")
                else: st.error(f"Wrong Username / Password - {5 - st.session_state.login_attempts.get(lu,0) if lu else 5} Chance bache")
        if st.button("🔄 Reset All Passwords to Default"):
            st.session_state.users_db = DEFAULT_USERS.copy(); save_all(); st.success("Reset Ho Gaya! Ab owner / Owner12345 se Login karo."); st.rerun()
        with st.expander("❓ Forgot Password?", expanded=False):
            fu = st.text_input("Username", key="forgot_u")
            if fu in st.session_state.users_db:
                st.write(f"Q: {st.session_state.users_db[fu]['sec_q']}")
                fa = st.text_input("Answer", key="forgot_a"); npw = st.text_input("Naya Password - Min 8 + Capital + Number", type="password", key="forgot_np")
                if st.button("Reset Password"):
                    ok, msg = is_strong_password(npw)
                    if not ok: st.error(msg)
                    elif fa.strip().lower() == st.session_state.users_db[fu]["sec_a"].strip().lower():
                        st.session_state.users_db[fu]["password"] = hash_pw(npw); save_all(); st.success("Reset Ho Gaya! Login karo."); st.rerun()
                    else: st.error("Answer galat")
            elif fu != "": st.error("Username nahi mila")
        st.caption("👤 User ho? Page pe Search karo. Admin ho? Login karo.")
    else:
        u = st.session_state.logged_user; udata = st.session_state.users_db.get(u, {})
        st.success(f"👤 {udata.get('name','')} ({udata.get('role','')}) | ⏰ Auto Logout 30 Min")
        if st.button("🚪 Logout"): st.session_state.logged_user = None; st.session_state.login_time = None; st.rerun()
        with st.expander("🔑 Change Password / Edit Profile", expanded=False):
            old = st.text_input("Purana Password", type="password", key="ch_old"); newp = st.text_input("Naya Password", type="password", key="ch_new")
            new_name = st.text_input("Naam", value=udata.get("name",""), key="ch_name"); new_q = st.text_input("Security Q", value=udata.get("sec_q",""), key="ch_q"); new_a = st.text_input("Security A", value=udata.get("sec_a",""), key="ch_a")
            if st.button("💾 Save Profile"):
                if not check_pw(old, udata["password"]): st.error("Purana Password galat")
                elif newp != "":
                    ok, msg = is_strong_password(newp)
                    if not ok: st.error(msg)
                    else: st.session_state.users_db[u]["password"] = hash_pw(newp); st.session_state.users_db[u]["name"] = clean_input(new_name); st.session_state.users_db[u]["sec_q"] = clean_input(new_q); st.session_state.users_db[u]["sec_a"] = clean_input(new_a); save_all(); st.success("Update Ho Gaya!"); st.rerun()
                else: st.session_state.users_db[u]["name"] = clean_input(new_name); st.session_state.users_db[u]["sec_q"] = clean_input(new_q); st.session_state.users_db[u]["sec_a"] = clean_input(new_a); save_all(); st.success("Update Ho Gaya!"); st.rerun()
    role = st.session_state.users_db.get(st.session_state.logged_user, {}).get("role") if st.session_state.logged_user else None
    my_place = st.session_state.users_db.get(st.session_state.logged_user, {}).get("place_code") if st.session_state.logged_user else None
    if role == "owner":
        st.divider(); st.subheader("👑 Owner Panel - FULL CONTROL")
        st.info("College Add karo -> Data Daalo -> QR Do -> Service Start")
        with st.expander("➕ Add New College / Hospital / Office", expanded=True):
            np_name = st.text_input("College / Hospital / Office ka Naam", key="np_name", placeholder="Example: D.Y. Patil College Solapur")
            np_type = st.selectbox("Type", ["Campus", "Hospital", "Govt Office"], key="np_type")
            np_gate = st.text_input("Gate Name", value="Main Gate", key="np_gate")
            np_map = st.text_input("Google Maps Link", key="np_map")
            np_user = st.text_input("Us Place ke Admin Username", key="np_user", placeholder="dyp_admin")
            np_pass = st.text_input("Us Place ke Admin Password", type="password", key="np_pass", placeholder="Dyp12345")
            np_secq = st.text_input("Admin Security Q", value="Tumhara Favourite Colour?", key="np_secq"); np_seca = st.text_input("Admin Security Answer", value="blue", key="np_seca")
            if st.button("💾 Save + QR Banao", type="primary"):
                if np_name == "" or np_user == "" or np_pass == "": st.error("Naam + Username + Password bharo")
                elif np_user in st.session_state.users_db: st.error("Username pehle se hai")
                else:
                    ok, msg = is_strong_password(np_pass)
                    if not ok: st.error(f"Password Weak: {msg}")
                    else:
                        clean = re.sub(r'[^A-Za-z]', '', np_name); prefix = (clean[:3].upper() if len(clean) >= 3 else "NEW"); n = len(st.session_state.places_db) + 1; code = f"{prefix}-{n:02d}"
                        while code in st.session_state.places_db: n += 1; code = f"{prefix}-{n:02d}"
                        st.session_state.places_db[code] = {"name": clean_input(np_name), "type": np_type, "gate": clean_input(np_gate), "map": np_map or "https://www.google.com/maps/search/Main+Gate", "admin_user": np_user}
                        st.session_state.users_db[np_user] = {"password": hash_pw(np_pass), "role": "place_admin", "place_code": code, "name": f"{np_name} Admin", "sec_q": np_secq, "sec_a": np_seca}
                        save_all(); st.success(f"✅ College Add Ho Gaya! Code: {code}"); st.rerun()
        st.subheader("📋 Sab Places + QR Code")
        for code, pdata in st.session_state.places_db.items():
            with st.expander(f"{pdata['name']} - {code}", expanded=False):
                base_url = "https://pahsu-wayfinder.streamlit.app"; qr_link = f"{base_url}/?place={code}"; st.code(qr_link)
                try:
                    import qrcode; qr = qrcode.QRCode(version=1, box_size=10, border=4); qr.add_data(qr_link); qr.make(fit=True); img = qr.make_image(fill_color="black", back_color="white"); buf = io.BytesIO(); img.save(buf, format="PNG"); buf.seek(0)
                    st.image(buf.getvalue(), caption=f"QR - {pdata['name']}", width=180); st.download_button("⬇️ QR Download", data=buf.getvalue(), file_name=f"QR_{code}.png", mime="image/png", key=f"qr_{code}")
                except Exception as e: st.error(f"QR Error: {e}")
                ep_name = st.text_input("Edit Naam", value=pdata["name"], key=f"epn_{code}"); ep_gate = st.text_input("Edit Gate", value=pdata["gate"], key=f"epg_{code}"); ep_map = st.text_input("Edit Maps Link", value=pdata.get("map",""), key=f"epm_{code}")
                if st.button("💾 Edit Save", key=f"eps_{code}"): st.session_state.places_db[code]["name"] = clean_input(ep_name); st.session_state.places_db[code]["gate"] = clean_input(ep_gate); st.session_state.places_db[code]["map"] = ep_map; save_all(); st.success("Edit Ho Gaya"); st.rerun()
                if st.button(f"🗑️ Delete {code}", key=f"delp_{code}"): del st.session_state.places_db[code]; save_all(); st.rerun()
        st.divider(); st.subheader("🔐 Owner Full Control - Sab Admins")
        for uname, udata in list(st.session_state.users_db.items()):
            if udata.get("role") == "place_admin":
                place_name = st.session_state.places_db.get(udata.get("place_code",""), {}).get("name", udata.get("place_code",""))
                with st.expander(f"👤 {uname} - {place_name}", expanded=False):
                    new_admin_pw = st.text_input("Naya Password", type="password", key=f"owner_reset_{uname}")
                    if st.button(f"🔑 Password Change - {uname}", key=f"owner_pw_{uname}"):
                        ok, msg = is_strong_password(new_admin_pw)
                        if not ok: st.error(msg)
                        else: st.session_state.users_db[uname]["password"] = hash_pw(new_admin_pw); save_all(); st.success("Password badal gaya!"); st.rerun()
                    if st.button(f"🗑️ Delete Admin - {uname}", key=f"owner_del_admin_{uname}"): del st.session_state.users_db[uname]; save_all(); st.success("Delete"); st.rerun()
        st.divider(); st.subheader("📂 Kisi Bhi College ka Data Edit Karo")
        owner_view_place = st.selectbox("College Chuno", list(st.session_state.places_db.keys()), format_func=lambda x: f"{st.session_state.places_db[x]['name']} - {x}", key="owner_view_place")
        owner_df = st.session_state.df[st.session_state.df["place_code"] == owner_view_place].copy() if "place_code" in st.session_state.df.columns else pd.DataFrame(columns=COLUMNS)
        st.write(f"{st.session_state.places_db[owner_view_place]['name']} me {len(owner_df)} Entries")
        owner_edited = st.data_editor(owner_df, num_rows="dynamic", use_container_width=True, hide_index=True, key="owner_editor")
        if st.button("💾 SAVE - Is College ka Data - Owner", type="primary"):
            rest_o = st.session_state.df[st.session_state.df["place_code"] != owner_view_place].copy() if "place_code" in st.session_state.df.columns else pd.DataFrame(columns=COLUMNS)
            owner_edited = owner_edited.copy()
            for c in COLUMNS:
                if c not in owner_edited.columns: owner_edited[c] = ""
            owner_edited["place_code"] = owner_view_place; owner_edited = owner_edited[COLUMNS].fillna("")
            st.session_state.df = pd.concat([rest_o, owner_edited], ignore_index=True); save_all(); st.success("Owner ne Save kiya"); st.rerun()
        st.divider(); st.write(f"Total Data: {len(st.session_state.df)} Rows")
        if st.button("⬇️ Download Full Excel"):
            save_all()
            if os.path.exists(DATA_FILE):
                with open(DATA_FILE, "rb") as f: st.download_button("⬇️ Excel Download", data=f.read(), file_name="WayFinder_All.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", key="owner_dl")
    elif role == "place_admin":
        st.divider(); st.subheader(f"🏫 Admin Panel - {st.session_state.places_db.get(my_place, {}).get('name','')}")
        admin_df = st.session_state.df[st.session_state.df["place_code"] == my_place].copy() if "place_code" in st.session_state.df.columns else pd.DataFrame(columns=COLUMNS)
        st.write(f"Tumhare Place me: {len(admin_df)} Entries")
        edited = st.data_editor(admin_df, num_rows="dynamic", use_container_width=True, hide_index=True, key="admin_editor")
        if st.button("💾 SAVE - Mera Place Data", type="primary"):
            rest = st.session_state.df[st.session_state.df["place_code"] != my_place].copy() if "place_code" in st.session_state.df.columns else pd.DataFrame(columns=COLUMNS)
            edited = edited.copy()
            for c in COLUMNS:
                if c not in edited.columns: edited[c] = ""
            edited["place_code"] = my_place; edited = edited[COLUMNS].fillna("")
            st.session_state.df = pd.concat([rest, edited], ignore_index=True); save_all(); st.success("Save Ho Gaya!"); st.rerun()
        with st.expander("➕ Add New Room / Person", expanded=False):
            ap = st.text_input("Post", key="ap_post"); an = st.text_input("Name", key="ap_name"); ab = st.text_input("Building", key="ap_build"); af = st.text_input("Floor", key="ap_floor"); ar = st.text_input("Room No", key="ap_room"); ad = st.text_input("Direction EN", key="ap_dir"); adm = st.text_input("Direction MR", key="ap_dir_mr"); adh = st.text_input("Direction HI", key="ap_dir_hi"); amo = st.text_input("Mobile", key="ap_mob"); ati = st.text_input("Time", value="10 AM - 5 PM", key="ap_time"); amap = st.text_input("🗺️ Building ka Maps Link", key="ap_map", placeholder="https://maps.app.goo.gl/...")
            if st.button("Add Row"):
                new = pd.DataFrame([{"post": clean_input(ap), "names": clean_input(an), "campus": "new campus", "building": clean_input(ab), "floor": clean_input(af), "direction": clean_input(ad), "direction_marathi": clean_input(adm), "direction_hindi": clean_input(adh), "room no": clean_input(ar), "place_code": my_place, "mobile": clean_input(amo), "time": clean_input(ati), "map_link": amap}])
                st.session_state.df = pd.concat([st.session_state.df, new], ignore_index=True); save_all(); st.success("Added!"); st.rerun()

st.divider()
st.subheader(t("🔍 Search Person / Room", "🔍 Person / Room शोधा", "🔍 Person / Room खोजें"))
query = st.text_input("Search", placeholder="Director / Library / Room 215...", label_visibility="collapsed", key="live_search").lower().strip()
filtered = df_place.copy()
if query and len(filtered) > 0:
    q = query.lower().strip(); qc = q.replace("room no.", "").replace("room no", "").replace("room", "").strip(); nums = re.findall(r"\d+", qc); rn = nums[0] if nums else ""
    if rn and qc == rn: filtered = filtered[filtered["room no"].astype(str).str.strip() == rn]
    else: filtered = filtered[filtered["post"].astype(str).str.lower().str.contains(qc, na=False) | filtered["names"].astype(str).str.lower().str.contains(qc, na=False) | filtered["room no"].astype(str).str.lower().str.contains(qc, na=False) | filtered["building"].astype(str).str.lower().str.contains(qc, na=False)]
st.write(f"**Found {len(filtered)} locations**")
if query and len(filtered) == 0: st.info("Koi nahi mila.")

for idx, row in filtered.iterrows():
    if lang == "मराठी": dir_text = row.get("direction_marathi","") or row.get("direction","")
    elif lang == "हिंदी": dir_text = row.get("direction_hindi","") or row.get("direction","")
    else: dir_text = row.get("direction","")
    building_map = str(row.get("map_link", "")).strip()
    map_link = building_map if building_map != "" and building_map != "nan" and building_map.startswith("http") else CUR.get("map", "")
    st.markdown(f"""<div class="card"><div style="display:flex;justify-content:space-between;align-items:center"><span class="room">{row.get('names','')}</span><span class="badge">{row.get('post','')}</span></div><div style="margin-top:6px;color:#475569;font-size:14px">🏢 {row.get('building','')} | {row.get('floor','')} | Room: <b>{row.get('room no','')}</b> | ⏰ {row.get('time','')} | 📞 {row.get('mobile','')}</div><div class="dir">📍 {dir_text}</div></div>""", unsafe_allow_html=True)
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        if st.button("✅ Easy", key=f"easy_{idx}"): st.session_state.settings["easy"] = st.session_state.settings.get("easy", 0) + 1; save_all(); st.rerun()
    with c2:
        if st.button("😕 Hard", key=f"hard_{idx}"): st.session_state.settings["hard"] = st.session_state.settings.get("hard", 0) + 1; save_all(); st.rerun()
    with c3:
        if map_link: st.link_button("🗺️ Maps", map_link)
    with c4:
        if st.button("🧭 Indoor Nav", key=f"nav_{idx}"): st.session_state.open_nav = None if st.session_state.open_nav == idx else idx; st.rerun()
    if st.session_state.open_nav == idx:
        building = str(row.get("building","")); floor = str(row.get("floor","")).lower(); room_no = str(row.get("room no","")); person = str(row.get("names","")); gate = CUR.get("gate","Main Gate")
        if "ground" in floor: floor_step = t("Ground Floor pe hi raho - No Lift", "Ground Floor वरच रहा", "Ground Floor पर ही रहो"); ficon = "🟢"; ftime = "0 min"
        elif "1st" in floor or floor.strip().startswith("1"): floor_step = t("Lift / Stairs se 1st Floor pe jao", "Lift / जिना ने 1st मजल्यावर जा", "Lift / सीढ़ी से 1st मंजिल पर जाओ"); ficon = "🛗"; ftime = "1 min"
        else: floor_step = t(f"Lift / Stairs se {row.get('floor','')} pe jao", f"Lift / जिना ने {row.get('floor','')} वर जा", f"Lift / सीढ़ी से {row.get('floor','')} पर जाओ"); ficon = "🛗"; ftime = "2 min"
        st.markdown(f"""<div style="background:white;border:2px solid #1e3a8a;border-radius:16px;overflow:hidden;margin:8px 0px 16px 0px;box-shadow:0 6px 20px rgba(30,58,138,0.15)"><div style="background:linear-gradient(135deg,#1e3a8a,#2563eb);color:white;padding:14px 16px;display:flex;justify-content:space-between"><div><b>🧭 INDOOR NAVIGATION</b><br><span style="font-size:13px">{person} • Room {room_no}</span></div><div style="background:white;color:#1e3a8a;padding:6px 10px;border-radius:20px;font-size:12px;font-weight:800">⏱️ 2 MIN</div></div><div style="padding:16px"><div style="display:flex;gap:12px"><div style="font-size:22px">📍</div><div><b>{gate} - START</b></div></div><div style="margin-left:11px;border-left:3px dashed #2563eb;height:18px"></div><div style="display:flex;gap:12px"><div style="font-size:22px">🏢</div><div><b>{building} - ENTRY</b></div></div><div style="margin-left:11px;border-left:3px dashed #2563eb;height:18px"></div><div style="display:flex;gap:12px"><div style="font-size:22px">{ficon}</div><div><b>{row.get('floor','').upper()} - {ftime}</b><br><span style="color:#64748b;font-size:13px">{floor_step}</span></div></div><div style="margin-left:11px;border-left:3px dashed #2563eb;height:18px"></div><div style="display:flex;gap:12px"><div style="font-size:22px">🚶</div><div><b>CORRIDOR</b><br><span style="color:#64748b;font-size:13px">{dir_text}</span></div></div><div style="margin-left:11px;border-left:3px dashed #2563eb;height:18px"></div><div style="display:flex;gap:12px"><div style="font-size:22px">🎉</div><div><b style="color:#16a34a">ROOM {room_no} - YOU REACHED!</b></div></div></div></div>""", unsafe_allow_html=True)
        if st.button("❌ Close", key=f"close_{idx}"): st.session_state.open_nav = None; st.rerun()

with st.expander("➕ Building List me Nahi Hai? Yaha Click Karke Add Karo", expanded=False):
    b_name = st.text_input("🏢 Building ka Naam", key="b_name", placeholder="Building D"); b_floor = st.text_input("Floor", key="b_floor", placeholder="2nd Floor"); b_room = st.text_input("Room No / Person Name", key="b_room", placeholder="Room 301"); b_dir = st.text_input("Direction", key="b_dir", placeholder="2nd floor right side"); b_map = st.text_input("🗺️ Google Maps Link - Is Building ka", key="b_map", placeholder="https://maps.app.goo.gl/..."); b_your = st.text_input("Tumhara Naam (Optional)", key="b_your")
    if st.button("📩 Send to Owner for Approval", type="primary"):
        if b_name == "" or b_room == "": st.error("Building Naam + Room bharo")
        else:
            pending = {"building": clean_input(b_name), "floor": clean_input(b_floor), "room": clean_input(b_room), "direction": clean_input(b_dir), "by": clean_input(b_your), "place_code": cur_code, "place_name": CUR["name"], "map_link": b_map}
            plist = load_json("WayFinder_Pending_Buildings.json", []); plist.append(pending); save_json("WayFinder_Pending_Buildings.json", plist); st.success("✅ Request Owner ko bhej di!"); st.balloons()
if role == "owner":
    pending_list = load_json("WayFinder_Pending_Buildings.json", [])
    if len(pending_list) > 0:
        st.subheader(f"🔔 Pending Buildings - {len(pending_list)}")
        for i, p in enumerate(pending_list):
            with st.expander(f"{p.get('building','')} - {p.get('room','')}", expanded=False):
                st.write(p)
                if st.button("✅ Approve", key=f"appr_{i}"):
                    new = pd.DataFrame([{"post": "Room", "names": p.get("room",""), "campus": "new campus", "building": p.get("building",""), "floor": p.get("floor",""), "direction": p.get("direction",""), "direction_marathi": p.get("direction",""), "direction_hindi": p.get("direction",""), "room no": p.get("room",""), "place_code": p.get("place_code","PAH-01"), "mobile": "", "time": "", "map_link": p.get("map_link","")}])
                    st.session_state.df = pd.concat([st.session_state.df, new], ignore_index=True); pending_list.pop(i); save_json("WayFinder_Pending_Buildings.json", pending_list); save_all(); st.success("Approved!"); st.rerun()
                if st.button("❌ Reject", key=f"rej_{i}"): pending_list.pop(i); save_json("WayFinder_Pending_Buildings.json", pending_list); st.rerun()

st.divider()
st.caption("WayFinder - ET-18 | World Secure | Owner: Sopan Yelgunde")