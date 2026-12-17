import streamlit as st
import pandas as pd
import re
import io
import os
import json
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo

# ---------- 100% REAL EXCEL FILE STORAGE ----------
DATA_FILE = "WayFinder_Data.xlsx"
SETTINGS_FILE = "WayFinder_Settings.json"

DEFAULT_SETTINGS = {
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
    "easy": 12,
    "hard": 1,
}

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
# Excel me dikhne wale naam - Bilkul Excel jaisa
EXCEL_HEADERS = ["Post", "Name", "Campus", "Building", "Floor", "Direction EN", "Direction MR", "Direction HI", "Room No"]
COLUMN_WIDTHS = [14, 22, 14, 14, 13, 32, 32, 32, 10]

# ---------- REAL EXCEL BANANE WALA FUNCTION - 100% EXCEL ----------
def create_real_excel_file(df_to_save, filepath):
    """Bilkul Asli Excel File banayega - Header Blue, Filter, Freeze, Border, Width ke saath"""
    wb = Workbook()
    ws = wb.active
    ws.title = "WayFinder"
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0

    # Style - Excel jaisa
    header_fill = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")
    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    header_align = Alignment(horizontal="center", vertical="center", wrap_text=True)
    cell_font = Font(name="Calibri", size=11)
    cell_align = Alignment(horizontal="left", vertical="center", wrap_text=True)
    thin_border = Border(
        left=Side(style="thin", color="D1D5DB"),
        right=Side(style="thin", color="D1D5DB"),
        top=Side(style="thin", color="D1D5DB"),
        bottom=Side(style="thin", color="D1D5DB"),
    )
    alt_fill = PatternFill(start_color="EFF6FF", end_color="EFF6FF", fill_type="solid")

    # Header Row - Row 1
    for col_idx, h in enumerate(EXCEL_HEADERS, start=1):
        c = ws.cell(row=1, column=col_idx, value=h)
        c.fill = header_fill
        c.font = header_font
        c.alignment = header_align
        c.border = thin_border
    ws.row_dimensions[1].height = 28

    # Data Rows - Row 2 se
    # COLUMNS order alag hai, EXCEL_HEADERS order se map karo
    # COLUMNS = post, names, campus, building, floor, direction, direction_marathi, direction_hindi, room no
    # EXCEL_HEADERS = Post, Name, Campus, Building, Floor, Direction EN, MR, HI, Room No
    # Isliye mapping: post->Post, names->Name, campus->Campus, building->Building, floor->Floor, direction->EN, marathi->MR, hindi->HI, room no->Room No
    # Lekin COLUMNS me order: direction, marathi, hindi, room no - Excel me Room No last me hai, isliye alag se handle
    for r_idx, (_, row) in enumerate(df_to_save.iterrows(), start=2):
        values = [
            row.get("post", ""),
            row.get("names", ""),
            row.get("campus", ""),
            row.get("building", ""),
            row.get("floor", ""),
            row.get("direction", ""),
            row.get("direction_marathi", ""),
            row.get("direction_hindi", ""),
            row.get("room no", ""),
        ]
        for col_idx, val in enumerate(values, start=1):
            c = ws.cell(row=r_idx, column=col_idx, value=str(val) if val is not None else "")
            c.font = cell_font
            c.alignment = cell_align
            c.border = thin_border
            if r_idx % 2 == 0:
                c.fill = alt_fill
        ws.row_dimensions[r_idx].height = 22

    # Column Width
    for i, w in enumerate(COLUMN_WIDTHS, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w

    # Excel Table + Filter + Freeze - 100% Excel jaisa
    last_row = max(2, len(df_to_save) + 1)
    last_col = get_column_letter(len(EXCEL_HEADERS))
    ws.auto_filter.ref = f"A1:{last_col}{last_row}"
    ws.freeze_panes = "A2"  # Header Freeze - Scroll karne pe bhi Header dikhega
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    # Print Title - Har Page pe Header aayega
    ws.print_title_rows = "1:1"

    # Data Validation - Campus Column me Dropdown - Bilkul Excel jaisa
    from openpyxl.worksheet.datavalidation import DataValidation
    dv = DataValidation(type="list", formula1='"new campus,hospital,office"', allow_blank=True)
    dv.error = "Sirf new campus / hospital / office likho"
    dv.prompt = "Campus Chuno"
    ws.add_data_validation(dv)
    dv.add(f"C2:C{last_row + 100}")

    wb.save(filepath)
    return filepath

def save_data():
    try:
        df_to_save = st.session_state.df.copy()
        for c in COLUMNS:
            if c not in df_to_save.columns:
                df_to_save[c] = ""
        df_to_save = df_to_save[COLUMNS]
        # Real Excel File banao - .xlsx
        create_real_excel_file(df_to_save, DATA_FILE)
    except Exception as e:
        print("Save Error:", e)

def load_data():
    if os.path.exists(DATA_FILE):
        try:
            df = pd.read_excel(DATA_FILE, dtype=str).fillna("")
            # Header Map - Excel Header -> Code Column
            # Excel Header: Post, Name, Campus, Building, Floor, Direction EN, Direction MR, Direction HI, Room No
            rename_map = {
                "Post": "post", "Name": "names", "Campus": "campus", "Building": "building",
                "Floor": "floor", "Direction EN": "direction", "Direction MR": "direction_marathi",
                "Direction HI": "direction_hindi", "Room No": "room no",
                # Purane file ke liye bhi
                "post": "post", "names": "names", "campus": "campus", "building": "building",
                "floor": "floor", "direction": "direction", "direction_marathi": "direction_marathi",
                "direction_hindi": "direction_hindi", "room no": "room no"
            }
            df = df.rename(columns={k: v for k, v in rename_map.items() if k in df.columns})
            if len(df) == 0 or "post" not in df.columns:
                return pd.DataFrame(DEFAULT_DATA)
            for c in COLUMNS:
                if c not in df.columns:
                    df[c] = ""
            return df[COLUMNS]
        except Exception as e:
            print("Load Error:", e)
            return pd.DataFrame(DEFAULT_DATA)
    # Pehli baar hai toh Default se Real Excel File banao
    df = pd.DataFrame(DEFAULT_DATA)
    try:
        create_real_excel_file(df, DATA_FILE)
    except:
        pass
    return df

def save_settings():
    try:
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(st.session_state.settings, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(e)

def load_settings():
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                merged = DEFAULT_SETTINGS.copy()
                merged.update(data)
                return merged
        except:
            pass
    return DEFAULT_SETTINGS.copy()

if "settings" not in st.session_state:
    st.session_state.settings = load_settings()

try:
    params = st.query_params
    qr_place = params.get("place", "")
    display_settings = st.session_state.settings.copy()
    if qr_place == "hospital":
        display_settings.update({"app_title":"Hospital Finder","place_type":"Hospital","place_label":"Hospital","building_label":"Ward","person_label":"Doctor / Ward"})
    elif qr_place == "office":
        display_settings.update({"app_title":"Seva Finder","place_type":"Govt Office","place_label":"Office","building_label":"Block","person_label":"Officer / Room"})
    elif qr_place == "college" or qr_place == "campus":
        display_settings.update({"app_title":"WayFinder","place_type":"Campus","place_label":"Campus","building_label":"Building","person_label":"Person / Room"})
    else:
        display_settings = st.session_state.settings
except:
    display_settings = st.session_state.settings

S = display_settings
if "df" not in st.session_state:
    st.session_state.df = load_data()
df = st.session_state.df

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

st.markdown(f'<div class="big-title">📍 {S["app_title"]}</div>', unsafe_allow_html=True)
st.markdown(f'<div class="big-sub">{S["app_tagline"]} | Code: {S["code_no"]}</div>', unsafe_allow_html=True)
st.markdown(f"""
<div class="hero">
<b>{t('1 QR = Full Campus. No App Download. Scan -> Search -> Reach in 30 Seconds.','1 QR = पूर्ण Campus. App Download नाही. Scan -> Search -> 30 सेकंदात पोहोचा.','1 QR = पूरा Campus. App Download नहीं. Scan -> Search -> 30 सेकंड में पहुंचो.')}</b><br>
✅ {t('Mobile + Laptop','Mobile + Laptop','Mobile + Laptop')} | ✅ {t('Marathi + Hindi + English','मराठी + हिंदी + English','मराठी + हिंदी + English')} | ✅ {t('Campus + Hospital + Office','Campus + Hospital + Office','Campus + Hospital + Office')}
</div>
""", unsafe_allow_html=True)
st.caption(f"Type: {S['place_type']} | 👍 {st.session_state.settings.get('easy',12)} People Reached Easily | 💾 Real Excel File - Refresh pe bhi rahega | 📁 File: {DATA_FILE}")
st.divider()

# ---------- ADMIN ----------
with st.sidebar:
    st.header("⚙️ Menu")
    st.divider()
    st.subheader("🔐 Admin Panel")
    pwd = st.text_input("Admin Password", type="password")
    if pwd == "et18@2026":
        st.success("Admin Login Done")
        with st.expander("✏️ Title / Naam Badlo", expanded=False):
            new_title = st.text_input("App Title", value=st.session_state.settings["app_title"], key="edit_title")
            new_tag = st.text_input("Tagline", value=st.session_state.settings["app_tagline"], key="edit_tag")
            new_code = st.text_input("Code No", value=st.session_state.settings["code_no"], key="edit_code")
            new_gate = st.text_input("Gate Name", value=st.session_state.settings["gate_name"], key="edit_gate")
            if st.button("💾 Title Save", type="primary"):
                st.session_state.settings.update({"app_title": new_title, "app_tagline": new_tag, "code_no": new_code, "gate_name": new_gate})
                save_settings()
                st.success("Title Saved! Refresh pe bhi rahega.")
                st.rerun()
        with st.expander("🌍 Maps Link Badlo", expanded=False):
            st.caption("Google Maps me Location kholo -> Share -> Copy Link -> Yaha Paste karo")
            m_campus = st.text_input("📍 Campus Maps Link", value=st.session_state.settings.get("map_campus",""), key="map_c")
            m_hosp = st.text_input("🏥 Hospital Maps Link", value=st.session_state.settings.get("map_hospital",""), key="map_h")
            m_office = st.text_input("🏛️ Office Maps Link", value=st.session_state.settings.get("map_office",""), key="map_o")
            if st.button("💾 Maps Save", type="primary"):
                st.session_state.settings.update({"map_campus": m_campus, "map_hospital": m_hosp, "map_office": m_office})
                save_settings()
                st.success("Maps Saved! Refresh pe bhi rahega.")
                st.rerun()
        st.write("**1 Click Me Badlo (Preview ke liye):**")
        c1, c2, c3 = st.columns(3)
        with c1:
            if st.button("🏫 Campus"):
                st.session_state.settings.update({"app_title":"WayFinder","place_type":"Campus","place_label":"Campus","building_label":"Building","person_label":"Person / Room"})
                save_settings(); st.rerun()
        with c2:
            if st.button("🏥 Hospital"):
                st.session_state.settings.update({"app_title":"Hospital Finder","place_type":"Hospital","place_label":"Hospital","building_label":"Ward","person_label":"Doctor / Ward"})
                save_settings(); st.rerun()
        with c3:
            if st.button("🏛️ Office"):
                st.session_state.settings.update({"app_title":"Seva Finder","place_type":"Govt Office","place_label":"Office","building_label":"Block","person_label":"Officer / Room"})
                save_settings(); st.rerun()
        st.divider()

        # ===== 100% REAL EXCEL SYSTEM =====
        st.subheader("📊 Real Excel System - Admin Only")
        st.write(f"Total Entry: {len(df)} | File: {DATA_FILE}")
        st.caption("Ye Excel File Folder me banti hai. Excel me kholo toh 100% Excel lagega - Filter, Freeze, Colour sab ke saath.")

        # Excel jaisa Filter + Sort
        col_f1, col_f2 = st.columns(2)
        with col_f1:
            excel_search = st.text_input("🔍 Excel Search", placeholder="Naam / Post / Room...", key="excel_search")
        with col_f2:
            excel_campus_filter = st.selectbox("🏢 Campus Filter", ["All", "new campus", "hospital", "office"], key="excel_campus_filter")
        excel_sort = st.selectbox("↕️ Sort Karo", ["No Sort", "Name A-Z", "Name Z-A", "Room No - Chhota se Bada", "Room No - Bada se Chhota", "Post A-Z"], key="excel_sort")

        # Filter + Sort lagao - Excel jaisa
        display_df = st.session_state.df.copy()
        if excel_campus_filter != "All":
            display_df = display_df[display_df["campus"] == excel_campus_filter]
        if excel_search:
            s = excel_search.lower().strip()
            display_df = display_df[display_df.astype(str).apply(lambda x: x.str.lower().str.contains(s, na=False).any(), axis=1)]
        if excel_sort == "Name A-Z":
            display_df = display_df.sort_values("names")
        elif excel_sort == "Name Z-A":
            display_df = display_df.sort_values("names", ascending=False)
        elif excel_sort == "Post A-Z":
            display_df = display_df.sort_values("post")
        elif "Room No" in excel_sort:
            try:
                display_df["_room_num"] = pd.to_numeric(display_df["room no"], errors="coerce")
                display_df = display_df.sort_values("_room_num", ascending=("Chhota" in excel_sort)).drop(columns=["_room_num"])
            except:
                pass

        st.write(f"Showing: {len(display_df)} / {len(st.session_state.df)}")
        e1, e2 = st.columns(2)
        with e1:
            if st.button("➕ Add Row"):
                new = pd.DataFrame([{"post":"New","names":"New Name","campus":"new campus","building":"","floor":"","direction":"","direction_marathi":"","direction_hindi":"","room no":""}])
                st.session_state.df = pd.concat([st.session_state.df, new], ignore_index=True)
                save_data(); st.rerun()
        with e2:
            if st.button("🗑️ Delete All"):
                st.session_state.df = pd.DataFrame(columns=COLUMNS)
                save_data(); st.rerun()
        if st.button("🔄 Dummy Wapas"):
            st.session_state.df = pd.DataFrame(DEFAULT_DATA)
            save_data(); st.rerun()

        st.write("**✏️ Excel Table - Yaha Direct Edit Karo - Bilkul Excel Jaisa:**")
        # Data Editor - Excel ke Headers ke saath dikhao
        # Editor ke liye Display naam alag, Save ke liye wapas map karo
        editor_df = display_df.copy()
        # Editor me dikhane ke liye rename karo - Excel jaisa
        editor_df_renamed = editor_df.rename(columns={"post":"Post","names":"Name","campus":"Campus","building":"Building","floor":"Floor","direction":"Direction EN","direction_marathi":"Direction MR","direction_hindi":"Direction HI","room no":"Room No"})
        edited_renamed = st.data_editor(
            editor_df_renamed,
            num_rows="dynamic",
            use_container_width=True,
            hide_index=True,
            key="excel_editor",
            column_config={
                "Post": st.column_config.TextColumn("Post", width="medium", required=True),
                "Name": st.column_config.TextColumn("Name", width="medium", required=True),
                "Campus": st.column_config.SelectboxColumn("Campus", options=["new campus","hospital","office"], width="small", required=True),
                "Building": st.column_config.TextColumn("Building", width="small"),
                "Floor": st.column_config.TextColumn("Floor", width="small"),
                "Room No": st.column_config.TextColumn("Room No", width="small"),
                "Direction EN": st.column_config.TextColumn("Direction EN", width="medium"),
                "Direction MR": st.column_config.TextColumn("Direction MR", width="medium"),
                "Direction HI": st.column_config.TextColumn("Direction HI", width="medium"),
            }
        )
        if st.button("💾 EXCEL SAVE - Real Excel File Banao", type="primary"):
            edited_back = edited_renamed.rename(columns={"Post":"post","Name":"names","Campus":"campus","Building":"building","Floor":"floor","Direction EN":"direction","Direction MR":"direction_marathi","Direction HI":"direction_hindi","Room No":"room no"})
            if excel_search == "" and excel_campus_filter == "All" and excel_sort == "No Sort":
                st.session_state.df = edited_back[COLUMNS].copy()
            else:
                st.warning("Filter / Sort laga hai - Filter hatake SAVE karo, nahi toh sirf dikh raha Data Save hoga.")
                st.session_state.df = edited_back[COLUMNS].copy()
            st.session_state.df = st.session_state.df.fillna("")
            save_data()
            st.success(f"✅ Real Excel File Ban Gayi! File: {DATA_FILE}")
            st.rerun()

        st.divider()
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
                save_data()
                st.success("Added! Real Excel File me Save ho gaya.")
                st.rerun()

        st.markdown("**🗑️ Har Line Delete Karo:**")
        for idx, row in st.session_state.df.iterrows():
            col1, col2 = st.columns([4, 1])
            with col1:
                st.write(f"{row.get('post','')} - {row.get('names','')} | Room {row.get('room no','')}")
            with col2:
                if st.button("🗑️", key=f"del_{idx}"):
                    st.session_state.df = st.session_state.df.drop(idx).reset_index(drop=True)
                    save_data()
                    st.rerun()

        st.divider()
        st.write("**⬇️ Real Excel File - Download / Upload:**")
        if os.path.exists(DATA_FILE):
            with open(DATA_FILE, "rb") as f:
                excel_bytes = f.read()
            st.download_button("⬇️ Real Excel Download (.xlsx)", data=excel_bytes, file_name="WayFinder_Real_Excel.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
            st.success(f"📁 Folder me File hai: {DATA_FILE} - {len(st.session_state.df)} Rows")
        else:
            st.warning("File abhi bani nahi, SAVE dabao toh ban jayegi.")
        st.download_button("⬇️ CSV Backup", data=st.session_state.df.to_csv(index=False).encode('utf-8'), file_name="WayFinder_Excel.csv", mime="text/csv")
        up = st.file_uploader("⬆️ Excel File Wapas Daalo (.xlsx / .csv)", type=["csv", "xlsx"])
        if up is not None:
            try:
                if up.name.endswith(".xlsx"):
                    up_df = pd.read_excel(up, dtype=str).fillna("")
                    rename_map = {"Post":"post","Name":"names","Campus":"campus","Building":"building","Floor":"floor","Direction EN":"direction","Direction MR":"direction_marathi","Direction HI":"direction_hindi","Room No":"room no"}
                    up_df = up_df.rename(columns={k:v for k,v in rename_map.items() if k in up_df.columns})
                else:
                    up_df = pd.read_csv(up, dtype=str).fillna("")
                for c in COLUMNS:
                    if c not in up_df.columns:
                        up_df[c] = ""
                st.session_state.df = up_df[COLUMNS].copy()
                save_data()
                st.success("Excel Upload Ho Gaya! Real Excel File ban gayi.")
                st.rerun()
            except Exception as e:
                st.error(f"Upload Error: {e}")
        if st.button("🔄 Real Excel File Dobara Banao - Format Fix Karo"):
            save_data()
            st.success("Real Excel File Dobara Ban Gayi.")
            st.rerun()
    elif pwd != "":
        st.error("Wrong Password")

# ---------- SEARCH ----------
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

# ---------- CARDS - NEW STYLE INDOOR NAV ----------
if "open_nav" not in st.session_state:
    st.session_state.open_nav = None

for idx, row in filtered.iterrows():
    if lang == "मराठी":
        dir_text = row.get('direction_marathi','') or row.get('direction','')
    elif lang == "हिंदी":
        dir_text = row.get('direction_hindi','') or row.get('direction','')
    else:
        dir_text = row.get('direction','')
    if S["place_type"] == "Hospital":
        map_link = S.get("map_hospital","")
    elif S["place_type"] == "Govt Office":
        map_link = S.get("map_office","")
    else:
        map_link = S.get("map_campus","")

    st.markdown(f"""
    <div class="card">
        <div style="display:flex;justify-content:space-between;align-items:center;">
            <span class="room">{row.get('names','')}</span>
            <span class="badge">{row.get('post','')}</span>
        </div>
        <div style="margin-top:6px;color:#475569;font-size:14px;">🏢 {row.get('building','')} | {row.get('floor','')} | Room No: <b>{row.get('room no','')}</b></div>
        <div class="dir">📍 {dir_text}</div>
    </div>
    """, unsafe_allow_html=True)

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        if st.button("✅ Easy", key=f"easy_{idx}"):
            st.session_state.settings["easy"] = st.session_state.settings.get("easy",12) + 1
            save_settings(); st.rerun()
    with c2:
        if st.button("😕 Hard", key=f"hard_{idx}"):
            st.session_state.settings["hard"] = st.session_state.settings.get("hard",1) + 1
            save_settings(); st.rerun()
    with c3:
        if map_link:
            st.link_button("🗺️ Maps", map_link)
    with c4:
        if st.button("🧭 Indoor Nav", key=f"nav_{idx}"):
            if st.session_state.open_nav == idx:
                st.session_state.open_nav = None
            else:
                st.session_state.open_nav = idx
            st.rerun()

    # ===== NEW STYLE - TIMELINE + VISUAL MAP =====
    if st.session_state.open_nav == idx:
        building = str(row.get('building',''))
        floor = str(row.get('floor','')).lower()
        room_no = str(row.get('room no',''))
        person = str(row.get('names',''))
        gate = S.get('gate_name','Main Gate')

        # Floor ke hisab se Emoji + Text
        if "ground" in floor:
            floor_icon = "🟢"
            floor_step = t("Ground Floor pe hi raho - No Lift Needed", "Ground Floor वरच रहा - Lift नको", "Ground Floor पर ही रहो - Lift नहीं चाहिए")
            floor_time = "0 min"
        elif "1st" in floor or floor.strip().startswith("1"):
            floor_icon = "🛗"
            floor_step = t("Lift / Stairs se 1st Floor pe jao", "Lift / जिना ने 1st मजल्यावर जा", "Lift / सीढ़ी से 1st मंजिल पर जाओ")
            floor_time = "1 min"
        else:
            floor_icon = "🛗"
            floor_step = t(f"Lift / Stairs se {row.get('floor','')} pe jao", f"Lift / जिना ने {row.get('floor','')} वर जा", f"Lift / सीढ़ी से {row.get('floor','')} पर जाओ")
            floor_time = "2 min"

        # Timeline Style - Ek hi HTML me poora Route
        st.markdown(f"""
        <div style="background:white;border:2px solid #1e3a8a;border-radius:16px;padding:0px;overflow:hidden;margin:8px 0px 16px 0px;box-shadow:0 6px 20px rgba(30,58,138,0.15)">
            <div style="background:linear-gradient(135deg,#1e3a8a,#2563eb);color:white;padding:14px 16px;display:flex;justify-content:space-between;align-items:center">
                <div><b style="font-size:16px">🧭 INDOOR NAVIGATION</b><br><span style="font-size:13px;opacity:.9">{person} • Room {room_no}</span></div>
                <div style="background:white;color:#1e3a8a;padding:6px 10px;border-radius:20px;font-size:12px;font-weight:800">⏱️ 2 MIN</div>
            </div>
            <div style="padding:16px">
                <div style="display:flex;gap:12px;margin-bottom:4px"><div style="font-size:22px">📍</div><div><b>{gate} - START</b><br><span style="color:#64748b;font-size:13px">{t('Entry lo, Board dekho','Entry घ्या, Board बघा','Entry लो, Board देखो')}</span></div></div>
                <div style="margin-left:11px;border-left:3px dashed #2563eb;height:18px"></div>
                <div style="display:flex;gap:12px;margin-bottom:4px"><div style="font-size:22px">🏢</div><div><b>{building} - ENTRY</b><br><span style="color:#64748b;font-size:13px">{t('Seedha Building ki taraf jao','सरळ Building कडे जा','सीधे Building की तरफ जाओ')}</span></div></div>
                <div style="margin-left:11px;border-left:3px dashed #2563eb;height:18px"></div>
                <div style="display:flex;gap:12px;margin-bottom:4px"><div style="font-size:22px">{floor_icon}</div><div><b>{row.get('floor','').upper()} - {floor_time}</b><br><span style="color:#64748b;font-size:13px">{floor_step}</span></div></div>
                <div style="margin-left:11px;border-left:3px dashed #2563eb;height:18px"></div>
                <div style="display:flex;gap:12px;margin-bottom:4px"><div style="font-size:22px">🚶</div><div><b>CORRIDOR</b><br><span style="color:#64748b;font-size:13px">{dir_text}</span></div></div>
                <div style="margin-left:11px;border-left:3px dashed #2563eb;height:18px"></div>
                <div style="display:flex;gap:12px"><div style="font-size:22px">🎉</div><div><b style="color:#16a34a">ROOM {room_no} - YOU REACHED!</b><br><span style="color:#64748b;font-size:13px">{t('Tum pahunch gaye!','तुम्ही पोहोचलात!','तुम पहुंच गए!')}</span></div></div>
                <div style="margin-top:14px;background:#f0fdf4;border:1px solid #bbf7d0;border-radius:10px;padding:10px;text-align:center;font-size:13px">
                    🚶 <b>Gate → Building → Floor → Room</b> &nbsp;|&nbsp; 📍 {building} &nbsp;|&nbsp; ⏱️ 2 Min &nbsp;|&nbsp; ✅ Easy
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)

        if st.button("❌ Close Navigation", key=f"close_nav_{idx}"):
            st.session_state.open_nav = None
            st.rerun()

st.divider()
st.caption("WayFinder - ET-18 | Real Excel File me Saved hai - Refresh / Close ke baad bhi rahega.")