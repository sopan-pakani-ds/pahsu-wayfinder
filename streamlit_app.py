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
        "code_no": "ET-18"
    }
S = st.session_state.settings
if "search" not in st.session_state:
    st.session_state.search = ""

st.set_page_config(page_title=S["app_title"], page_icon="📍", layout="centered")

st.markdown("""
<style>
.card{background:white;padding:16px;border-radius:12px;margin-bottom:12px;border-left:5px solid #1e3a8a;box-shadow:0 2px 8px rgba(0,0,0,0.08)}
.room{font-size:22px;font-weight:800;color:#111827}
.badge{background:#dbeafe;color:#1e3a8a;padding:5px 12px;border-radius:20px;font-size:12px;font-weight:700}
.dir{background:#f1f5f9;padding:10px;border-radius:8px;margin-top:8px;font-size:14px}
</style>
""", unsafe_allow_html=True)

lang = st.radio("Language", ["English", "मराठी", "हिंदी"], horizontal=True)
def t(en, mr, hi):
    if lang == "मराठी": return mr
    if lang == "हिंदी": return hi
    return en

st.title(f"📍 {S['app_title']}")
st.caption(S["app_tagline"])
st.caption(f"Code No: {S['code_no']} | Type: {S['place_type']}")
st.divider()

# ---------- DUMMY DATA ----------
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

# ---------- ADMIN ----------
with st.sidebar:
    st.header("⚙️ Menu")
    st.divider()
    st.subheader("🔐 Admin Panel")
    pwd = st.text_input("Admin Password", type="password")
    if pwd == "et18@2026":
        st.success("Admin Login Done")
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
        st.subheader("✏️ Data Edit / Delete")
        st.write(f"Total Entry: {len(df)}")
        d1, d2 = st.columns(2)
        with d1:
            if st.button("🗑️ Delete All"):
                st.session_state.df = pd.DataFrame(columns=COLUMNS)
                st.rerun()
        with d2:
            if st.button("🔄 Dummy Wapas"):
                st.session_state.df = pd.DataFrame(DEFAULT_DATA)
                st.rerun()
        with st.expander("➕ Add New Entry"):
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
        edited_df = st.data_editor(st.session_state.df, num_rows="dynamic", use_container_width=True, key="editor")
        if st.button("💾 SAVE", type="primary"):
            st.session_state.df = edited_df
            st.success("Saved!")
            st.rerun()
        st.divider()
        st.download_button("⬇️ Backup (CSV)", data=st.session_state.df.to_csv(index=False).encode('utf-8'), file_name="Backup.csv", mime="text/csv")
        up = st.file_uploader("⬆️ Backup Wapas Daalo", type=["csv"])
        if up is not None:
            st.session_state.df = pd.read_csv(up)
            st.rerun()
    elif pwd != "":
        st.error("Wrong Password")

# ---------- SEARCH - FIXED FOR "Room 215" ----------
st.subheader(t(f"🔍 Search {S['person_label']}", f"🔍 {S['person_label']} शोधा", f"🔍 {S['person_label']} खोजें"))

with st.form("search_form", clear_on_submit=False):
    search_text = st.text_input("Search Box", placeholder="Director / Library / Room 215...", label_visibility="collapsed")
    c1, c2 = st.columns(2)
    with c1:
        search_btn = st.form_submit_button("🔍 SEARCH", type="primary", use_container_width=True)
    with c2:
        clear_btn = st.form_submit_button("❌ Clear", use_container_width=True)

if search_btn:
    st.session_state.search = search_text.lower().strip()
if clear_btn:
    st.session_state.search = ""

query = st.session_state.search

# Filter by Type
if len(df) == 0:
    filtered = df.copy()
elif S["place_type"] == "Hospital":
    filtered = df[df['campus'] == "hospital"].copy()
elif S["place_type"] == "Govt Office":
    filtered = df[df['campus'] == "office"].copy()
else:
    filtered = df[df['campus'] == "new campus"].copy()

# SMART SEARCH - "Room 215" -> "215" bana dega
if query and len(filtered) > 0:
    q = query.lower().strip()
    # "room", "room no", "room no." jaise words hata do
    q_clean = q.replace("room no.", "").replace("room no", "").replace("room", "").strip()
    # Agar sirf number bacha hai toh Room No. se match karo
    numbers = re.findall(r"\d+", q_clean)
    room_num = numbers[0] if numbers else ""

    if room_num and q_clean == room_num:
        # Sirf number search hai - Room No. exact match
        filtered = filtered[filtered['room no'].astype(str).str.strip() == room_num]
    else:
        # Normal search - Post / Name / Room / Building
        filtered = filtered[
            filtered['post'].astype(str).str.lower().str.contains(q_clean, na=False) |
            filtered['names'].astype(str).str.lower().str.contains(q_clean, na=False) |
            filtered['room no'].astype(str).str.lower().str.contains(q_clean, na=False) |
            filtered['building'].astype(str).str.lower().str.contains(q_clean, na=False)
        ]

if query:
    st.success(f"Search: {query}")
st.write(f"**{t('Found', 'सापडले', 'मिले')} {len(filtered)} {t('locations', 'ठिकाणे', 'स्थान')}**")
if len(filtered) == 0:
    st.info("Koi nahi mila. Clear dabao aur Campus pe ho kya check karo.")

# ---------- CARDS ----------
for i, row in filtered.iterrows():
    post = row.get('post', '')
    name = row.get('names', '')
    building = row.get('building', '')
    floor = row.get('floor', '')
    room = row.get('room no', '')
    if lang == "मराठी":
        direction = row.get('direction_marathi', row.get('direction', ''))
    elif lang == "हिंदी":
        direction = row.get('direction_hindi', row.get('direction', ''))
    else:
        direction = row.get('direction', '')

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
        st.link_button("🌍 Maps", "https://www.google.com/maps", use_container_width=True)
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
            st.success("Thanks!")
    with f2:
        if st.button("👎 Difficult", key=f"no_{i}"):
            st.warning("We will improve!")

st.divider()
st.info(f"🔳 **For {S['place_label']} Gate:** One QR for all departments.")