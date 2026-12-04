import streamlit as st
import pandas as pd
import urllib.parse
import os

st.set_page_config(page_title="WayFinder", page_icon="📍", layout="centered")

st.markdown("""
<style>
.card{background:white;padding:16px;border-radius:12px;margin-bottom:12px;border-left:5px solid #1e3a8a;box-shadow:0 2px 8px rgba(0,0,0,0.08)}
.room{font-size:22px;font-weight:800;color:#111827}
.badge{background:#dbeafe;color:#1e3a8a;padding:5px 12px;border-radius:20px;font-size:12px;font-weight:700}
.dir{background:#f1f5f9;padding:10px;border-radius:8px;margin-top:8px;font-size:14px}
</style>
""", unsafe_allow_html=True)

EXCEL_FILE = "University_Staff_Directory.xlsx"

lang = st.radio("Language", ["English", "मराठी", "हिंदी"], horizontal=True)

def t(en, mr, hi):
    if lang == "मराठी":
        return mr
    if lang == "हिंदी":
        return hi
    return en

st.title("📍 WayFinder")
st.caption(t(
    "Indoor + Outdoor Campus Navigation - One QR for Full Campus",
    "Indoor + Outdoor Navigation - पूर्ण Campus साठी एक QR",
    "Indoor + Outdoor Navigation - पूरे Campus के लिए एक QR"
))
st.caption("Code No: ET-18")
st.divider()

# --- LOAD DATA ---
def load_data():
    if os.path.exists(EXCEL_FILE):
        df = pd.read_excel(EXCEL_FILE)
        df.columns = df.columns.str.strip().str.lower()
        return df
    else:
        data = [
            {"post": "Director", "names": "Dr. Sample Director", "campus": "new campus", "building": "ahilya bhavan", "floor": "2nd floor",
             "direction": "2nd floor right side last cabin", "direction_marathi": "2nd मजला उजवीकडे शेवटची केबिन", "direction_hindi": "2nd मंजिल दाईं ओर आखिरी केबिन",
             "room no": "215 Director cabin", "map_file": ""},
            {"post": "HOD", "names": "Dr. Sample HOD", "campus": "new campus", "building": "ahilya bhavan", "floor": "2nd floor",
             "direction": "2nd floor right side", "direction_marathi": "2nd मजला उजवीकडे", "direction_hindi": "2nd मंजिल दाईं ओर",
             "room no": "232 HOD Cabin", "map_file": ""},
            {"post": "Faculty", "names": "Dr. Sample Faculty", "campus": "new campus", "building": "ahilya bhavan", "floor": "2nd floor",
             "direction": "2nd floor left side", "direction_marathi": "2nd मजला डावीकडे", "direction_hindi": "2nd मंजिल बाईं ओर",
             "room no": "253", "map_file": ""},
            {"post": "Registrar", "names": "Sample Registrar", "campus": "old campus", "building": "main building", "floor": "ground floor",
             "direction": "straight from main entrance", "direction_marathi": "मुख्य प्रवेशद्वारातून सरळ", "direction_hindi": "मुख्य प्रवेशद्वार से सीधे",
             "room no": "10", "map_file": ""},
        ]
        return pd.DataFrame(data)

# Session me data rakho taaki Save ke baad turant dikhe
if "df" not in st.session_state:
    st.session_state.df = load_data()

df = st.session_state.df

# --- SIDEBAR : ADMIN EDIT PANEL ---
with st.sidebar:
    st.header("⚙️ Menu")
    st.write("🔳 **Gate QR:** App ka link copy karke QR banao. One QR for full campus.")
    st.divider()
    st.subheader("🔐 Admin Panel")
    pwd = st.text_input("Admin Password", type="password")
    is_admin = False
    if pwd == "et18@2026":
        st.success("Admin Login Done")
        is_admin = True
    elif pwd != "":
        st.error("Wrong Password")

    # ADMIN KO HI EDIT DIKHEGA
    if is_admin:
        st.divider()
        st.subheader("✏️ Edit Data - App se Excel Update")
        st.caption("Yaha badlo -> Save dabao -> Excel File apne aap update ho jayegi.")

        # 1. Naya Row Add Karna
        with st.expander("➕ Add New Person / Room"):
            new_post = st.text_input("Post", key="new_post")
            new_name = st.text_input("Name", key="new_name")
            new_campus = st.selectbox("Campus", ["new campus", "old campus"], key="new_campus")
            new_building = st.text_input("Building", key="new_building")
            new_floor = st.text_input("Floor", key="new_floor")
            new_room = st.text_input("Room No", key="new_room")
            new_dir = st.text_input("Direction English", key="new_dir")
            new_dir_mr = st.text_input("Direction Marathi", key="new_dir_mr")
            new_dir_hi = st.text_input("Direction Hindi", key="new_dir_hi")
            if st.button("Add Row"):
                new_row = pd.DataFrame([{
                    "post": new_post, "names": new_name, "campus": new_campus,
                    "building": new_building, "floor": new_floor, "room no": new_room,
                    "direction": new_dir, "direction_marathi": new_dir_mr,
                    "direction_hindi": new_dir_hi, "map_file": ""
                }])
                st.session_state.df = pd.concat([st.session_state.df, new_row], ignore_index=True)
                st.session_state.df.to_excel(EXCEL_FILE, index=False)
                st.success("Added! Excel Updated.")
                st.rerun()

        # 2. Purana Data Edit Karna - Table jaisa
        st.write("**Neeche Table me Direct Edit Karo:**")
        edited_df = st.data_editor(
            st.session_state.df,
            num_rows="dynamic",  # Row delete bhi kar sakte ho
            use_container_width=True,
            key="editor"
        )

        if st.button("💾 SAVE TO EXCEL", type="primary"):
            st.session_state.df = edited_df
            # Excel me save karo
            edited_df.to_excel(EXCEL_FILE, index=False)
            st.success("✅ Saved! Excel File Updated. App ka data bhi badal gaya.")
            st.rerun()

        # 3. Excel Download bhi kar sakte ho
        st.divider()
        st.download_button(
            "⬇️ Download Updated Excel",
            data=st.session_state.df.to_csv(index=False).encode('utf-8'),
            file_name="Updated_Directory.csv",
            mime="text/csv"
        )

