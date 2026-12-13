"""WayFinder - multi-site indoor navigation.

Every college / hospital / office gets its OWN link and QR code:
    https://your-app/?site=abc-college                (whole site)
    https://your-app/?site=abc-college&b=Building%20A (one building only)

Scanning a QR opens ONLY that site (or that building). Opening the bare URL shows a
neutral "please scan the QR code" page - the list of sites is never public.

Run:  streamlit run app.py        Admin password: ADMIN_PWD in .streamlit/secrets.toml
"""
import hmac
import html
import io
import re
import sqlite3
import zipfile
from contextlib import closing
from urllib.parse import quote

import pandas as pd
import streamlit as st

# ======================================================================
# PAGE SETUP
# ======================================================================
_admin_view = bool(st.session_state.get("is_admin")) and st.session_state.get("view") == "Admin workspace"
st.set_page_config(page_title="WayFinder", page_icon="📍",
                   layout="wide" if _admin_view else "centered",
                   initial_sidebar_state="expanded" if st.query_params.get("admin") == "1" else "collapsed")

DB_PATH = "wayfinder.db"

# A "kind" only decides the wording on the page. Sites themselves are created in the admin panel.
KINDS = {
    "campus": {"label": "College / Campus", "building_label": "Building", "person_label": "Person / Room",
               "default_map": "https://www.google.com/maps"},
    "hospital": {"label": "Hospital", "building_label": "Ward", "person_label": "Doctor / Ward",
                 "default_map": "https://www.google.com/maps"},
    "office": {"label": "Office", "building_label": "Block", "person_label": "Officer / Room",
               "default_map": "https://www.google.com/maps"},
}

ENTRY_COLS = ["post", "name", "site", "building", "floor", "room",
              "direction_en", "direction_mr", "direction_hi"]
SHEET_COLS = [c for c in ENTRY_COLS if c != "site"]
REQUIRED = ["post", "name", "room"]

# Column names used by the previous versions' CSV backups
LEGACY_RENAME = {"names": "name", "room no": "room", "direction": "direction_en",
                 "direction_marathi": "direction_mr", "direction_hindi": "direction_hi"}

DEMO_SITES = [
    ("campus", "Demo College", "campus", "Main Gate"),
    ("hospital", "Demo Hospital", "hospital", "Main Gate"),
    ("office", "Demo Office", "office", "Main Gate"),
]
SEED = [
    ("Director", "Dr. Sample Director", "campus", "Building A", "2nd floor", "215",
     "2nd floor right side last cabin", "2nd मजला उजवीकडे शेवटची केबिन", "2nd मंजिल दाईं ओर आखिरी केबिन"),
    ("HOD", "Dr. Sample HOD", "campus", "Building A", "2nd floor", "232",
     "2nd floor right side", "2nd मजला उजवीकडे", "2nd मंजिल दाईं ओर"),
    ("Library", "Library", "campus", "Building C", "Ground floor", "101",
     "Near reading hall", "वाचन कक्षाजवळ", "रीडिंग हॉल के पास"),
    ("Doctor", "Dr. Sample Doctor", "hospital", "Ward A", "2nd floor", "201",
     "2nd floor right side", "2nd मजला उजवीकडे", "2nd मंजिल दाईं ओर"),
    ("OPD", "OPD Counter", "hospital", "Ward A", "Ground floor", "10",
     "Straight from entrance", "प्रवेशद्वारातून सरळ", "प्रवेशद्वार से सीधे"),
    ("Officer", "Sample Officer", "office", "Block A", "2nd floor", "205",
     "2nd floor left side", "2nd मजला डावीकडे", "2nd मंजिल बाईं ओर"),
    ("Clerk", "Sample Clerk", "office", "Block A", "1st floor", "102",
     "1st floor centre", "1st मजला मध्यभागी", "1st मंजिल बीच में"),
]

