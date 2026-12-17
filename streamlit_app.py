import streamlit as st
import pandas as pd
import re, os, json, hashlib, io
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

# ============ CONFIG ============
st.set_page_config(page_title="WayFinder - Professional", page_icon="📍", layout="centered", initial_sidebar_state="collapsed")
DATA_FILE = "WayFinder_Data.xlsx"
PLACES_FILE = "WayFinder_Places.json"
USERS_FILE = "WayFinder_Users.json"
SETTINGS_FILE = "WayFinder_Settings.json"

def hash_pw(pw): return hashlib.sha256(str(pw).encode()).hexdigest()
def check_pw(pw, h): return hashlib.sha256(str(pw).encode()).hexdigest() == h

# ============ DEFAULT DATA ============
DEFAULT_PLACES = {
    "PAH-01": {"name": "P.A.H. Solapur University", "type": "Campus", "gate": "Main Gate, Solapur", "map": "https://www.google.com/maps/search/P.A.H.+Solapur+University", "admin_user": "pah_admin"},
    "HOSP-01": {"name": "Civil Hospital Solapur", "type": "Hospital", "gate": "Hospital Main Gate", "map": "https://www.google.com/maps/search/Civil+Hospital+Solapur", "admin_user": "hosp_admin"},
    "OFF-01": {"name": "Collector Office Solapur", "type": "Govt Office", "gate": "Office Main Gate", "map": "https://www.google.com/maps/search/Collector+Office+Solapur", "admin_user": "off_admin"},
}
DEFAULT_USERS = {
    "owner": {"password": hash_pw("owner123"), "role": "owner", "place_code": "ALL", "name": "Company Owner - Sopan", "sec_q": "Tumhara Favourite Colour?", "sec_a": "blue"},
    "pah_admin": {"password": hash_pw("pah123"), "role": "place_admin", "place_code": "PAH-01", "name": "PAH College Admin", "sec_q": "Tumhara Favourite Colour?", "sec_a": "blue"},
    "hosp_admin": {"password": hash_pw("hosp123"), "role": "place_admin", "place_code": "HOSP-01", "name": "Hospital Admin", "sec_q": "Tumhara Favourite Colour?", "sec_a": "blue"},
    "off_admin": {"password": hash_pw("off123"), "role": "place_admin", "place_code": "OFF-01", "name": "Office Admin", "sec_q": "Tumhara Favourite Colour?", "sec_a": "blue"},
}
DEFAULT_DATA = [
    {"post": "Director", "names": "Dr. Sample Director", "campus": "new campus", "building": "Building A", "floor": "2nd Floor", "direction": "2nd floor right side last cabin", "direction_marathi": "2nd मजला उजवीकडे शेवटची केबिन", "direction_hindi": "2nd मंजिल दाईं ओर आखिरी केबिन", "room no": "215", "place_code": "PAH-01", "mobile": "", "time": "10 AM - 5 PM"},
    {"post": "HOD", "names": "Dr. Sample HOD", "campus": "new campus", "building": "Building A", "floor": "2nd Floor", "direction": "2nd floor right side", "direction_marathi": "2nd मजला उजवीकडे", "direction_hindi": "2nd मंजिल दाईं ओर", "room no": "232", "place_code": "PAH-01", "mobile": "", "time": "10 AM - 5 PM"},
    {"post": "Library", "names": "Central Library", "campus": "new campus", "building": "Building C", "floor": "Ground Floor", "direction": "Near reading hall", "direction_marathi": "वाचन कक्षाजवळ", "direction_hindi": "रीडिंग हॉल के पास", "room no": "101", "place_code": "PAH-01", "mobile": "", "time": "9 AM - 6 PM"},
    {"post": "Doctor", "names": "Dr. Sample Doctor", "campus": "hospital", "building": "Ward A", "floor": "2nd Floor", "direction": "2nd floor right side", "direction_marathi": "2nd मजला उजवीकडे", "direction_hindi": "2nd मंजिल दाईं ओर", "room no": "201", "place_code": "HOSP-01", "mobile": "", "time": "9 AM - 1 PM"},
    {"post": "OPD", "names": "OPD Counter", "campus": "hospital", "building": "Ward A", "floor": "Ground Floor", "direction": "Straight from entrance", "direction_marathi": "प्रवेशद्वारातून सरळ", "direction_hindi": "प्रवेशद्वार से सीधे", "room no": "10", "place_code": "HOSP-01", "mobile": "", "time": "9 AM - 5 PM"},
    {"post": "Officer", "names": "Sample Officer", "campus": "office", "building": "Block A", "floor": "2nd Floor", "direction": "2nd floor left side", "direction_marathi": "2nd मजला डावीकडे", "direction_hindi": "2nd मंजिल बाईं ओर", "room no": "205", "place_code": "OFF-01", "mobile": "", "time": "10 AM - 5 PM"},
]
COLUMNS = ["post", "names", "campus", "building", "floor", "direction", "direction_marathi", "direction_hindi", "room no", "place_code", "mobile", "time"]
EXCEL_HEADERS = ["Post", "Name", "Campus", "Building", "Floor", "Direction EN", "Direction MR", "Direction HI", "Room No", "Place Code", "Mobile", "Time"]
COLUMN_WIDTHS = [14, 22, 14, 14, 13, 30, 30, 30, 10, 10, 13, 13]