# --- MAIN SEARCH PART ---
col1, col2 = st.columns([2, 1])
with col1:
    query = st.text_input(t("🔍 Search Person / Room", "🔍 व्यक्ती / खोली शोधा", "🔍 व्यक्ति / कमरा खोजें"), placeholder="Type: Director, HOD, Library...").lower().strip()
with col2:
    campus_filter = st.selectbox(t("Campus", "Campus", "Campus"), ["All", "new campus", "old campus"])

filtered = df
if query:
    filtered = df[df.apply(lambda row: query in str(row.values).lower(), axis=1)]
if campus_filter != "All":
    filtered = filtered[filtered['campus'].str.lower() == campus_filter]

st.write(f"**{t('Found', 'सापडले', 'मिले')} {len(filtered)} {t('locations', 'ठिकाणे', 'स्थान')}**")

for i, row in filtered.iterrows():
    post = row.get('post', '')
    name = row.get('names', '')
    building = row.get('building', '')
    floor = row.get('floor', '')
    room = row.get('room no', '')
    campus = row.get('campus', '')
    map_file = row.get('map_file', '') if 'map_file' in row else ''

    if lang == "मराठी":
        direction = row.get('direction_marathi', row.get('direction', ''))
    elif lang == "हिंदी":
        direction = row.get('direction_hindi', row.get('direction', ''))
    else:
        direction = row.get('direction', '')

    st.markdown(f"""
    <div class="card">
        <span class="badge">{floor} • {building}</span> <span style="font-size:11px;color:#64748b"> {campus}</span>
        <div class="room">📍 Room {room}</div>
        <div style="font-weight:700;margin-top:4px">{post} - {name}</div>
        <div class="dir">🧭 <b>Indoor Direction:</b> {direction}<br>🏢 {building}, {floor}</div>
    </div>
    """, unsafe_allow_html=True)

    if map_file and isinstance(map_file, str) and map_file.strip() != "" and os.path.exists(map_file):
        st.image(map_file, caption=f"Floor Map - {building} {floor}", use_column_width=True)

    c1, c2, c3 = st.columns(3)
    with c1:
        gmap_query = urllib.parse.quote(f"{building} {campus}")
        st.link_button("🌍 Outdoor - Maps", f"https://www.google.com/maps/search/{gmap_query}")
    with c2:
        if st.button(f"🏢 Indoor Steps", key=f"btn_{i}_{post}_{room}"):
            st.success(f"**{post} - {name}**\n\n📍 Room: {room}\n🏢 {building}, {floor}\n\n**Indoor Steps:**\n1. Enter {building} from Main Gate\n2. Go to {floor}\n3. {direction}")
            st.balloons()
    with c3:
        if st.button(f"📡 Simulate Beacon", key=f"beacon_{i}_{post}_{room}"):
            st.info(f"📡 **Beacon Detected:** You are now at {building} - {floor} Corridor.\n\nLive Indoor Position Active (Future Scope Demo).")

    f1, f2 = st.columns([1, 3])
    with f1:
        if st.button("👍 Reached Easily", key=f"yes_{i}_{post}_{room}"):
            st.success("Thanks! Feedback Saved.")
    with f2:
        if st.button("👎 Difficult", key=f"no_{i}_{post}_{room}"):
            st.warning("Thanks! We will improve this route.")

st.divider()
st.info("🔳 **For College Gate:** Deploy on Streamlit Cloud -> Copy Link -> Make QR. One QR for all departments.")