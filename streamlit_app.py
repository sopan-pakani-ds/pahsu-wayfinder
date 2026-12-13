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
    "direction_hi": st.column_config.TextColum