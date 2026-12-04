import streamlit as st
import pandas as pd
import urllib.parse
import os

st.set_page_config(page_title="PAHSU WayFinder", page_icon="📍", layout="centered")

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
    if lang == "मराठी":
        return mr
    if lang == "हिंदी":
        return hi
    return en

st.title("📍 PAHSU WayFinder")
st.caption(t(
    "Indoor + Outdoor Campus Navigation - One QR for Full Campus",
    "Indoor + Outdoor Navigation - पूर्ण Campus साठी एक QR",
    "Indoor + Outdoor Navigation - पूरे Campus के लिए एक QR"
))
st.divider()

@st.cache_data
def load_data():
    try:
        df = pd.read_excel("University_Staff_Directory.xlsx")
        df.columns = df.columns.str.strip().str.lower()
        return df
    except:
        # DUMMY DATA - Agar Excel nahi mila toh ye dikhega
        data = [
            {"post": "Director", "names": "Dr. Vikas Tagad", "campus": "new campus", "building": "ahilya bhavan", "floor": "2nd floor",
             "direction": "2nd floor right side last cabin", "direction_marathi": "2nd मजला उजवीकडे शेवटची केबिन", "direction_hindi": "2nd मंजिल दाईं ओर आखिरी केबिन",
             "room no": "215 Director cabin", "map_file": ""},
            {"post": "HOD", "names": "Dr. Pranav Kshirsagar", "campus": "new campus", "building": "ahilya bhavan", "floor": "2nd floor",
             "direction": "2nd floor right side", "direction_marathi": "2nd मजला उजवीकडे", "direction_hindi": "2nd मंजिल दाईं ओर",
             "room no": "232 HOD Cabin", "map_file": ""},
            {"post": "FDO", "names": "Dr. Sopan Yelgunde", "campus": "new campus", "building": "ahilya bhavan", "floor": "2nd floor",
             "direction": "2nd floor left side", "direction_marathi": "2nd मजला डावीकडे", "direction_hindi": "2nd मंजिल बाईं ओर",
             "room no": "253", "map_file": ""},
            {"post": "Registrar", "names": "Dr. Ramesh Patil", "campus": "old campus", "building": "main building", "floor": "ground floor",
             "direction": "straight from main entrance", "direction_marathi": "मुख्य प्रवेशद्वारातून सरळ", "direction_hindi": "मुख्य प्रवेशद्वार से सीधे",
             "room no": "10", "map_file": ""},
            {"post": "Librarian", "names": "Mrs. Anita Deshmukh", "campus": "new campus", "building": "library building", "floor": "ground floor",
             "direction": "near reading hall", "direction_marathi": "वाचन कक्षाजवळ", "direction_hindi": "रीडिंग हॉल के पास",
             "room no": "101", "map_file": ""},
            {"post": "System Analyst", "names": "Mr. Rahul Sharma", "campus": "new campus", "building": "ahilya bhavan", "floor": "3rd floor",
             "direction": "IT section left wing", "direction_marathi": "IT विभाग डावी बाजू", "direction_hindi": "IT विभाग बाईं ओर",
             "room no": "305", "map_file": ""},
            {"post": "Exam Cell", "names": "Exam Section", "campus": "new campus", "building": "ahilya bhavan", "floor": "1st floor",
             "direction": "1st floor near stairs, left side", "direction_marathi": "1st मजला जिन्याजवळ डावीकडे", "direction_hindi": "1st मंजिल सीढ़ियों के पास बाईं ओर",
             "room no": "112", "map_file": ""},
            {"post": "Principal Office", "names": "Office", "campus": "old campus", "building": "main building", "floor": "1st floor",
             "direction": "1st floor centre corridor", "direction_marathi": "1st मजला मध्य कॉरिडॉर", "direction_hindi": "1st मंजिल बीच का कॉरिडॉर",
             "room no": "201", "map_file": ""},
        ]
        return pd.DataFrame(data)

df = load_data()

with st.sidebar:
    st.header("⚙️ Menu")
    st.write("🔳 **Gate QR:** App ka link copy karke QR banao. One QR for full campus.")
    st.divider()
    st.subheader("🔐 Admin Panel")
    pwd = st.text_input("Admin Password", type="password")
    if pwd == "admin123":
        st.success("Admin Login Done")
        st.caption("Admin can update Excel file to change any room. No coding needed.")
    elif pwd != "":
        st.error("Wrong Password")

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
        gmap_query = urllib.parse.quote(f"PAHSU {building} Solapur University {campus}")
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