LANGS = {"English": "en", "मराठी": "mr", "हिंदी": "hi"}
TR = {
    "hero": {"en": "No app download. Scan → Search → Reach in 30 seconds.",
             "mr": "App डाउनलोड नाही. स्कॅन → शोधा → 30 सेकंदात पोहोचा.",
             "hi": "ऐप डाउनलोड नहीं. स्कैन → खोजें → 30 सेकंड में पहुंचें."},
    "landing": {"en": "Please scan the QR code at the entrance of the building you are visiting.",
                "mr": "कृपया आपण भेट देत असलेल्या इमारतीच्या प्रवेशद्वारावरील QR कोड स्कॅन करा.",
                "hi": "कृपया जिस इमारत में आप जा रहे हैं उसके प्रवेश द्वार पर लगा QR कोड स्कैन करें।"},
    "unavailable": {"en": "This guide is currently unavailable. Please ask at the reception.",
                    "mr": "हे मार्गदर्शन सध्या उपलब्ध नाही. कृपया रिसेप्शनवर विचारा.",
                    "hi": "यह गाइड अभी उपलब्ध नहीं है। कृपया रिसेप्शन पर पूछें।"},
    "search": {"en": "Search", "mr": "शोधा", "hi": "खोजें"},
    "placeholder": {"en": "Director / Library / Room 215...",
                    "mr": "संचालक / ग्रंथालय / खोली 215...",
                    "hi": "निदेशक / लाइब्रेरी / कमरा 215..."},
    "found": {"en": "Found {n} result(s)", "mr": "{n} निकाल सापडले", "hi": "{n} परिणाम मिले"},
    "none": {"en": "No match found. Try a shorter word or a room number.",
             "mr": "काहीही सापडले नाही. लहान शब्द किंवा खोली क्रमांक वापरा.",
             "hi": "कुछ नहीं मिला। छोटा शब्द या कमरा नंबर आज़माएं।"},
    "room": {"en": "Room", "mr": "खोली", "hi": "कमरा"},
    "direction": {"en": "Indoor direction", "mr": "आतील दिशा", "hi": "अंदर की दिशा"},
    "maps": {"en": "🌍 Open in Maps", "mr": "🌍 नकाशा उघडा", "hi": "🌍 मैप खोलें"},
    "steps": {"en": "🏢 Indoor steps", "mr": "🏢 आतील मार्ग", "hi": "🏢 अंदर का रास्ता"},
    "step1": {"en": "Enter {b} from {g}", "mr": "{g} मधून {b} मध्ये प्रवेश करा",
              "hi": "{g} से {b} में प्रवेश करें"},
    "step2": {"en": "Go to {f}", "mr": "{f} वर जा", "hi": "{f} पर जाएं"},
    "browse": {"en": "Or browse all places", "mr": "किंवा सर्व ठिकाणे पहा", "hi": "या सभी जगहें देखें"},
    "route": {"en": "Your route", "mr": "तुमचा मार्ग", "hi": "आपका रास्ता"},
    "reach_gate": {"en": "Reach {g}", "mr": "{g} येथे पोहोचा", "hi": "{g} पर पहुंचें"},
    "directions": {"en": "🧭 Directions to gate", "mr": "🧭 गेटपर्यंत मार्ग", "hi": "🧭 गेट तक रास्ता"},
    "arrive": {"en": "You have arrived: Room {r}", "mr": "तुम्ही पोहोचलात: खोली {r}",
               "hi": "आप पहुंच गए: कमरा {r}"},
    "easy": {"en": "👍 Easy", "mr": "👍 सोपे", "hi": "👍 आसान"},
    "hard": {"en": "👎 Difficult", "mr": "👎 अवघड", "hi": "👎 मुश्किल"},
    "thanks": {"en": "Thanks for your feedback!", "mr": "अभिप्रायाबद्दल धन्यवाद!",
               "hi": "फ़ीडबैक के लिए धन्यवाद!"},
    "reached": {"en": "{n} people reached easily", "mr": "{n} लोक सहज पोहोचले",
                "hi": "{n} लोग आसानी से पहुंचे"},
    "how": {"en": "**How it works:** 1) Scan the QR at the gate  2) Search a name or room  3) Follow the steps",
            "mr": "**कसे वापरावे:** 1) गेटवरील QR स्कॅन करा  2) नाव किंवा खोली शोधा  3) मार्ग फॉलो करा",
            "hi": "**कैसे इस्तेमाल करें:** 1) गेट पर QR स्कैन करें  2) नाम या कमरा खोजें  3) रास्ता फॉलो करें"},
}


def t(key: str, **kw) -> str:
    return TR[key][st.session_state.get("lang_code", "en")].format(**kw)


# ======================================================================
# DATABASE
# ======================================================================
def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with closing(db()) as c, c:
        c.execute("""CREATE TABLE IF NOT EXISTS sites (
            slug TEXT PRIMARY KEY, name TEXT NOT NULL, kind TEXT NOT NULL DEFAULT 'campus',
            tagline TEXT DEFAULT '', gate TEXT DEFAULT 'Main Gate', map_url TEXT DEFAULT '',
            code_no TEXT DEFAULT '', active INTEGER DEFAULT 1, created TEXT DEFAULT CURRENT_TIMESTAMP)""")
        c.execute("""CREATE TABLE IF NOT EXISTS entries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            post TEXT, name TEXT, site TEXT, building TEXT, floor TEXT, room TEXT,
            direction_en TEXT, direction_mr TEXT, direction_hi TEXT)""")
        c.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)")
        c.execute("""CREATE TABLE IF NOT EXISTS feedback (
            id INTEGER PRIMARY KEY AUTOINCREMENT, site TEXT, room TEXT, easy INTEGER,
            ts TEXT DEFAULT CURRENT_TIMESTAMP)""")
        c.execute("""CREATE TABLE IF NOT EXISTS visits (
            id INTEGER PRIMARY KEY AUTOINCREMENT, site TEXT, building TEXT,
            ts TEXT DEFAULT CURRENT_TIMESTAMP)""")

        # ---- migrate the previous single-site schema (column "place" -> "site") ----
        for table in ("entries", "feedback"):
            cols = [r["name"] for r in c.execute(f"PRAGMA table_info({table})")]
            if "place" in cols and "site" not in cols:
                c.execute(f"ALTER TABLE {table} RENAME COLUMN place TO site")
        st_ = {r["key"]: r["value"] for r in c.execute("SELECT key, value FROM settings")}
        for (slug,) in c.execute("SELECT DISTINCT site FROM entries WHERE site IS NOT NULL").fetchall():
            if not c.execute("SELECT 1 FROM sites WHERE slug=?", (slug,)).fetchone():
                kind = slug if slug in KINDS else "campus"
                c.execute("INSERT INTO sites (slug,name,kind,tagline,gate,map_url,code_no) VALUES (?,?,?,?,?,?,?)",
                          (slug, st_.get(f"title_{slug}", slug.title()), kind, st_.get("tagline", ""),
                           st_.get(f"gate_{slug}", "Main Gate"), st_.get(f"map_{slug}", ""),
                           st_.get("code_no", "")))

        # ---- first run only: demo data (never re-seeded after "delete") ----
        if not c.execute("SELECT 1 FROM settings WHERE key='seeded'").fetchone():
            if not c.execute("SELECT 1 FROM sites LIMIT 1").fetchone():
                c.executemany("INSERT INTO sites (slug,name,kind,gate,tagline) VALUES (?,?,?,?,?)",
                              [(s, n, k, g, "Indoor + Outdoor Navigation") for s, n, k, g in DEMO_SITES])
                c.executemany(f"INSERT INTO entries ({','.join(ENTRY_COLS)}) "
                              f"VALUES ({','.join('?' * len(ENTRY_COLS))})", SEED)
            c.execute("INSERT OR IGNORE INTO settings VALUES ('seeded','1')")


