import streamlit as st
import pandas as pd
import re

# ---------- SETTINGS ----------
if "settings" not in st.session_state:
    st.session_state.settings = {
        "app_title": "WayFinder",
        "app_tagline": "Indoor + Outdoor Navigation - One QR for Full Building",
        "place_type": "Campus",
        "place_label": "Campus",
        "building_label": "Building",
        "person_label": "Person / Room",
        "gate_name": "Main Gate",
        "code_no": "ET-18",
        "map_campus": "https://www.google.com/maps/search/Campus+Main+Gate",
        "map_hospital": "https://www.google.com/maps/search/Hospital+Main+Gate",
        "map_office": "https://www.google.com/maps/search/Office+Main+Gate",
    }
S = st.session_state.settings
if "easy" not in st.session_state:
    st.session_state.easy = 12
if "hard" not in st.session_state:
    st.session_state.hard = 1

st.set_page_config(page_title=S["app_title"], page_icon="📍", layout="centered", initial_sidebar_state="collapsed")

st.markdown("""
<style>
.card{background:white;padding:16px;border-radius:12px;margin-bottom:12px;border-left:5px solid #1e3a8a;box-shadow:0 2px 8px rgba(0,0,0,0.08)}
.room{font-size:22px;font-weight:800;color:#111827}
.badge{background:#dbeafe;color:#1e3a8a;padding:5px 12px;border-radius:20px;font-size:12px;font-weight:700}
.dir{background:#f1f5f9;padding:10px;border-radius:8px;margin-top:8px;font-size:14px}
.big-title{font-size:52px !important;font-weight:900 !important;line-height:1.0;text-align:center;
background:linear-gradient(90deg,#1e3a8a,#2563eb,#06b6d4);-webkit-background-clip:text;-webkit-text-fill-color:transparent;
letter-spacing:1px;margin-bottom:2px}
.big-sub{text-align:center;font-size:15px;font-weight:700;color:#475569;margin-bottom:10px}
.hero{background:linear-gradient(135deg,#1e3a8a,#2563eb);color:white;padding:18px;border-radius:14px;margin-bottom:12px;text-align:center}
.stButton > button { width:100% !important; min-height:48px !important; font-size:16px !important; border-radius:10px !important; }
.stTextInput input { font-size:16px !important; min-height:52px !important; border-radius:12px !important; }
@media (max-width: 768px){ .block-container{padding:10px !important;} .big-title{font-size:42px !important;} }
</style>
""", unsafe_allow_html=True)

lang = st.radio("Language", ["English", "मराठी", "हिंदी"], horizontal=True)
def t(en, mr, hi):
    if lang == "मराठी": return mr
    if lang == "हिंदी": return hi
    return en

# ---------- BIG TITLE ----------
st.markdown(f'<div class="big-title">📍 {S["app_title"]}</div>', unsafe_allow_html=True)
st.markdown(f'<div class="big-sub">{S["app_tagline"]} | Code: {S["code_no"]}</div>', unsafe_allow_html=True)

st.markdown(f"""
<div class="hero">
<b>{t('1 QR = Full Campus. No App Download. Scan -> Search -> Reach in 30 Seconds.','1 QR = पूर्ण Campus. App Download नाही. Scan -> Search -> 30 सेकंदात पोहोचा.','1 QR = पूरा Campus. App Download नहीं. Scan -> Search -> 30 सेकंड में पहुंचो.')}</b><br>
✅ {t('Mobile + Laptop','Mobile + Laptop','Mobile + Laptop')} | ✅ {t('Marathi + Hindi + English','मराठी + हिंदी + English','मराठी + हिंदी + English')} | ✅ {t('Campus + Hospital + Office','Campus + Hospital + Office','Campus + Hospital + Office')}
</div>
""", unsafe_allow_html=True)
st.caption(f"Type: {S['place_type']} | 👍 {st.session_state.easy} People Reached Easily")
st.divider()

