import streamlit as st
import pandas as pd
import re, io, json, hashlib, secrets, string
import qrcode

APP_URL = st.secrets.get("APP_URL", "https://hsu-wayfinder.streamlit.app")
st.set_page_config(page_title="WayFinder", page_icon="📍", layout="centered", initial_sidebar_state="collapsed")

st.markdown("""<style>
.card{background:white;color:#111827;padding:16px;border-radius:12px;margin-bottom:12px;border-left:5px solid #1e3a8a;box-shadow:0 2px 8px rgba(0,0,0,0.08)}
.card div{color:#111827 !important}
.room{font-size:22px;font-weight:800;color:#111827 !important}
.badge{background:#dbeafe;color:#1e3a8a !important;padding:5px 12px;border-radius:20px;font-size:12px;font-weight:700}
.dir{background:#f1f5f9;color:#111827 !important;padding:10px;border-radius:8px;margin-top:8px;font-size:14px}
.big-title{font-size:52px !important;font-weight:900 !important;text-align:center;background:linear-gradient(90deg,#1e3a8a,#2563eb,#06b6d4);-webkit-background-clip:text;-webkit-text-fill-color:transparent}
.big-sub{text-align:center;font-size:15px;font-weight:700;color:#475569}
.hero{background:linear-gradient(135deg,#1e3a8a,#2563eb);color:white;padding:18px;border-radius:14px;margin-bottom:12px;text-align:center}
.hero b{color:white !important}
.stButton > button{width:100% !important;min-height:48px !important;font-size:16px !important;border-radius:10px !important}
</style>""", unsafe_allow_html=True)

COLUMNS = ["post","names","building","floor","direction","direction_marathi","direction_hindi","room no","latitude","longitude"]

def hash_pass(p): return hashlib.sha256(p.encode()).hexdigest()
def slugify(s): return re.sub(r"[^a-z0-9_]", "", s.strip().lower().replace(" ", "_"))
def new_password(): return "Way@" + "".join(secrets.choice(string.digits) for _ in range(4))

# ---------- DATABASE ----------
def get_supabase():
    try:
        from supabase import create_client
        return create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"])
    except Exception:
        return None

SB = get_supabase()

def load_db():
    if SB:
        try:
            r = SB.table("wayfinder_data").select("data").eq("id", 1).execute()
            if r.data and r.data[0]["data"]:
                return r.data[0]["data"]
        except Exception as e:
            st.error(f"Database error: {e}")
    try:
        with open("wayfinder_db.json") as f: return json.load(f)
    except Exception:
        return {"places": {}}

def save_db(db):
    if SB:
        SB.table("wayfinder_data").upsert({"id": 1, "data": db}).execute()
    else:
        with open("wayfinder_db.json", "w") as f: json.dump(db, f)

if "db" not in st.session_state:
    st.session_state.db = load_db()
db = st.session_state.db
places = db.setdefault("places", {})

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
    st.session_state.role = "visitor"
    st.session_state.current_user = None
    st.session_state.place_id = None

def make_qr(link):
    qr = qrcode.QRCode(box_size=10, border=2)
    qr.add_data(link); qr.make(fit=True)
    buf = io.BytesIO()
    qr.make_image(fill_color="black", back_color="white").save(buf, format="PNG")
    return buf.getvalue()

def dummy_excel_bytes():
    buf = io.BytesIO()
    campus = pd.DataFrame([{"campus_name":"ABC College","city":"Pune","gate":"Main Gate","map_link":"https://www.google.com/maps"}])
    loc = pd.DataFrame([{"post":"Library","names":"Library","building":"Building C","floor":"ground floor",
        "direction":"near reading hall","direction_marathi":"वाचन कक्षाजवळ","direction_hindi":"रीडिंग हॉल के पास",
        "room no":"101","latitude":17.6601,"longitude":75.9066}], columns=COLUMNS)
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        campus.to_excel(w, index=False, sheet_name="Campus")
        loc.to_excel(w, index=False, sheet_name="Locations")
    return buf.getvalue()

def add_college(name, city, gate, map_link, locations):
    pid = slugify(name) + "_" + slugify(city)
    admin_user = pid + "_admin"
    admin_pass = new_password()
    places[pid] = {"name": name, "city": city, "gate": gate, "map_link": map_link,
                   "admin_user": admin_user, "admin_pass_hash": hash_pass(admin_pass),
                   "locations": locations}
    save_db(db)
    return pid, admin_user, admin_pass