# ============ LOAD / SAVE ============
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
if "users_db" not in st.session_state: st.session_state.users_db = load_json(USERS_FILE, DEFAULT_USERS)
if "settings" not in st.session_state:
    st.session_state.settings = {"app_title": "WayFinder", "app_tagline": "One QR for Full Building - Campus + Hospital + Office", "code_no": "ET-18", "easy": 128, "hard": 4}
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f: st.session_state.settings.update(json.load(f))
        except: pass

def save_all():
    save_json(PLACES_FILE, st.session_state.places_db)
    save_json(USERS_FILE, st.session_state.users_db)
    save_json(SETTINGS_FILE, st.session_state.settings)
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
                c = ws.cell(row=r_idx, column=col_idx, value=str(row.get(col, "")))
                c.font = cf; c.alignment = ca; c.border = tb
                if r_idx % 2 == 0: c.fill = af
            ws.row_dimensions[r_idx].height = 22
        for i, w in enumerate(COLUMN_WIDTHS, start=1): ws.column_dimensions[get_column_letter(i)].width = w
        ws.auto_filter.ref = f"A1:{get_column_letter(len(EXCEL_HEADERS))}{max(2, len(df_to_save)+1)}"; ws.freeze_panes = "A2"
        wb.save(DATA_FILE)
    except Exception as e: print(e)

def load_df():
    if os.path.exists(DATA_FILE):
        try:
            df = pd.read_excel(DATA_FILE, dtype=str).fillna("")
            rm = {"Post": "post", "Name": "names", "Campus": "campus", "Building": "building", "Floor": "floor", "Direction EN": "direction", "Direction MR": "direction_marathi", "Direction HI": "direction_hindi", "Room No": "room no", "Place Code": "place_code", "Mobile": "mobile", "Time": "time"}
            df = df.rename(columns={k: v for k, v in rm.items() if k in df.columns})
            if len(df) > 0 and "post" in df.columns:
                for c in COLUMNS:
                    if c not in df.columns: df[c] = ""
                return df[COLUMNS]
        except: pass
    return pd.DataFrame(DEFAULT_DATA)
if "df" not in st.session_state: st.session_state.df = load_df()
if "open_nav" not in st.session_state: st.session_state.open_nav = None
if "logged_user" not in st.session_state: st.session_state.logged_user = None

# Current Place from QR ?place=PAH-01
try:
    params = st.query_params
    cur_code = params.get("place", "PAH-01")
    if cur_code not in st.session_state.places_db: cur_code = "PAH-01"
except: cur_code = "PAH-01"
CUR = st.session_state.places_db[cur_code]
df_all = st.session_state.df
# User sirf us Place ka Data dekhega jiska QR scan kiya
df_place = df_all[df_all["place_code"] == cur_code].copy() if "place_code" in df_all.columns else df_all.copy()

# ============ CSS ============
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

# ============ HEADER ============
lang = st.radio("Language", ["English", "मराठी", "हिंदी"], horizontal=True, label_visibility="collapsed")
def t(en, mr, hi):
    if lang == "मराठी": return mr
    if lang == "हिंदी": return hi
    return en

