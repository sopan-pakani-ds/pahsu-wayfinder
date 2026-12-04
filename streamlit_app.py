import streamlit as st
import pandas as pd

# ============ SETTINGS ============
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

# ============ DATA - EXCEL APP KE ANDAR HAI ============
DEFAULT_DATA = [
    # CAMPUS DATA
    {"post": "Director", "names": "Dr. Sample Director", "campus": "new campus", "building": "Building A", "floor": "2nd floor", "direction": "2nd floor right side last cabin", "direction_marathi": "2nd मजला उजवीकडे शेवटची केबिन", "direction_hindi": "2nd मंजिल दाईं ओर आखिरी केबिन", "room no": "215"},
    {"post": "HOD", "names": "Dr. Sample HOD", "campus": "new campus", "building": "Building A", "floor": "2nd floor", "direction": "2nd floor right side", "direction_marathi": "2nd मजला उजवीकडे", "direction_hindi": "2nd मंजिल दाईं ओर", "room no": "232"},
    {"post": "Library", "names": "Library", "campus": "new campus", "building": "Building C", "floor": "ground floor", "direction": "near reading hall", "direction_marathi": "वाचन कक्षाजवळ", "direction_hindi": "रीडिंग हॉल के पास", "room no": "101"},
    # HOSPITAL DATA
    {"post": "Doctor", "names": "Dr. Sample Doctor", "campus": "hospital", "building": "Ward A", "floor": "2nd floor", "direction": "2nd floor right side", "direction_marathi": "2nd मजला उजवीकडे", "direction_hindi": "2nd मंजिल दाईं ओर", "room no": "201"},
    {"post": "OPD", "names": "OPD Counter", "campus": "hospital", "building": "Ward A", "floor": "ground floor", "direction": "straight from entrance", "direction_marathi": "प्रवेशद्वारातून सरळ", "direction_hindi": "प्रवेशद्वार से सीधे", "room no": "10"},
    # GOVT OFFICE DATA
    {"post": "Officer", "names": "Sample Officer", "campus": "office", "building": "Block A", "floor": "2nd floor", "direction": "2nd floor left side", "direction_marathi": "2nd मजला डावीकडे", "direction_hindi": "2nd मंजिल बाईं ओर", "room no": "205"},
    {"post": "Clerk", "names": "Sample Clerk", "campus": "office", "building": "Block A", "floor": "1st floor", "direction": "1st floor centre", "direction_marathi": "1st मजला मध्यभागी", "direction_hindi": "1st मंजिल बीच में", "room no": "102"},
]

if "df" not in st.session_state:
    st.session_state.df = pd.DataFrame(DEFAULT_DATA)

df = st.session_state.df

# ============ SIDEBAR - ADMIN ============
with st.sidebar:
    st.header("⚙️ Menu")
    st.write(f"🔳 **Gate QR:** One QR for full {S['place_label']}.")
    st.divider()
    st.subheader("🔐 Admin Panel")
    pwd = st.text_input("Admin Password", type="password")
    is_admin = False
    if pwd == "et18@2026":
        st.success("Admin Login Done")
        is_admin = True
    elif pwd != "":
        st.error("Wrong Password")

    if is_admin:
        st.divider()
        st.subheader("🏛️ Change App For Any Building")
        new_title = st.text_input("App Title", value=S["app_title"])
        new_type = st.selectbox("Place Type", ["Campus", "Hospital", "Govt Office", "Mall", "Railway Station"], index=["Campus","Hospital","Govt Office","Mall","Railway Station"].index(S["place_type"]) if S["place_type"] in ["Campus","Hospital","Govt Office","Mall","Railway Station"] else 0)
        new_place_label = st.text_input("Place Label", value=S["place_label"])
        new_building_label = st.text_input("Building Label", value=S["building_label"])
        new_person_label = st.text_input("Search Label", value=S["person_label"])

        if st.button("💾 SAVE SETTINGS"):
            st.session_state.settings.update({"app_title": new_title, "place_type": new_type, "place_label": new_place_label, "building_label": new_building_label, "person_label": new_person_label})
            st.success(f"Done! App ab {new_type} ke liye ready hai.")
            st.rerun()

        st.write("**1 Click Presets:**")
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
            if st.button("🏛️ Govt Office"):
                st.session_state.settings.update({"app_title":"Seva Finder","place_type":"Govt Office","place_label":"Office","building_label":"Block","person_label":"Officer / Room"})
                st.rerun()

        st.divider()
        st.subheader("✏️ Excel - App Ke Andar Hi Edit Karo")
        st.caption("Yahi Excel hai. Bahar koi file nahi hai.")

        with st.expander("➕ Add New Entry"):
            new_post = st.text_input("Post", key="new_post")
            new_name = st.text_input("Name", key="new_name")
            new_campus = st.text_input("Campus / Area", value="main", key="new_campus")
            new_building = st.text_input("Building / Ward / Block", key="new_building")
            new_floor = st.text_input("Floor", key="new_floor")
            new_room = st.text_input("Room No", key="new_room")
            new_dir = st.text_input("Direction English", key="new_dir")
            new_dir_mr = st.text_input("Direction Marathi", key="new_dir_mr")
            new_dir_hi = st.text_input("Direction Hindi", key="new_dir_hi")
            if st.button("Add Row"):
                new_row = pd.DataFrame([{"post": new_post, "names": new_name, "campus": new_campus, "building": new_building, "floor": new_floor, "room no": new_room, "direction": new_dir, "direction_marathi": new_dir_mr, "direction_hindi": new_dir_hi}])
                st.session_state.df = pd.concat([st.session_state.df, new_row], ignore_index=True)
                st.success("Added! App Updated.")
                st.rerun()

        edited_df = st.data_editor(st.session_state.df, num_rows="dynamic", use_container_width=True, key="editor")
        if st.button("💾 SAVE - App Me Hi Save Karo", type="primary"):
            st.session_state.df = edited_df
            st.success("✅ Saved! Ab App ka Data Badal Gaya.")
            st.rerun()

        st.divider()
        st.subheader("💾 Backup")
        st.download_button("⬇️ Download Backup (CSV)", data=st.session_state.df.to_csv(index=False).encode('utf-8'), file_name="Directory_Backup.csv", mime="text/csv")
        uploaded = st.file_uploader("⬆️ Backup Wapas Daalo (CSV)", type=["csv"])
        if uploaded is not None:
            st.session_state.df = pd.read_csv(uploaded)
            st.success("Backup Restore Ho Gaya!")
            st.rerun()