def q_all(sql, args=()):
    with closing(db()) as c:
        return [dict(r) for r in c.execute(sql, args).fetchall()]


def q_df(sql, args=()):
    with closing(db()) as c:
        return pd.read_sql_query(sql, c, params=args)


@st.cache_data(ttl=30, show_spinner=False)
def load_entries(site: str) -> pd.DataFrame:
    return q_df(f"SELECT id, {','.join(SHEET_COLS)} FROM entries WHERE site=? ORDER BY building, room", (site,))


@st.cache_data(ttl=30, show_spinner=False)
def load_settings() -> dict:
    return {r["key"]: r["value"] for r in q_all("SELECT key, value FROM settings")}


def save_setting(key: str, value: str):
    with closing(db()) as c, c:
        c.execute("INSERT INTO settings VALUES (?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                  (key, value))
    load_settings.clear()


def replace_entries(site: str, df: pd.DataFrame):
    d = df[SHEET_COLS].copy()
    d["site"] = site
    with closing(db()) as c, c:
        c.execute("DELETE FROM entries WHERE site=?", (site,))
        c.executemany(f"INSERT INTO entries ({','.join(ENTRY_COLS)}) VALUES ({','.join('?' * len(ENTRY_COLS))})",
                      d[ENTRY_COLS].values.tolist())
    load_entries.clear()


def list_sites() -> list[dict]:
    return q_all("SELECT * FROM sites ORDER BY name COLLATE NOCASE")


def get_site(slug: str) -> dict | None:
    rows = q_all("SELECT * FROM sites WHERE slug=?", (slug,))
    return rows[0] if rows else None


def upsert_site(slug, name, kind, tagline, gate, map_url, code_no, active=1):
    with closing(db()) as c, c:
        c.execute("""INSERT INTO sites (slug,name,kind,tagline,gate,map_url,code_no,active)
                     VALUES (?,?,?,?,?,?,?,?)
                     ON CONFLICT(slug) DO UPDATE SET name=excluded.name, kind=excluded.kind,
                     tagline=excluded.tagline, gate=excluded.gate, map_url=excluded.map_url,
                     code_no=excluded.code_no, active=excluded.active""",
                  (slug, name, kind, tagline, gate, map_url, code_no, int(active)))


def delete_site(slug: str):
    with closing(db()) as c, c:
        for table in ("entries", "feedback", "visits"):
            c.execute(f"DELETE FROM {table} WHERE site=?", (slug,))
        c.execute("DELETE FROM sites WHERE slug=?", (slug,))
        c.execute("DELETE FROM settings WHERE key=?", (f"undo_{slug}",))
    load_entries.clear()
    load_settings.clear()


def add_feedback(site: str, room: str, easy: bool):
    with closing(db()) as c, c:
        c.execute("INSERT INTO feedback (site, room, easy) VALUES (?,?,?)", (site, room, int(easy)))


def log_visit(site: str, building: str):
    with closing(db()) as c, c:
        c.execute("INSERT INTO visits (site, building) VALUES (?,?)", (site, building))


def easy_count(site: str) -> int:
    return q_all("SELECT COALESCE(SUM(easy),0) AS n FROM feedback WHERE site=?", (site,))[0]["n"]


def buildings_of(site: str) -> list[str]:
    rows = q_all("SELECT DISTINCT building FROM entries WHERE site=? AND building<>'' ORDER BY building", (site,))
    return [r["building"] for r in rows]


# ======================================================================
# HELPERS
# ======================================================================
def esc(v) -> str:
    return html.escape("" if v is None or (isinstance(v, float) and pd.isna(v)) else str(v))


def safe_url(url: str, fallback="https://www.google.com/maps") -> str:
    url = (url or "").strip()
    return url if url.startswith(("https://", "http://")) else fallback


def directions_url(map_url: str, name: str, gate: str) -> str:
    """Google Maps turn-by-turn link from the visitor's current location to the gate."""
    m = (re.search(r"@(-?\d+\.\d+),(-?\d+\.\d+)", map_url or "")
         or re.search(r"!3d(-?\d+\.\d+)!4d(-?\d+\.\d+)", map_url or "")
         or re.search(r"[?&](?:q|query|ll|destination)=(-?\d+\.\d+),(-?\d+\.\d+)", map_url or ""))
    dest = f"{m.group(1)},{m.group(2)}" if m else quote(f"{name} {gate}")
    return f"https://www.google.com/maps/dir/?api=1&destination={dest}"


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:40]


SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]{2,39}$")


def guess_base_url() -> str:
    try:
        host = st.context.headers.get("Host")
        if host:
            return f"{'http' if host.startswith(('localhost', '127.')) else 'https'}://{host}"
    except Exception:
        pass
    return "https://your-app.streamlit.app"


def get_base_url() -> str:
    return load_settings().get("base_url") or guess_base_url()