st.markdown(f'<div class="big-title">📍 WayFinder</div>', unsafe_allow_html=True)
st.markdown(f'<div class="big-sub">{CUR["name"]} | {CUR["type"]} | Code: {cur_code}</div>', unsafe_allow_html=True)
st.markdown(f"""<div class="hero"><b>{t('1 QR = Full Building. Scan -> Search -> Reach in 30 Sec. No App Download.','1 QR = पूर्ण Building. Scan -> Search -> 30 सेकंदात पोहोचा.','1 QR = पूरा Building. Scan -> Search -> 30 सेकंड में पहुंचो.')}</b><br>✅ Mobile + Laptop | ✅ Marathi + Hindi + English | ✅ Campus + Hospital + Office</div>""", unsafe_allow_html=True)
cA, cB, cC = st.columns(3)
with cA: st.metric("📍 Locations", len(df_place))
with cB: st.metric("🏢 Buildings", df_place["building"].nunique() if len(df_place) > 0 else 0)
with cC: st.metric("👍 Easy", st.session_state.settings.get("easy", 0))
st.caption(f"📍 You are at: {CUR['name']} - {CUR['gate']} | 🔒 Secure - Only this place data is shown")

# ============ SIDEBAR - LOGIN / FORGOT / ADMIN ============
with st.sidebar:
    st.header("⚙️ Menu")
    # --- LOGIN ---
    if st.session_state.logged_user is None:
        st.subheader("🔐 Login - Admin / Owner")
        lu = st.text_input("👤 Username", key="login_u")
        lp = st.text_input("🔑 Password", type="password", key="login_p")
        if st.button("Login", type="primary"):
            users = st.session_state.users_db
            if lu in users and check_pw(lp, users[lu]["password"]):
                st.session_state.logged_user = lu
                st.success(f"Welcome {users[lu]['name']} ✅")
                st.rerun()
            else:
                st.error("Wrong Username / Password")
        # Forgot Password
        with st.expander("❓ Forgot Password?", expanded=False):
            st.caption("Security Question se Password Reset karo - Bina Owner ke")
            fu = st.text_input("Username", key="forgot_u")
            if fu in st.session_state.users_db:
                st.write(f"Q: {st.session_state.users_db[fu]['sec_q']}")
                fa = st.text_input("Answer", key="forgot_a")
                npw = st.text_input("Naya Password", type="password", key="forgot_np")
                if st.button("Reset Password"):
                    if fa.strip().lower() == st.session_state.users_db[fu]["sec_a"].strip().lower() and npw != "":
                        st.session_state.users_db[fu]["password"] = hash_pw(npw)
                        save_all(); st.success("Password Reset Ho Gaya! Ab Login karo."); st.rerun()
                    else: st.error("Answer galat hai ya Password khali hai")
            elif fu != "": st.error("Username nahi mila")
        # Change Password - Login ke baad bhi yahi se
        st.divider()
        st.caption("👤 User ho? Neeche Search karo. Admin ho? Upar Login karo.")
    else:
        u = st.session_state.logged_user
        udata = st.session_state.users_db.get(u, {})
        st.success(f"👤 Logged in: {udata.get('name','')} ({udata.get('role','')})")
        if st.button("🚪 Logout"):
            st.session_state.logged_user = None; st.rerun()
        # Change Password - Logged in user ke liye
        with st.expander("🔑 Change Password / Edit Profile", expanded=False):
            old = st.text_input("Purana Password", type="password", key="ch_old")
            newp = st.text_input("Naya Password", type="password", key="ch_new")
            new_name = st.text_input("Apna Naam Edit Karo", value=udata.get("name",""), key="ch_name")
            new_q = st.text_input("Security Question", value=udata.get("sec_q",""), key="ch_q")
            new_a = st.text_input("Security Answer", value=udata.get("sec_a",""), key="ch_a")
            if st.button("💾 Save Profile"):
                if check_pw(old, udata["password"]):
                    if newp != "": st.session_state.users_db[u]["password"] = hash_pw(newp)
                    st.session_state.users_db[u]["name"] = new_name
                    st.session_state.users_db[u]["sec_q"] = new_q
                    st.session_state.users_db[u]["sec_a"] = new_a
                    save_all(); st.success("Profile Update Ho Gaya!"); st.rerun()
                else: st.error("Purana Password galat hai")

    # --- ADMIN PANEL ---
    role = st.session_state.users_db.get(st.session_state.logged_user, {}).get("role") if st.session_state.logged_user else None
    my_place = st.session_state.users_db.get(st.session_state.logged_user, {}).get("place_code") if st.session_state.logged_user else None

    if role == "owner":
        st.divider(); st.subheader("👑 Owner Panel - Company Owner")
        st.info("Tum Sab Places dekh / badal sakte ho")
        # Add New Place
        with st.expander("➕ Add New College / Hospital / Office", expanded=True):
            np_name = st.text_input("Place ka Naam", key="np_name")
            np_type = st.selectbox("Type", ["Campus", "Hospital", "Govt Office"], key="np_type")
            np_gate = st.text_input("Gate Name", value="Main Gate", key="np_gate")
            np_map = st.text_input("Google Maps Link", key="np_map")
            np_user = st.text_input("Us Place ke Admin Username", key="np_user")
            np_pass = st.text_input("Us Place ke Admin Password", type="password", key="np_pass")
            np_secq = st.text_input("Admin Security Q", value="Tumhara Favourite Colour?", key="np_secq")
            np_seca = st.text_input("Admin Security Answer", value="blue", key="np_seca")
            if st.button("💾 Save + QR Banao", type="primary"):
                if np_name == "" or np_user == "" or np_pass == "":
                    st.error("Naam + Username + Password bharo")
                elif np_user in st.session_state.users_db:
                    st.error("Ye Username pehle se hai, dusra rakho")
                else:
                    clean = re.sub(r'[^A-Za-z]', '', np_name)
                    prefix = (clean[:3].upper() if len(clean) >= 3 else "NEW")
                    n = len(st.session_state.places_db) + 1
                    code = f"{prefix}-{n:02d}"
                    while code in st.session_state.places_db:
                        n += 1; code = f"{prefix}-{n:02d}"
                    st.session_state.places_db[code] = {"name": np_name, "type": np_type, "gate": np_gate, "map": np_map or "https://www.google.com/maps/search/Main+Gate", "admin_user": np_user}
                    st.session_state.users_db[np_user] = {"password": hash_pw(np_pass), "role": "place_admin", "place_code": code, "name": f"{np_name} Admin", "sec_q": np_secq, "sec_a": np_seca}
                    save_all(); st.success(f"✅ Place Add Ho Gaya! Code: {code}"); st.session_state["last_code"] = code; st.rerun()
        # All Places + QR
        st.subheader("📋 Sab Places + QR Code")
        for code, pdata in st.session_state.places_db.items():
            with st.expander(f"{pdata['name']} - {code}", expanded=False):
                base_url = "https://pahsu-wayfinder.streamlit.app"
                qr_link = f"{base_url}/?place={code}"
                st.code(qr_link)
                try:
                    import qrcode
                    qr = qrcode.QRCode(version=1, box_size=10, border=4); qr.add_data(qr_link); qr.make(fit=True)
                    img = qr.make_image(fill_color="black", back_color="white")
                    buf = io.BytesIO(); img.save(buf, format="PNG"); buf.seek(0)
                    st.image(buf.getvalue(), caption=f"QR - {pdata['name']}", width=180)
                    st.download_button("⬇️ QR Download", data=buf.getvalue(), file_name=f"QR_{code}.png", mime="image/png", key=f"qr_{code}")
                except Exception as e: st.error(f"QR Error: {e}")
                # Edit Place
                ep_name = st.text_input("Edit Naam", value=pdata["name"], key=f"epn_{code}")
                ep_gate = st.text_input("Edit Gate", value=pdata["gate"], key=f"epg_{code}")
                if st.button("💾 Edit Save", key=f"eps_{code}"):
                    st.session_state.places_db[code]["name"] = ep_name; st.session_state.places_db[code]["gate"] = ep_gate; save_all(); st.success("Edit Ho Gaya"); st.rerun()
                if st.button(f"🗑️ Delete {code}", key=f"delp_{code}"):
                    del st.session_state.places_db[code]; save_all(); st.rerun()
        st.divider(); st.subheader("📊 All Data - Owner - Sab Places")
        view_df = st.session_state.df.copy()
        st.write(f"Total: {len(view_df)} Rows")
        if st.button("⬇️ Download Full Excel"):
            save_all()
            if os.path.exists(DATA_FILE):
                with open(DATA_FILE, "rb") as f: st.download_button("⬇️ Excel Download", data=f.read(), file_name="WayFinder_All.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", key="owner_dl")

    elif role == "place_admin":
        st.divider(); st.subheader(f"🏫 Admin Panel - {st.session_state.places_db.get(my_place, {}).get('name','')}")
        st.info("Tum Sirf Apne Place ka Data badal sakte ho")
        # Admin ka Data - Sirf uske Place ka
        admin_df = st.session_state.df[st.session_state.df["place_code"] == my_place].copy() if "place_code" in st.session_state.df.columns else pd.DataFrame(columns=COLUMNS)
        st.write(f"Tumhare Place me: {len(admin_df)} Entries")
        # Edit Table
        edited = st.data_editor(admin_df, num_rows="dynamic", use_container_width=True, hide_index=True, key="admin_editor")
        if st.button("💾 SAVE - Mera Place Data", type="primary"):
            # Purane Place ka Data hatake Naya daalo, Dusre Place ka Data mat chhedo
            rest = st.session_state.df[st.session_state.df["place_code"] != my_place].copy() if "place_code" in st.session_state.df.columns else pd.DataFrame(columns=COLUMNS)
            edited = edited.copy()
            for c in COLUMNS:
                if c not in edited.columns: edited[c] = ""
            edited["place_code"] = my_place
            edited = edited[COLUMNS].fillna("")
            st.session_state.df = pd.concat([rest, edited], ignore_index=True)
            save_all(); st.success("✅ Save Ho Gaya! Refresh pe bhi rahega"); st.rerun()
        # Add New Entry Form
        with st.expander("➕ Add New Room / Person", expanded=False):
            ap = st.text_input("Post", key="ap_post"); an = st.text_input("Name", key="ap_name")
            ab = st.text_input("Building", key="ap_build"); af = st.text_input("Floor", key="ap_floor")
            ar = st.text_input("Room No", key="ap_room"); ad = st.text_input("Direction EN", key="ap_dir")
            adm = st.text_input("Direction MR", key="ap_dir_mr"); adh = st.text_input("Direction HI", key="ap_dir_hi")
            amo = st.text_input("Mobile", key="ap_mob"); ati = st.text_input("Time", value="10 AM - 5 PM", key="ap_time")
            if st.button("Add Row"):
                new = pd.DataFrame([{"post": ap, "names": an, "campus": "new campus", "building": ab, "floor": af, "direction": ad, "direction_marathi": adm, "direction_hindi": adh, "room no": ar, "place_code": my_place, "mobile": amo, "time": ati}])
                st.session_state.df = pd.concat([st.session_state.df, new], ignore_index=True); save_all(); st.success("Added!"); st.rerun()