def add_location_form(pid, key_prefix):
    try:
        from streamlit_geolocation import streamlit_geolocation
        st.write("📍 **GPS Location Pakdo** (building ke gate pe khade hoke dabao)")
        gps = streamlit_geolocation()
        lat = gps.get("latitude") if gps else None
        lon = gps.get("longitude") if gps else None
    except Exception:
        lat, lon = None, None
        st.caption("GPS library nahi mili, latitude-longitude haath se bharo.")
    if lat:
        st.success(f"✅ Location mil gaya: {lat}, {lon}")
    else:
        st.caption("Upar button tap karo, phone permission mangega, Allow karo.")

    with st.form(key=f"{key_prefix}_add_loc"):
        post = st.text_input("Post / Department", placeholder="Library / Physics Dept")
        names = st.text_input("Naam", placeholder="Dr. Patil / Library")
        building = st.text_input("Building", placeholder="Building C")
        floor = st.text_input("Floor", placeholder="ground floor / 1st floor")
        room = st.text_input("Room No", placeholder="101")
        direction = st.text_input("Direction (English)", placeholder="left side last cabin")
        direction_mr = st.text_input("Direction (मराठी)", placeholder="डावीकडे शेवटची केबिन")
        direction_hi = st.text_input("Direction (हिंदी)", placeholder="बाईं ओर आखिरी केबिन")
        lat_in = st.text_input("Latitude", value=str(lat) if lat else "")
        lon_in = st.text_input("Longitude", value=str(lon) if lon else "")
        if st.form_submit_button("✅ Location Add Karo"):
            if not post or not room:
                st.error("Post aur Room No zaroor bharo")
            else:
                places[pid]["locations"].append({
                    "post": post, "names": names, "building": building, "floor": floor,
                    "direction": direction, "direction_marathi": direction_mr,
                    "direction_hindi": direction_hi, "room no": room,
                    "latitude": lat_in, "longitude": lon_in})
                save_db(db)
                st.success(f"✅ {post} - Room {room} add ho gaya!")
                st.rerun()

# ---------- HEADER ----------
lang = st.radio("Language", ["English", "मराठी", "हिंदी"], horizontal=True)
def t(en, mr, hi): return mr if lang == "मराठी" else hi if lang == "हिंदी" else en

st.markdown('<div class="big-title">📍 WayFinder</div>', unsafe_allow_html=True)
st.markdown('<div class="big-sub">One QR for Full Campus - All India</div>', unsafe_allow_html=True)
st.markdown(f'<div class="hero"><b>{t("1 QR = Full Campus. Scan -> Search -> Reach","1 QR = पूर्ण Campus. Scan -> Search -> पोहोचा","1 QR = पूरा Campus. Scan -> Search -> पहुंचो")}</b></div>', unsafe_allow_html=True)

# ---------- QR LOCK ----------
qr_place = st.query_params.get("place", None)
if qr_place:
    if qr_place not in places:
        st.error("❌ Ye QR galat hai ya college band ho gaya hai.")
        st.stop()
    current_pid = qr_place
    st.success(f"✅ {places[current_pid]['name']}")
else:
    if not places:
        st.info("Abhi koi college nahi hai. Owner login karke pehla college add karo.")
        current_pid = None
    else:
        current_pid = st.selectbox("🏫 Campus Chuno", list(places.keys()),
            format_func=lambda x: f"{places[x]['name']} - {places[x]['city']}")