def site_link(base: str, slug: str, building: str | None = None) -> str:
    link = f"{base.rstrip('/')}/?site={slug}"
    return link + (f"&b={quote(building)}" if building else "")


@st.cache_data(show_spinner=False)
def make_qr(link: str, caption: str = "") -> bytes:
    import qrcode
    from PIL import Image, ImageDraw, ImageFont
    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=10, border=3)
    qr.add_data(link)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    img = (img.get_image() if hasattr(img, "get_image") else img).convert("RGB")
    if caption and caption.isascii():  # the built-in font has no Devanagari glyphs
        try:
            font = ImageFont.load_default(size=22)
        except TypeError:
            font = ImageFont.load_default()
        w, h = img.size
        canvas = Image.new("RGB", (w, h + 56), "white")
        canvas.paste(img, (0, 0))
        d = ImageDraw.Draw(canvas)
        d.text(((w - d.textlength(caption, font=font)) / 2, h + 12), caption, fill="black", font=font)
        img = canvas
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def qr_available() -> bool:
    try:
        import qrcode  # noqa: F401
        from PIL import Image  # noqa: F401
        return True
    except ImportError:
        return False


def build_zip(base: str) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for s in list_sites():
            z.writestr(f"{s['slug']}/site_{s['slug']}.png", make_qr(site_link(base, s["slug"]), s["name"]))
            for i, b in enumerate(buildings_of(s["slug"])):
                z.writestr(f"{s['slug']}/building_{slugify(b) or i + 1}.png",
                           make_qr(site_link(base, s["slug"], b), f"{s['name']} - {b}"))
    return buf.getvalue()