# ============ ADD BUILDING - USER STANDS IN BUILDING ============
st.divider()
st.subheader(t("🏢 Building Yaha Nahi Hai? Add Karo", "🏢 Building इथे नाही? Add करा", "🏢 Building यहाँ नहीं है? Add करो"))
st.caption(t("Agar tum kisi Building ke saamne khade ho aur wo List me nahi hai, toh yaha se Add karo. Owner Approve karega.", "जर तुम्ही Building समोर उभे असाल आणि ती List मध्ये नसेल, तर इथून Add करा.", "अगर तुम किसी Building के सामने खड़े हो और वो List में नहीं है, तो यहाँ से Add करो."))
with st.expander("➕ Add New Building - Main Yaha Khada Hu", expanded=False):
    b_name = st.text_input("🏢 Building ka Naam - Example: Building D / New Block", key="b_name")
    b_floor = st.text_input("Floor - Example: 2nd Floor", key="b_floor")
    b_room = st.text_input("Room No / Person Name", key="b_room")
    b_dir = st.text_input("Direction - Kaise Pahuche?", placeholder="Example: 2nd floor right side, lift ke paas", key="b_dir")
    b_your = st.text_input("Tumhara Naam (Optional)", key="b_your")
    b_note = st.text_input("Note - Kya hai is Building me?", key="b_note")
    if st.button("📩 Send to Owner for Approval", type="primary"):
        if b_name == "" or b_room == "":
            st.error("Building Naam + Room / Person bharo")
        else:
            pending = {"building": b_name, "floor": b_floor, "room": b_room, "direction": b_dir, "by": b_your, "note": b_note, "place_code": cur_code, "place_name": CUR["name"]}
            plist = load_json("WayFinder_Pending_Buildings.json", [])
            plist.append(pending); save_json("WayFinder_Pending_Buildings.json", plist)
            st.success(f"✅ Request Owner ko bhej di! Owner Approve karega toh '{b_name}' sabko dikhne lagega. Thank You!")
            st.balloons()