# ---------- SIDEBAR ----------
with st.sidebar:
    st.header("⚙️ Menu")
    if not st.session_state.logged_in:
        st.subheader("🔐 Owner / Admin Login")
        user = st.text_input("Username")
        pwd = st.text_input("Password", type="password")
        if st.button("Login", type="primary"):
            if user.strip() == st.secrets.get("OWNER_USER", "owner") and pwd == st.secrets.get("OWNER_PASS", ""):
                st.session_state.logged_in = True; st.session_state.role = "owner"
                st.session_state.current_user = user.strip(); st.rerun()
            else:
                found = None
                for pid, p in places.items():
                    if p["admin_user"] == user.strip() and p["admin_pass_hash"] == hash_pass(pwd):
                        found = pid
                if found:
                    st.session_state.logged_in = True; st.session_state.role = "admin"
                    st.session_state.current_user = user.strip()
                    st.session_state.place_id = found; st.rerun()
                else:
                    st.error("Wrong Username / Password")
        st.caption("Student ko login nahi karna hai")
    else:
        st.success(f"{st.session_state.current_user} ({st.session_state.role})")
        if st.button("Logout"):
            st.session_state.logged_in = False; st.session_state.role = "visitor"; st.rerun()

    # ----- OWNER PANEL -----
    if st.session_state.logged_in and st.session_state.role == "owner":
        st.divider(); st.subheader("👑 OWNER PANEL")
        st.download_button("⬇️ Dummy Excel Download", dummy_excel_bytes(), "ABC_College.xlsx",
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        up = st.file_uploader("College ki Excel Upload (Campus + Locations sheet)", type=["xlsx"], key="owner_up")
        if up and st.button("✅ College Banao"):
            try:
                row = pd.read_excel(up, sheet_name="Campus").iloc[0]
                loc_df = pd.read_excel(up, sheet_name="Locations")
                for c in COLUMNS:
                    if c not in loc_df.columns: loc_df[c] = ""
                pid, au, ap = add_college(str(row["campus_name"]), str(row["city"]),
                    str(row.get("gate", "Main Gate")), str(row.get("map_link", "")),
                    loc_df[COLUMNS].fillna("").astype(str).to_dict("records"))
                st.success(f"✅ {row['campus_name']} ban gaya!")
                st.warning(f"Admin ID: {au}\nAdmin Password: {ap}\nYe abhi copy karke college ko bhejo, password dobara nahi dikhega.")
            except Exception as e:
                st.error(f"Excel galat hai: {e}")

        st.subheader("🏫 Saare Campus + QR")
        for pid, p in places.items():
            link = f"{APP_URL}/?place={pid}"
            st.write(f"**{p['name']}** - {p['city']} | Admin: `{p['admin_user']}` | {len(p['locations'])} locations")
            st.code(link)
            qr_bytes = make_qr(link)
            st.image(qr_bytes, width=160)
            st.download_button(f"⬇️ QR - {p['name']}", qr_bytes, f"QR_{pid}.png", "image/png", key=f"qr_{pid}")
            if st.button(f"🔑 Naya Password - {p['name']}", key=f"reset_{pid}"):
                np = new_password()
                p["admin_pass_hash"] = hash_pass(np); save_db(db)
                st.warning(f"Naya password: {np}  (college ko bhejo)")
            with st.expander(f"🛠️ {p['name']} ka Panel Kholo"):
                st.dataframe(pd.DataFrame(p["locations"], columns=COLUMNS))
                st.subheader("➕ Building Me Khade Hoke Add Karo")
                add_location_form(pid, f"owner_{pid}")
                if st.button("🗑️ Aakhri Location Hatao", key=f"del_{pid}"):
                    if p["locations"]:
                        p["locations"].pop(); save_db(db); st.rerun()
            st.divider()

    # ----- ADMIN PANEL -----
    if st.session_state.logged_in and st.session_state.role == "admin":
        pid = st.session_state.place_id
        ap = places[pid]
        st.divider(); st.subheader(f"🛠️ ADMIN - {ap['name']}")
        up = st.file_uploader("Locations Excel Upload", type=["xlsx"], key="admin_up")
        if up and st.button("✅ Locations Save Karo"):
            try: loc_df = pd.read_excel(up, sheet_name="Locations")
            except Exception: loc_df = pd.read_excel(up)
            for c in COLUMNS:
                if c not in loc_df.columns: loc_df[c] = ""
            ap["locations"] = loc_df[COLUMNS].fillna("").astype(str).to_dict("records")
            save_db(db)
            st.success(f"✅ {len(loc_df)} locations save!"); st.rerun()
        st.dataframe(pd.DataFrame(ap["locations"], columns=COLUMNS))
        st.divider()
        st.subheader("➕ Building Me Khade Hoke Add Karo")
        add_location_form(pid, f"admin_{pid}")
        if st.button("🗑️ Aakhri Location Hatao", key="del_admin"):
            if ap["locations"]:
                ap["locations"].pop(); save_db(db); st.rerun()

# ---------- STUDENT SEARCH ----------
if current_pid:
    place = places[current_pid]
    st.caption(f"🏫 {place['name']} | {place['city']} | 🚪 {place['gate']}")
    st.divider()
    df = pd.DataFrame(place["locations"], columns=COLUMNS)
    st.subheader(t("🔍 Search Person / Room", "🔍 शोधा", "🔍 खोजें"))
    query = st.text_input("Search", placeholder="Library / Director / 215", label_visibility="collapsed").lower().strip()
    filtered = df.copy()
    if query and len(filtered) > 0:
        q = query.replace("room", "").strip()
        nums = re.findall(r"\d+", q)
        if nums and q == nums[0]:
            filtered = filtered[filtered["room no"].astype(str).str.strip() == nums[0]]
        else:
            filtered = filtered[
                filtered["post"].astype(str).str.lower().str.contains(q, na=False) |
                filtered["names"].astype(str).str.lower().str.contains(q, na=False) |
                filtered["building"].astype(str).str.lower().str.contains(q, na=False)]
    st.write(f"**Found {len(filtered)} locations in {place['name']}**")
    for i, row in filtered.iterrows():
        direction = row.get("direction_marathi", "") if lang == "मराठी" else row.get("direction_hindi", "") if lang == "हिंदी" else row.get("direction", "")
        st.markdown(f"""<div class="card"><span class="badge">{row.get('floor','')} • {row.get('building','')}</span>
        <div class="room">📍 Room {row.get('room no','')}</div>
        <div style="font-weight:700">{row.get('post','')} - {row.get('names','')}</div>
        <div class="dir">🧭 {direction}</div></div>""", unsafe_allow_html=True)
        try:
            map_link = f"https://www.google.com/maps?q={float(row.get('latitude'))},{float(row.get('longitude'))}"
        except Exception:
            map_link = place.get("map_link") or "https://www.google.com/maps"
        c1, c2 = st.columns(2)
        with c1: st.link_button("🌍 Maps", map_link, use_container_width=True)
        with c2:
            if st.button("🏢 Indoor Steps", key=f"btn_{current_pid}_{i}", use_container_width=True):
                st.success(f"1. {place['gate']} se {row.get('building','')} me jao\n2. {row.get('floor','')} pe jao\n3. {direction}")