# ---------- DATA ----------
DEFAULT_DATA = [
    {"post": "Director", "names": "Dr. Sample Director", "campus": "new campus", "building": "Building A", "floor": "2nd floor", "direction": "2nd floor right side last cabin", "direction_marathi": "2nd मजला उजवीकडे शेवटची केबिन", "direction_hindi": "2nd मंजिल दाईं ओर आखिरी केबिन", "room no": "215"},
    {"post": "HOD", "names": "Dr. Sample HOD", "campus": "new campus", "building": "Building A", "floor": "2nd floor", "direction": "2nd floor right side", "direction_marathi": "2nd मजला उजवीकडे", "direction_hindi": "2nd मंजिल दाईं ओर", "room no": "232"},
    {"post": "Library", "names": "Library", "campus": "new campus", "building": "Building C", "floor": "ground floor", "direction": "near reading hall", "direction_marathi": "वाचन कक्षाजवळ", "direction_hindi": "रीडिंग हॉल के पास", "room no": "101"},
    {"post": "Doctor", "names": "Dr. Sample Doctor", "campus": "hospital", "building": "Ward A", "floor": "2nd floor", "direction": "2nd floor right side", "direction_marathi": "2nd मजला उजवीकडे", "direction_hindi": "2nd मंजिल दाईं ओर", "room no": "201"},
    {"post": "OPD", "names": "OPD Counter", "campus": "hospital", "building": "Ward A", "floor": "ground floor", "direction": "straight from entrance", "direction_marathi": "प्रवेशद्वारातून सरळ", "direction_hindi": "प्रवेशद्वार से सीधे", "room no": "10"},
    {"post": "Officer", "names": "Sample Officer", "campus": "office", "building": "Block A", "floor": "2nd floor", "direction": "2nd floor left side", "direction_marathi": "2nd मजला डावीकडे", "direction_hindi": "2nd मंजिल बाईं ओर", "room no": "205"},
    {"post": "Clerk", "names": "Sample Clerk", "campus": "office", "building": "Block A", "floor": "1st floor", "direction": "1st floor centre", "direction_marathi": "1st मजला मध्यभागी", "direction_hindi": "1st मंजिल बीच में", "room no": "102"},
]
COLUMNS = ["post", "names", "campus", "building", "floor", "direction", "direction_marathi", "direction_hindi", "room no"]
if "df" not in st.session_state:
    st.session_state.df = pd.DataFrame(DEFAULT_DATA)
df = st.session_state.df