# Owner ko Pending Buildings dikhao
if role == "owner":
    pending_list = load_json("WayFinder_Pending_Buildings.json", [])
    if len(pending_list) > 0:
        st.subheader(f"🔔 Pending Buildings - {len(pending_list)} Requests")
        for i, p in enumerate(pending_list):
            with st.expander(f"{p.get('building','')} - {p.get('room','')} - From {p.get('place_name','')}", expanded=False):
                st.write(p)
                if st.button("✅ Approve - Add Karo", key=f"appr_{i}"):
                    new = pd.DataFrame([{"post": "Room", "names": p.get("room",""), "campus": "new campus", "building": p.get("building",""), "floor": p.get("floor",""), "direction": p.get("direction",""), "direction_marathi": p.get("direction",""), "direction_hindi": p.get("direction",""), "room no": p.get("room",""), "place_code": p.get("place_code","PAH-01"), "mobile": "", "time": ""}])
                    st.session_state.df = pd.concat([st.session_state.df, new], ignore_index=True)
                    pending_list.pop(i); save_json("WayFinder_Pending_Buildings.json", pending_list); save_all(); st.success("Approved!"); st.rerun()
                if st.button("❌ Reject", key=f"rej_{i}"):
                    pending_list.pop(i); save_json("WayFinder_Pending_Buildings.json", pending_list); st.rerun()