# ============ MAIN SEARCH - FIXED FILTER ============
col1, col2 = st.columns([2, 1])
with col1:
    query = st.text_input(t(f"🔍 Search {S['person_label']}", f"🔍 {S['person_label']} शोधा", f"🔍 {S['person_label']} खोजें"), placeholder="Type...").lower().strip()
with col2:
    campus_list = ["All"] + sorted(df['campus'].astype(str).unique().tolist()) if 'campus' in df.columns else ["All"]
    campus_filter = st.selectbox(t(S["place_label"], S["place_label"], S["place_label"]), campus_list)

# FIX 1: Pehle Place Type ke hisaab se filter karo
if S["place_type"] == "Hospital":
    filtered = df[df['campus'] == "hospital"]
elif S["place_type"] == "Govt Office":
    filtered = df[df['campus'] == "office"]
elif S["place_type"] in ["Mall", "Railway Station"]:
    filtered = df[df['campus'] == "main"]
else:  # Campus
    filtered = df[df['campus'] == "new campus"]

if query:
    filtered = filtered[filtered.apply(lambda row: query in str(row.values).lower(), axis=1)]
if campus_filter != "All":
    # Agar user ne Campus dropdown se kuch alag chuna toh wahi dikhao
    if S["place_type"] not in ["Hospital", "Govt Office", "Campus"]:
        filtered = filtered[filtered['campus'].astype(str).str.lower() == campus_filter.lower()]

st.write(f"**{t('Found', 'सापडले', 'मिले')} {len(filtered)} {t('locations', 'ठिकाणे', 'स्थान')}**")

for i, row in filtered.iterrows():
    post = row.get('post', '')
    name = row.get('names', '')
    building = row.get('building', '')
    floor = row.get('floor', '')
    room = row.get('room no', '')
    campus = row.get('campus', '')
    if lang == "मराठी":
        direction = row.get('direction_marathi', row.get('direction', ''))
    elif lang == "हिंदी":
        direction = row.get('direction_hindi', row.get('direction', ''))
    else:
        direction = row.get('direction', '')

    st.markdown(f"""
    <div class="card">
        <span class="badge">{floor} • {S['building_label']}: {building}</span> <span style="font-size:11px;color:#64748b"> {campus}</span>
        <div class="room">📍 Room {room}</div>
        <div style="font-weight:700;margin-top:4px">{post} - {name}</div>
        <div class="dir">🧭 <b>Indoor Direction:</b> {direction}<br>🏢 {S['building_label']}: {building}, {floor}</div>
    </div>
    """, unsafe_allow_html=True)

    c1, c2, c3 = st.columns(3)
    with c1:
        st.link_button("🌍 Outdoor - Maps", "https://www.google.com/maps")
    with c2:
        # FIX 2: Key sirf i se - Duplicate Error nahi aayega
        if st.button(f"🏢 Indoor Steps", key=f"btn_{i}"):
            st.success(f"**{post} - {name}**\n\n📍 Room: {room}\n🏢 {S['building_label']}: {building}, {floor}\n\n**Indoor Steps:**\n1. Enter {building} from {S['gate_name']}\n2. Go to {floor}\n3. {direction}")
            st.balloons()
    with c3:
        if st.button(f"📡 Simulate Beacon", key=f"beacon_{i}"):
            st.info(f"📡 **Beacon Detected:** You are now at {building} - {floor} Corridor.")

    f1, f2 = st.columns([1, 3])
    with f1:
        if st.button("👍 Reached Easily", key=f"yes_{i}"):
            st.success("Thanks! Feedback Saved.")
    with f2:
        if st.button("👎 Difficult", key=f"no_{i}"):
            st.warning("Thanks! We will improve this route.")

st.divider()
st.info(f"🔳 **For {S['place_label']} Gate:** One QR for all departments.")