# ---------- ADMIN - EXCEL SYSTEM - SIRF ADMIN KE LIYE ----------
with st.sidebar:
    st.header("⚙️ Menu")
    st.divider()
    st.subheader("🔐 Admin Panel")
    pwd = st.text_input("Admin Password", type="password")
    if pwd == "et18@2026":
        st.success("Admin Login Done")

        # --- TITLE BADLO ---
        with st.expander("✏️ Title / Naam Badlo", expanded=False):
            new_title = st.text_input("App Title", value=S["app_title"], key="edit_title")
            new_tag = st.text_input("Tagline", value=S["app_tagline"], key="edit_tag")
            new_code = st.text_input("Code No", value=S["code_no"], key="edit_code")
            new_gate = st.text_input("Gate Name", value=S["gate_name"], key="edit_gate")
            if st.button("💾 Title Save", type="primary"):
                st.session_state.settings.update({"app_title": new_title, "app_tagline": new_tag, "code_no": new_code, "gate_name": new_gate})
                st.rerun()

        # --- MAPS BADLO ---
        with st.expander("🌍 Maps Link Badlo", expanded=False):
            st.caption("Google Maps me Location kholo -> Share -> Copy Link -> Yaha Paste karo")
            m_campus = st.text_input("📍 Campus Maps Link", value=S.get("map_campus",""), key="map_c")
            m_hosp = st.text_input("🏥 Hospital Maps Link", value=S.get("map_hospital",""), key="map_h")
            m_office = st.text_input("🏛️ Office Maps Link", value=S.get("map_office",""), key="map_o")
            if st.button("💾 Maps Save", type="primary"):
                st.session_state.settings.update({"map_campus": m_campus, "map_hospital": m_hosp, "map_office": m_office})
                st.success("Maps Saved!")
                st.rerun()

        st.write("**1 Click Me Badlo:**")
        c1, c2, c3 = st.columns(3)
        with c1:
            if st.button("🏫 Campus"):
                st.session_state.settings.update({"app_title":"WayFinder","place_type":"Campus","place_label":"Campus","building_label":"Building","person_label":"Person / Room"})
                st.rerun()
        with c2:
            if st.button("🏥 Hospital"):
                st.session_state.settings.update({"app_title":"Hospital Finder","place_type":"Hospital","place_label":"Hospital","building_label":"Ward","person_label":"Doctor / Ward"})
                st.rerun()
        with c3:
            if st.button("🏛️ Office"):
                st.session_state.settings.update({"app_title":"Seva Finder","place_type":"Govt Office","place_label":"Office","building_label":"Block","person_label":"Officer / Room"})
                st.rerun()
        st.divider()

        # ===== 📊 EXCEL SYSTEM - SIRF ADMIN YAHI SE CHANGE KAREGA =====
        st.subheader("📊 Excel System - Admin Only")
        st.write(f"Total Entry: {len(df)}")
        st.caption("Public ko ye Excel dikhega hi nahi. Sirf Admin dekh sakta hai.")

        # Excel Buttons
        e1, e2 = st.columns(2)
        with e1:
            if st.button("➕ Add Row"):
                new = pd.DataFrame([{"post":"New","names":"New Name","campus":"new campus","building":"","floor":"","direction":"","direction_marathi":"","direction_hindi":"","room no":""}])
                st.session_state.df = pd.concat([st.session_state.df, new], ignore_index=True)
                st.rerun()
        with e2:
            if st.button("🗑️ Delete All"):
                st.session_state.df = pd.DataFrame(columns=COLUMNS)
                st.rerun()
        if st.button("🔄 Dummy Wapas"):
            st.session_state.df = pd.DataFrame(DEFAULT_DATA)
            st.rerun()

        # --- EXCEL TABLE - BILKUL EXCEL JAISA ---
        # Isme Direct Click Karke Type Karo, Jaise Excel Me Karte Ho
        st.write("**✏️ Excel Table - Yaha Direct Edit Karo:**")
        edited_df = st.data_editor(
            st.session_state.df,
            num_rows="dynamic",
            use_container_width=True,
            key="excel_editor",
            column_config={
                "post": st.column_config.TextColumn("Post", width="medium"),
                "names": st.column_config.TextColumn("Name", width="medium"),
                "campus": st.column_config.SelectboxColumn("Campus", options=["new campus","hospital","office"], width="small"),
                "building": st.column_config.TextColumn("Building", width="small"),
                "floor": st.column_config.TextColumn("Floor", width="small"),
                "room no": st.column_config.TextColumn("Room No", width="small"),
                "direction": st.column_config.TextColumn("Direction EN", width="medium"),
                "direction_marathi": st.column_config.TextColumn("Direction MR", width="medium"),
                "direction_hindi": st.column_config.TextColumn("Direction HI", width="medium"),
            }
        )
        if st.button("💾 EXCEL SAVE", type="primary"):
            st.session_state.df = edited_df
            st.success("Excel Saved! Ab Card me dikhega.")
            st.rerun()

        st.divider()

        # --- ADD NEW ENTRY - FORM SE ---
        with st.expander("➕ Add New Entry - Form Se", expanded=False):
            new_post = st.text_input("Post", key="new_post")
            new_name = st.text_input("Name", key="new_name")
            new_campus = st.text_input("Campus (new campus / hospital / office)", value="new campus", key="new_campus")
            new_building = st.text_input("Building", key="new_building")
            new_floor = st.text_input("Floor", key="new_floor")
            new_room = st.text_input("Room No", key="new_room")
            new_dir = st.text_input("Direction English", key="new_dir")
            new_dir_mr = st.text_input("Direction Marathi", key="new_dir_mr")
            new_dir_hi = st.text_input("Direction Hindi", key="new_dir_hi")
            if st.button("Add Row"):
                new_row = pd.DataFrame([{"post": new_post, "names": new_name, "campus": new_campus, "building": new_building, "floor": new_floor, "room no": new_room, "direction": new_dir, "direction_marathi": new_dir_mr, "direction_hindi": new_dir_hi}])
                st.session_state.df = pd.concat([st.session_state.df, new_row], ignore_index=True)
                st.success("Added!")
                st.rerun()

        # --- HAR LINE KE SAAMNE DELETE ---
        st.markdown("**🗑️ Har Line Delete Karo:**")
        for idx, row in st.session_state.df.iterrows():
            col1, col2 = st.columns([4, 1])
            with col1:
                st.write(f"{row.get('post','')} - {row.get('names','')} | Room {row.get('room no','')}")
            with col2:
                if st.button("🗑️", key=f"del_{idx}"):
                    st.session_state.df = st.session_state.df.drop(idx).reset_index(drop=True)
                    st.rerun()

        st.divider()
        # --- BACKUP ---
        st.download_button("⬇️ Excel Backup Download (CSV)", data=st.session_state.df.to_csv(index=False).encode('utf-8'), file_name="WayFinder_Excel.csv", mime="text/csv")
        up = st.file_uploader("⬆️ Excel File Wapas Daalo", type=["csv"])
        if up is not None:
            st.session_state.df = pd.read_csv(up)
            st.success("Excel Upload Ho Gaya!")
            st.rerun()

    elif pwd != "":
        st.error("Wrong Password")