# ============ SEARCH ============
st.divider()
st.subheader(t("🔍 Search Person / Room", "🔍 Person / Room शोधा", "🔍 Person / Room खोजें"))
query = st.text_input("Search", placeholder="Director / Library / Room 215...", label_visibility="collapsed", key="live_search").lower().strip()
filtered = df_place.copy()
if query and len(filtered) > 0:
    q = query.lower().strip(); qc = q.replace("room no.", "").replace("room no", "").replace("room", "").strip()
    nums = re.findall(r"\d+", qc); rn = nums[0] if nums else ""
    if rn and qc == rn:
        filtered = filtered[filtered["room no"].astype(str).str.strip() == rn]
    else:
        filtered = filtered[filtered["post"].astype(str).str.lower().str.contains(qc, na=False) | filtered["names"].astype(str).str.lower().str.contains(qc, na=False) | filtered["room no"].astype(str).str.lower().str.contains(qc, na=False) | filtered["building"].astype(str).str.lower().str.contains(qc, na=False)]
st.write(f"**Found {len(filtered)} locations in {CUR['name']}**")
if query and len(filtered) == 0: st.info("Koi nahi mila. Text mita ke dobara likho.")

# ============ CARDS + INDOOR NAV NEW STYLE ============
for idx, row in filtered.iterrows():
    if lang == "मराठी": dir_text = row.get("direction_marathi","") or row.get("direction","")
    elif lang == "हिंदी": dir_text = row.get("direction_hindi","") or row.get("direction","")
    else: dir_text = row.get("direction","")
    map_link = CUR.get("map","")
    st.markdown(f"""
    <div class="card">
        <div style="display:flex;justify-content:space-between;align-items:center"><span class="room">{row.get('names','')}</span><span class="badge">{row.get('post','')}</span></div>
        <div style="margin-top:6px;color:#475569;font-size:14px">🏢 {row.get('building','')} | {row.get('floor','')} | Room: <b>{row.get('room no','')}</b> | ⏰ {row.get('time','')} | 📞 {row.get('mobile','')}</div>
        <div class="dir">📍 {dir_text}</div>
    </div>
    """, unsafe_allow_html=True)
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        if st.button("✅ Easy", key=f"easy_{idx}"):
            st.session_state.settings["easy"] = st.session_state.settings.get("easy", 0) + 1; save_all(); st.rerun()
    with c2:
        if st.button("😕 Hard", key=f"hard_{idx}"):
            st.session_state.settings["hard"] = st.session_state.settings.get("hard", 0) + 1; save_all(); st.rerun()
    with c3:
        if map_link: st.link_button("🗺️ Maps", map_link)
    with c4:
        if st.button("🧭 Indoor Nav", key=f"nav_{idx}"):
            st.session_state.open_nav = None if st.session_state.open_nav == idx else idx; st.rerun()
    if st.session_state.open_nav == idx:
        building = str(row.get("building","")); floor = str(row.get("floor","")).lower(); room_no = str(row.get("room no","")); person = str(row.get("names","")); gate = CUR.get("gate","Main Gate")
        if "ground" in floor: floor_step = t("Ground Floor pe hi raho - No Lift", "Ground Floor वरच रहा", "Ground Floor पर ही रहो"); ficon = "🟢"; ftime = "0 min"
        elif "1st" in floor or floor.strip().startswith("1"): floor_step = t("Lift / Stairs se 1st Floor pe jao", "Lift / जिना ने 1st मजल्यावर जा", "Lift / सीढ़ी से 1st मंजिल पर जाओ"); ficon = "🛗"; ftime = "1 min"
        else: floor_step = t(f"Lift / Stairs se {row.get('floor','')} pe jao", f"Lift / जिना ने {row.get('floor','')} वर जा", f"Lift / सीढ़ी से {row.get('floor','')} पर जाओ"); ficon = "🛗"; ftime = "2 min"
        st.markdown(f"""
        <div style="background:white;border:2px solid #1e3a8a;border-radius:16px;overflow:hidden;margin:8px 0px 16px 0px;box-shadow:0 6px 20px rgba(30,58,138,0.15)">
            <div style="background:linear-gradient(135deg,#1e3a8a,#2563eb);color:white;padding:14px 16px;display:flex;justify-content:space-between"><div><b>🧭 INDOOR NAVIGATION</b><br><span style="font-size:13px">{person} • Room {room_no}</span></div><div style="background:white;color:#1e3a8a;padding:6px 10px;border-radius:20px;font-size:12px;font-weight:800">⏱️ 2 MIN</div></div>
            <div style="padding:16px">
                <div style="display:flex;gap:12px"><div style="font-size:22px">📍</div><div><b>{gate} - START</b><br><span style="color:#64748b;font-size:13px">{t('Entry lo','Entry घ्या','Entry लो')}</span></div></div>
                <div style="margin-left:11px;border-left:3px dashed #2563eb;height:18px"></div>
                <div style="display:flex;gap:12px"><div style="font-size:22px">🏢</div><div><b>{building} - ENTRY</b><br><span style="color:#64748b;font-size:13px">{t('Seedha Building ki taraf jao','सरळ Building कडे जा','सीधे Building की तरफ जाओ')}</span></div></div>
                <div style="margin-left:11px;border-left:3px dashed #2563eb;height:18px"></div>
                <div style="display:flex;gap:12px"><div style="font-size:22px">{ficon}</div><div><b>{row.get('floor','').upper()} - {ftime}</b><br><span style="color:#64748b;font-size:13px">{floor_step}</span></div></div>
                <div style="margin-left:11px;border-left:3px dashed #2563eb;height:18px"></div>
                <div style="display:flex;gap:12px"><div style="font-size:22px">🚶</div><div><b>CORRIDOR</b><br><span style="color:#64748b;font-size:13px">{dir_text}</span></div></div>
                <div style="margin-left:11px;border-left:3px dashed #2563eb;height:18px"></div>
                <div style="display:flex;gap:12px"><div style="font-size:22px">🎉</div><div><b style="color:#16a34a">ROOM {room_no} - YOU REACHED!</b></div></div>
            </div>
        </div>
        """, unsafe_allow_html=True)
        if st.button("❌ Close", key=f"close_{idx}"):
            st.session_state.open_nav = None; st.rerun()

st.divider()
st.caption("WayFinder - ET-18 | Professional Multi-Place System | Owner: Sopan Yelgunde | Secure Login + QR System")