def clean_and_validate(df: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    df = df.copy()
    for col in SHEET_COLS:
        if col not in df.columns:
            df[col] = ""
    df = df[SHEET_COLS].fillna("").astype(str).apply(lambda s: s.str.strip())
    df = df[~(df == "").all(axis=1)].reset_index(drop=True)
    errors = []
    for i, row in df.iterrows():
        for col in REQUIRED:
            if not row[col]:
                errors.append(f"Row {i + 1} ({row['post'] or row['name'] or 'blank'}): '{col}' is required.")
    dups = df[df.duplicated(["building", "room"], keep=False) & (df["room"] != "")]
    for _, row in dups.drop_duplicates(["building", "room"]).iterrows():
        errors.append(f"Duplicate room: {row['building'] or '(no building)'} / {row['room']}.")
    return df, errors


def search(df: pd.DataFrame, query: str) -> pd.DataFrame:
    q = query.lower().strip()
    if not q:
        return df
    q = re.sub(r"\broom\b\.?|\bno\b\.?", " ", q).strip()
    if q.isdigit():
        return df[df["room"].str.strip() == q]
    hay = (df["post"] + " " + df["name"] + " " + df["room"] + " " + df["building"]
           + " " + df["floor"]).str.lower()
    mask = pd.Series(True, index=df.index)
    for token in q.split():
        mask &= hay.str.contains(re.escape(token), na=False)
    return df[mask]


# ======================================================================
# STYLE
# ======================================================================
st.markdown("""
<style>
#MainMenu, footer, header [data-testid="stToolbar"] {visibility:hidden;}
.card{background:#fff;padding:16px;border-radius:12px;margin:12px 0 6px;border-left:5px solid #1e3a8a;box-shadow:0 2px 8px rgba(0,0,0,.08)}
.room{font-size:22px;font-weight:800;color:#111827}
.who{font-weight:700;margin-top:4px;color:#111827}
.badge{background:#dbeafe;color:#1e3a8a;padding:5px 12px;border-radius:20px;font-size:12px;font-weight:700}
.dir{background:#f1f5f9;padding:10px;border-radius:8px;margin-top:8px;font-size:14px;color:#1f2937}
.big-title{font-size:44px;font-weight:900;line-height:1.1;text-align:center;
  background:linear-gradient(90deg,#1e3a8a,#2563eb,#06b6d4);-webkit-background-clip:text;-webkit-text-fill-color:transparent}
.big-sub{text-align:center;font-size:15px;font-weight:700;color:#475569;margin-bottom:10px}
.hero{background:linear-gradient(135deg,#1e3a8a,#2563eb);color:#fff;padding:16px;border-radius:14px;margin-bottom:12px;text-align:center}
.stButton>button,.stLinkButton>a{min-height:46px;border-radius:10px}
.stTextInput input{font-size:16px;min-height:50px;border-radius:12px}
@media (max-width:768px){.block-container{padding:10px!important}.big-title{font-size:34px}}
</style>
""", unsafe_allow_html=True)

init_db()

# ======================================================================
# ADMIN: DATA SHEET (per site)
# ======================================================================
SHEET_CONFIG = {
    "post": st.column_config.TextColumn("Post *", width="small", help="Designation, e.g. Director, OPD, Clerk"),
    "name": st.column_config.TextColumn("Name *", width="medium"),
    "building": st.column_config.TextColumn("Building / Ward / Block", width="small"),
    "floor": st.column_config.TextColumn("Floor", width="small"),
    "room": st.column_config.TextColumn("Room *", width="small"),
    "direction_en": st.column_config.TextColumn("Direction (EN)", width="large"),
    "direction_mr": st.column_config.TextColumn("Direction (MR)", width="large"),
    "direction_hi": st.column_config.TextColumn("Direction (HI)", width="large"),
}


def commit(site: str, clean: pd.DataFrame):
    save_setting(f"undo_{site}", load_entries(site)[SHEET_COLS].to_csv(index=False))
    replace_entries(site, clean)
    st.session_state.sheet_ver = st.session_state.get("sheet_ver", 0) + 1


def undo_last(site: str) -> bool:
    prev = load_settings().get(f"undo_{site}")
    if prev is None:
        return False
    raw = pd.read_csv(io.StringIO(prev), dtype=str).fillna("")
    clean, _ = clean_and_validate(raw)
    commit(site, clean)
    return True


def read_upload(up) -> pd.DataFrame:
    if up.name.lower().endswith((".xlsx", ".xls")):
        raw = pd.read_excel(up, dtype=str)
    else:
        raw = pd.read_csv(io.BytesIO(up.getvalue()), dtype=str)
    raw.columns = [str(c).strip().lower() for c in raw.columns]
    return raw.rename(columns=LEGACY_RENAME)


def show_errors(errors):
    for e in errors[:8]:
        st.error(e)
    if len(errors) > 8:
        st.caption(f"...and {len(errors) - 8} more.")


def sheet_editor(site: dict):
    slug = site["slug"]
    full = load_entries(slug).fillna("").copy()
    ver = st.session_state.setdefault("sheet_ver", 0)

    m1, m2 = st.columns(2)
    m1.metric("Entries in this site", len(full))
    m2.metric("Buildings", full["building"].replace("", pd.NA).nunique())

    text_f = st.text_input("🔎 Filter rows", placeholder="Type a name, post, room or building...",
                           key=f"sheet_search_{slug}")
    view = search(full, text_f) if text_f.strip() else full
    view = view.reset_index(drop=True)

    toolbar = st.container()

    edited = st.data_editor(
        view, key=f"sheet_{slug}_{ver}_{text_f}", num_rows="dynamic", use_container_width=True,
        height=520, hide_index=True, column_order=SHEET_COLS, column_config=SHEET_CONFIG,
    )
    st.caption("Click a cell to edit · Add rows with **+** at the bottom · Tick the box at the left of a row "
               "and press **Delete** (or the 🗑 icon) to remove it · Click a header to sort · "
               "You can **copy cells from Excel / Google Sheets and paste** here · Save before changing the filter.")

    base = view[SHEET_COLS].fillna("").astype(str).reset_index(drop=True)
    now = edited[SHEET_COLS].fillna("").astype(str).reset_index(drop=True)
    dirty = not base.equals(now)

    with toolbar:
        b1, b2, b3, b4 = st.columns([1.4, 1.4, 1.4, 2])
        save = b1.button("💾 Save changes", type="primary", disabled=not dirty,
                         use_container_width=True, key=f"save_{slug}")
        if b2.button("↺ Discard edits", disabled=not dirty, use_container_width=True, key=f"disc_{slug}"):
            st.session_state.sheet_ver = ver + 1
            st.rerun()
        has_undo = load_settings().get(f"undo_{slug}") is not None
        if b3.button("↩️ Undo last save", disabled=not has_undo, use_container_width=True, key=f"undo_{slug}"):
            undo_last(slug)
            st.toast("Previous version restored")
            st.rerun()
        b4.markdown("🟠 **Unsaved changes**" if dirty else "🟢 All changes saved")

    if save:
        keep = full[~full["id"].isin(view["id"])]
        clean, errors = clean_and_validate(pd.concat([keep[SHEET_COLS], edited[SHEET_COLS]], ignore_index=True))
        if errors:
            show_errors(errors)
        else:
            commit(slug, clean)
            st.toast("Saved ✅")
            st.rerun()

    if view.empty:
        st.info("No rows yet. Use the **+** at the bottom of the table, the Quick add form, or import a file.")

    with st.expander("➕ Quick add (form)"):
        st.caption("Save any grid edits first - adding an entry reloads the sheet.")
        with st.form(f"quick_add_{slug}", clear_on_submit=True):
            a1, a2, a3 = st.columns(3)
            q_post, q_name, q_room = a1.text_input("Post *"), a2.text_input("Name *"), a3.text_input("Room *")
            c1, c2 = st.columns(2)
            q_building = c1.text_input("Building / Ward / Block")
            q_floor = c2.text_input("Floor")
            d1, d2, d3 = st.columns(3)
            q_en, q_mr, q_hi = d1.text_input("Direction (EN)"), d2.text_input("Direction (MR)"), d3.text_input("Direction (HI)")
            if st.form_submit_button("Add entry", type="primary"):
                new = pd.DataFrame([{"post": q_post, "name": q_name, "building": q_building, "floor": q_floor,
                                     "room": q_room, "direction_en": q_en, "direction_mr": q_mr, "direction_hi": q_hi}])
                clean, errors = clean_and_validate(pd.concat([full[SHEET_COLS], new], ignore_index=True))
                if errors:
                    show_errors(errors)
                else:
                    commit(slug, clean)
                    st.toast("Entry added ✅")
                    st.rerun()

    with st.expander("📥 Import / Export"):
        e1, e2, e3 = st.columns(3)
        e1.download_button("⬇️ CSV", full[SHEET_COLS].to_csv(index=False).encode("utf-8"),
                           f"{slug}_data.csv", "text/csv", use_container_width=True)
        try:
            buf = io.BytesIO()
            full[SHEET_COLS].to_excel(buf, index=False, sheet_name="WayFinder")
            e2.download_button("⬇️ Excel (.xlsx)", buf.getvalue(), f"{slug}_data.xlsx",
                               "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                               use_container_width=True)
        except ImportError:
            e2.caption("Install openpyxl for .xlsx export")
        e3.download_button("⬇️ Blank template", pd.DataFrame(columns=SHEET_COLS).to_csv(index=False).encode("utf-8"),
                           "wayfinder_template.csv", "text/csv", use_container_width=True)
        up = st.file_uploader("Import from Excel or CSV (old backups work too)", type=["csv", "xlsx"],
                              key=f"up_{slug}")
        mode = st.radio("Import mode", ["Add to existing data", "Replace all data of this site"],
                        horizontal=True, key=f"mode_{slug}")
        if up is not None and st.button("Import now", key=f"imp_{slug}"):
            try:
                raw = read_upload(up).reindex(columns=SHEET_COLS)
                base_df = full[SHEET_COLS] if mode.startswith("Add") else pd.DataFrame(columns=SHEET_COLS)
                clean, errors = clean_and_validate(pd.concat([base_df, raw], ignore_index=True))
                if errors:
                    show_errors(errors)
                else:
                    commit(slug, clean)
                    st.toast(f"Imported {len(raw)} rows ✅")
                    st.rerun()
            except Exception as exc:
                st.error(f"Could not read file: {exc}")

    with st.expander("⚠️ Danger zone"):
        confirm = st.checkbox("I understand this deletes ALL entries of this site (one undo is available)",
                              key=f"delconf_{slug}")
        if st.button("🗑️ Delete all entries of this site", disabled=not confirm, key=f"delall_{slug}"):
            commit(slug, pd.DataFrame(columns=SHEET_COLS))
            st.rerun()


# ======================================================================
# ADMIN: SITES & QR
# ======================================================================
def sites_tab():
    st.caption("Create one site per college / hospital / office. Each site gets its own link and QR code. "
               "A QR can also be limited to a single building.")
    saved_base = load_settings().get("base_url", "")
    with st.form("base_form"):
        base_in = st.text_input("Your app's public URL (written inside every QR code)",
                                value=saved_base or guess_base_url())
        if st.form_submit_button("Save URL"):
            if not base_in.strip().startswith(("https://", "http://")):
                st.error("URL must start with https://")
            else:
                save_setting("base_url", base_in.strip().rstrip("/"))
                st.rerun()
    if not saved_base:
        st.warning("Save your real app URL above BEFORE printing any QR code.")
    base = get_base_url()
    have_qr = qr_available()
    if not have_qr:
        st.warning("Install `qrcode[pil]` (see SETUP.md) to generate QR images. Links still work.")

    # ---- add new site ----
    with st.expander("➕ Add a new college / hospital / office", expanded=not list_sites()):
        with st.form("new_site", clear_on_submit=True):
            n1, n2 = st.columns([2, 1])
            name = n1.text_input("Name *", placeholder="ABC College of Engineering")
            kind = n2.selectbox("Type", list(KINDS), format_func=lambda k: KINDS[k]["label"])
            slug_in = st.text_input("Link name (letters, numbers, dashes) - leave empty to auto-create",
                                    placeholder="abc-college")
            g1, g2 = st.columns(2)
            gate = g1.text_input("Gate name", value="Main Gate")
            code_no = g2.text_input("Code no (optional)")
            tagline = st.text_input("Tagline (optional)", value="Indoor + Outdoor Navigation")
            map_url = st.text_input("Google Maps link of the main gate")
            if st.form_submit_button("Create site", type="primary"):
                slug = slugify(slug_in) if slug_in.strip() else slugify(name)
                if not name.strip():
                    st.error("Name is required.")
                elif not SLUG_RE.match(slug):
                    st.error("Link name must be 3-40 characters: a-z, 0-9 and dashes. Please type one.")
                elif get_site(slug):
                    st.error(f"'{slug}' already exists. Choose another link name.")
                elif map_url.strip() and not map_url.strip().startswith(("https://", "http://")):
                    st.error("Maps link must start with https://")
                else:
                    upsert_site(slug, name.strip(), kind, tagline.strip(), gate.strip(), map_url.strip(), code_no.strip())
                    st.toast("Site created ✅")
                    st.rerun()

    sites = list_sites()
    if not sites:
        st.info("No sites yet. Add your first one above.")
        return

    counts = {r["site"]: r["n"] for r in q_all("SELECT site, COUNT(*) AS n FROM entries GROUP BY site")}

    # ---- one ZIP with every QR ----
    if have_qr:
        z1, z2 = st.columns([1, 2])
        if z1.button("📦 Prepare ZIP of all QR codes"):
            st.session_state.qr_zip = build_zip(base)
        if st.session_state.get("qr_zip"):
            z2.download_button("⬇️ Download all QR codes (ZIP)", st.session_state.qr_zip,
                               "wayfinder_qr_codes.zip", "application/zip")
    st.divider()

    for s in sites:
        slug = s["slug"]
        mark = "🟢" if s["active"] else "⚪ inactive"
        with st.expander(f"{mark}  {s['name']}  ·  {KINDS.get(s['kind'], KINDS['campus'])['label']}  ·  {counts.get(slug, 0)} entries"):
            link = site_link(base, slug)
            c1, c2 = st.columns([1, 2])
            with c2:
                st.markdown("**Site link**")
                st.code(link, language=None)
                st.link_button("Open public page", link)
                st.caption("The link name cannot be changed (it is printed in the QR). Everything else can.")
            if have_qr:
                png = make_qr(link, s["name"])
                c1.image(png, use_container_width=True)
                c1.download_button("⬇️ Download QR", png, f"{slug}.png", "image/png", key=f"dl_{slug}",
                                   use_container_width=True)

            blds = buildings_of(slug)
            if blds:
                if st.toggle(f"Building-wise QR codes ({len(blds)})", key=f"tg_{slug}",
                             help="A building QR opens ONLY that building's rooms."):
                    for i, b in enumerate(blds):
                        bl = site_link(base, slug, b)
                        r1, r2 = st.columns([1, 3])
                        with r2:
                            st.markdown(f"**{esc(b)}**")
                            st.code(bl, language=None)
                        if have_qr:
                            bp = make_qr(bl, f"{s['name']} - {b}")
                            r1.image(bp, use_container_width=True)
                            r1.download_button("⬇️ PNG", bp, f"{slug}_{slugify(b) or i + 1}.png", "image/png",
                                               key=f"dlb_{slug}_{i}", use_container_width=True)
            else:
                st.caption("Add rooms with a Building value in the Data sheet to get building-wise QR codes.")

            st.markdown("**Edit site**")
            with st.form(f"edit_{slug}"):
                e1, e2 = st.columns([2, 1])
                e_name = e1.text_input("Name", value=s["name"])
                kinds = list(KINDS)
                e_kind = e2.selectbox("Type", kinds, index=kinds.index(s["kind"]) if s["kind"] in kinds else 0,
                                      format_func=lambda k: KINDS[k]["label"])
                e_tag = st.text_input("Tagline", value=s["tagline"] or "")
                f1, f2 = st.columns(2)
                e_gate = f1.text_input("Gate name", value=s["gate"] or "")
                e_code = f2.text_input("Code no", value=s["code_no"] or "")
                e_map = st.text_input("Google Maps link", value=s["map_url"] or "")
                e_active = st.checkbox("Active (QR works)", value=bool(s["active"]))
                if st.form_submit_button("Save site", type="primary"):
                    if not e_name.strip():
                        st.error("Name is required.")
                    elif e_map.strip() and not e_map.strip().startswith(("https://", "http://")):
                        st.error("Maps link must start with https://")
                    else:
                        upsert_site(slug, e_name.strip(), e_kind, e_tag.strip(), e_gate.strip(),
                                    e_map.strip(), e_code.strip(), e_active)
                        st.toast("Saved ✅")
                        st.rerun()

            ok = st.checkbox(f"Delete '{s['name']}' and ALL its data permanently", key=f"delsite_ok_{slug}")
            if st.button("🗑️ Delete site", disabled=not ok, key=f"delsite_{slug}"):
                delete_site(slug)
                st.rerun()


def stats_tab():
    sites = list_sites()
    if not sites:
        st.info("No data yet.")
        return
    visits = {r["site"]: r for r in q_all(
        "SELECT site, COUNT(*) AS total, SUM(ts >= datetime('now','-7 days')) AS week FROM visits GROUP BY site")}
    fb = {r["site"]: r for r in q_all(
        "SELECT site, SUM(easy) AS easy, SUM(1-easy) AS hard FROM feedback GROUP BY site")}
    counts = {r["site"]: r["n"] for r in q_all("SELECT site, COUNT(*) AS n FROM entries GROUP BY site")}
    rows = []
    for s in sites:
        v, f = visits.get(s["slug"], {}), fb.get(s["slug"], {})
        rows.append({"Site": s["name"], "Entries": counts.get(s["slug"], 0),
                     "Scans (total)": v.get("total", 0), "Scans (7 days)": v.get("week") or 0,
                     "Easy": f.get("easy") or 0, "Difficult": f.get("hard") or 0})
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    pick = st.selectbox("Most 'difficult' destinations for", [s["slug"] for s in sites],
                        format_func=lambda x: next(s["name"] for s in sites if s["slug"] == x))
    hard = q_df("SELECT room AS Room, COUNT(*) AS Reports FROM feedback WHERE site=? AND easy=0 "
                "GROUP BY room ORDER BY Reports DESC LIMIT 10", (pick,))
    if hard.empty:
        st.caption("No 'difficult' reports yet.")
    else:
        st.table(hard)


def data_tab():
    sites = list_sites()
    if not sites:
        st.info("Create a site first (Sites & QR tab).")
        return
    slugs = [s["slug"] for s in sites]
    pick = st.selectbox("Edit data of", slugs, key="sheet_site",
                        format_func=lambda x: next(s["name"] for s in sites if s["slug"] == x))
    sheet_editor(next(s for s in sites if s["slug"] == pick))


def admin_panel():  # sidebar: login + view switch
    st.subheader("🔐 Admin")
    expected = st.secrets.get("ADMIN_PWD", "")
    if not expected:
        st.warning("Admin is disabled. Add ADMIN_PWD to .streamlit/secrets.toml.")
        return
    if not st.session_state.get("is_admin"):
        pwd = st.text_input("Password", type="password")
        if pwd:
            if hmac.compare_digest(pwd.encode(), str(expected).encode()):
                st.session_state.is_admin = True
                st.session_state.view = "Admin workspace"
                st.rerun()
            else:
                st.error("Wrong password")
        return
    if st.button("Log out"):
        st.session_state.is_admin = False
        st.rerun()
    st.radio("Open", ["Admin workspace", "Public page"], key="view")


def admin_workspace():
    tab_sites, tab_data, tab_stats = st.tabs(["🏢 Sites & QR", "📊 Data sheet", "📈 Stats"])
    with tab_sites:
        sites_tab()
    with tab_data:
        data_tab()
    with tab_stats:
        stats_tab()


# Visitors never see any menu or login. Admin opens:  https://your-app/?admin=1
show_admin = st.query_params.get("admin") == "1" or bool(st.session_state.get("is_admin"))
if show_admin:
    with st.sidebar:
        st.header("⚙️ Menu")
        admin_panel()
else:
    st.markdown("""<style>
    [data-testid="stSidebar"], [data-testid="collapsedControl"],
    [data-testid="stSidebarCollapsedControl"] {display:none !important;}
    </style>""", unsafe_allow_html=True)

if st.session_state.get("is_admin") and st.session_state.get("view") == "Admin workspace":
    st.title("🛠️ Admin workspace")
    admin_workspace()
    st.stop()

# ======================================================================
# PUBLIC PAGE  (opens only for the site / building in the scanned QR)
# ======================================================================
choice = st.radio("Language", list(LANGS), horizontal=True, label_visibility="collapsed", key="lang_choice")
st.session_state.lang_code = LANGS[choice]
lang = st.session_state.lang_code

qp = st.query_params
slug = (qp.get("site") or qp.get("place") or "").strip().lower()  # "place" = old links
bld = (qp.get("b") or "").strip()
site = get_site(slug) if slug else None

if site is None:  # no / unknown QR: show nothing about other sites
    st.markdown('<div class="big-title">📍 WayFinder</div>', unsafe_allow_html=True)
    st.info(t("landing"))
    st.stop()

if not site["active"]:
    st.markdown(f'<div class="big-title">📍 {esc(site["name"])}</div>', unsafe_allow_html=True)
    st.warning(t("unavailable"))
    st.stop()

if not st.session_state.get("is_admin") and not st.session_state.get("visit_logged"):
    log_visit(slug, bld)
    st.session_state.visit_logged = True

kind = KINDS.get(site["kind"], KINDS["campus"])
map_url = safe_url(site["map_url"], kind["default_map"])
gate = site["gate"] or "Main Gate"

st.markdown(f'<div class="big-title">📍 {esc(site["name"])}</div>', unsafe_allow_html=True)
sub = " | ".join(x for x in [site["tagline"], site["code_no"]] if x)
if sub:
    st.markdown(f'<div class="big-sub">{esc(sub)}</div>', unsafe_allow_html=True)
st.markdown(f'<div class="hero"><b>{esc(t("hero"))}</b></div>', unsafe_allow_html=True)
n_easy = easy_count(slug)
if n_easy:
    st.caption(f"👍 {t('reached', n=n_easy)}")

st.subheader(f"🔍 {t('search')} {kind['person_label']}")

site_df = load_entries(slug).fillna("").reset_index(drop=True)
if bld:  # building QR -> only that building
    site_df = site_df[site_df["building"].str.lower() == bld.lower()].reset_index(drop=True)

if site_df.empty:
    st.info(t("none"))
    st.stop()

ids = [int(i) for i in site_df["id"]]
rows_by_id = {int(r["id"]): r for _, r in site_df.iterrows()}


def label(i: int) -> str:
    r = rows_by_id[i]
        where = " - ".join(x for x in [r["building"], r["floor"]] if x)
    return f"{r['post']} - {r['name']}  -  {t('room')} {r['room']}" + (f"  -  {where}" if where else "")


dest_key = f"dest_{slug}_{bld}"
if st.session_state.get(dest_key) not in ids:
    st.session_state.pop(dest_key, None)


def pick(i: int):
    st.session_state[dest_key] = i


# One box: type a name, post or room number -> matching places appear instantly (like Maps autocomplete)
sel = st.selectbox("Search", ids, index=None, key=dest_key, format_func=label,
                   placeholder=t("placeholder"), label_visibility="collapsed")

if sel is None:
    st.caption(t("browse"))
    multi = site_df["building"].nunique() > 1
    for b, g in site_df.groupby("building", sort=True):
        with st.expander(f"{kind['building_label']}: {b or '-'}  ({len(g)})", expanded=not multi):
            for _, r in g.iterrows():
                st.button(f"{r['room']} - {r['post']} - {r['name']}", key=f"b{int(r['id'])}",
                          on_click=pick, args=(int(r["id"]),), use_container_width=True)
else:
    row = rows_by_id[sel]
    direction = row[{"en": "direction_en", "mr": "direction_mr", "hi": "direction_hi"}[lang]] or row["direction_en"]
    st.markdown(f"""
    <div class="card">
      <span class="badge">{esc(row['floor'])} | {esc(kind['building_label'])}: {esc(row['building'])}</span>
      <div class="room">{esc(t('room'))} {esc(row['room'])}</div>
      <div class="who">{esc(row['post'])} - {esc(row['name'])}</div>
    </div>""", unsafe_allow_html=True)

    st.markdown(f"**{t('route')}**")
    st.markdown(f"1. {t('reach_gate', g=gate)}")
    st.link_button(t("directions"), directions_url(map_url, site["name"], gate), use_container_width=True)
    steps = [t("step1", b=row["building"], g=gate), t("step2", f=row["floor"]), direction]
    st.markdown("\n".join(f"{n}. {x}" for n, x in enumerate([x for x in steps if x.strip()], start=2)))
    st.success(t("arrive", r=row["room"]))
    st.link_button(t("maps"), map_url, use_container_width=True)

    f1, f2 = st.columns(2)
    if f1.button(t("easy"), key="fb_easy", use_container_width=True):
        add_feedback(slug, row["room"], True)
        st.toast(t("thanks"))
    if f2.button(t("hard"), key="fb_hard", use_container_width=True):
        add_feedback(slug, row["room"], False)
        st.toast(t("thanks"))

st.divider()
st.markdown(t("how"))
st.caption(f"{site['name']}" + (f" | {site['code_no']}" if site["code_no"] else ""))