# ---------- SEARCH - NO BUTTON, TYPE + ENTER = SEARCH ----------
st.subheader(t(f"🔍 Search {S['person_label']}", f"🔍 {S['person_label']} शोधा", f"🔍 {S['person_label']} खोजें"))
query = st.text_input("Search Box", placeholder="Director / Library / Room 215...", label_visibility="collapsed", key="live_search").lower().strip()

if len(df) == 0:
    filtered = df.copy()
elif S["place_type"] == "Hospital":
    filtered = df[df['campus'] == "hospital"].copy()
elif S["place_type"] == "Govt Office":
    filtered = df[df['campus'] == "office"].copy()
else:
    filtered = df[df['campus'] == "new campus"].copy()

if query and len(filtered) > 0:
    q = query.lower().strip()
    q_clean = q.replace("room no.", "").replace("room no", "").replace("room", "").strip()
    numbers = re.findall(r"\d+", q_clean)
    room_num = numbers[0] if numbers else ""
    if room_num and q_clean == room_num:
                filtered = filtered[filtered['room no'].astype(str).str.strip() == room_num]
    else:
        filtered = filtered[
            filtered['post'].astype(str).str.lower().str.contains(q_clean, na=False) |
            filtered['names'].astype(str).str.lower().str.contains(q_clean, na=False) |
            filtered['room no'].astype(str).str.lower().str.contains(q_clean, na=False) |
            filtered['building'].astype(str).str.lower().str.contains(q_clean, na=False)
        ]

st.write(f"**Found {len(filtered)} locations**")
if query and len(filtered) == 0:
    st.info("Koi nahi mila. Text mita ke dobara likho.")

# ---------- CARDS ----------
if S["place_type"] == "Hospital":
    CURRENT_MAP = S.get("map_hospital", "https://www.google.com/maps")
elif S["place_type"] == "Govt Office":
    CURRENT_MAP = S.get("map_office", "https://www.google.com/maps")
else:
    CURRENT_MAP = S.get("map_campus", "https://www.google.com/maps")

for i, row in filtered.iterrows():
    post = row.get('post', ''); name = row.get('names', ''); building = row.get('building', ''); floor = row.get('floor', ''); room = row.get('room no', '')
    direction = row.get('direction_marathi', row.get('direction', '')) if lang == "मराठी" else row.get('direction_hindi', row.get('direction', '')) if lang == "हिंदी" else row.get('direction', '')
    st.markdown(f"""
    <div class="card">
        <span class="badge">{floor} • {S['building_label']}: {building}</span>
        <div class="room">📍 Room {room}</div>
        <div style="font-weight:700;margin-top:4px">{post} - {name}</div>
        <div class="dir">🧭 <b>Indoor Direction:</b> {direction}<br>🏢 {S['building_label']}: {building}, {floor}</div>
    </div>
    """, unsafe_allow_html=True)
    c1, c2, c3 = st.columns(3)
    with c1:
        st.link_button("🌍 Maps", CURRENT_MAP, use_container_width=True)
    with c2:
        if st.button("🏢 Indoor Steps", key=f"btn_{i}", use_container_width=True):
            st.success(f"**{post} - {name}**\n\n📍 Room: {room}\n🏢 {building}, {floor}\n\n1. Enter {building} from {S['gate_name']}\n2. Go to {floor}\n3. {direction}")
            st.balloons()
    with c3:
        if st.button("📡 Beacon", key=f"beacon_{i}", use_container_width=True):
            st.info(f"📡 You are at {building} - {floor} Corridor.")
    f1, f2 = st.columns([1, 3])
    with f1:
        if st.button("👍 Easy", key=f"yes_{i}"):
            st.session_state.easy += 1; st.success("Thanks!")
    with f2:
        if st.button("👎 Difficult", key=f"no_{i}"):
            st.session_state.hard += 1; st.warning("We will improve!")

st.divider()
st.markdown("""
**How It Works - 3 Steps:**  
**1.** Gate pe QR Scan Karo → **2.** Naam / Room Search Karo → **3.** Indoor Steps Follow Karo - Pahoch Gaye!
""")
st.info(f"🔳 **For {S['place_label']} Gate:** One QR for all departments. | Code: {S['code_no']}")