import os
import re
import html
import secrets
from datetime import datetime

try:
    from zoneinfo import ZoneInfo
except ImportError:
    ZoneInfo = None

import pandas as pd
import psycopg2
import streamlit as st
from supabase import create_client, Client


st.set_page_config(page_title="Matin Realty", layout="wide")


# --- SAFE session_state access (fixes "sessioninfo before initialized") ---
def _ss_get(key, default=None):
    try:
        return st.session_state.get(key, default)
    except Exception:
        return default
# -------------------------------------------------------------------------


# =========================
# ENV
# =========================
DATABASE_URL = os.environ.get("DATABASE_URL", "").strip()
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "").strip()
SUPABASE_URL = os.environ.get("SUPABASE_URL", "").strip()
SUPABASE_SERVICE_ROLE_KEY = os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "").strip()
APP_TIMEZONE = os.environ.get("APP_TIMEZONE", "Asia/Tehran").strip()

NOOR_LOGO_URL = "https://tpjkzusrrkwppbhsmsno.supabase.co/storage/v1/object/public/logos/noor.png"

COOLING_OPTIONS = ["", "کولر آبی", "کولر گازی", "داکت اسپلیت", "چیلر", "فن کویل", "اسپلیت", "بدون سرمایش"]
HEATING_OPTIONS = ["", "پکیج", "بخاری", "شوفاژ", "داکت", "فن کویل", "اسپلیت", "بدون گرمایش"]

if not DATABASE_URL:
    st.error("متغیر محیطی DATABASE_URL تنظیم نشده است.")
    st.stop()
if not ADMIN_PASSWORD:
    st.error("متغیر محیطی ADMIN_PASSWORD تنظیم نشده است.")
    st.stop()


@st.cache_resource
def get_supabase_client() -> Client | None:
    if not SUPABASE_URL or not SUPABASE_SERVICE_ROLE_KEY:
        return None
    try:
        return create_client(SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY)
    except Exception:
        return None


supabase = get_supabase_client()


# ==========================================
# Theme
# ==========================================
THEME_OPTIONS = ["خودکار (زمان‌محور)", "روشن", "تاریک"]


def get_local_hour() -> int:
    if ZoneInfo is not None:
        try:
            return datetime.now(ZoneInfo(APP_TIMEZONE)).hour
        except Exception:
            pass
    return datetime.now().hour


def resolve_is_dark(choice: str) -> bool:
    if choice == "روشن":
        return False
    if choice == "تاریک":
        return True
    return not (7 <= get_local_hour() < 19)


IS_DARK = resolve_is_dark(_ss_get("theme_choice", THEME_OPTIONS[0]))


def apply_noor_theme(is_dark: bool):
    if is_dark:
        root = """
          --bg: #1B1F27; --surface: #171A20; --card: #1B1F27; --border: #2B3140;
          --gold: #D4AF37; --gold2: #B9922B; --text: #E7EAF2;
          --muted: #B8BED0; --muted2: #8D94AA;
          --shadow: 0 10px 30px rgba(0,0,0,0.35);
          --sidebar-bg: linear-gradient(180deg, #141721 0%, #10131a 100%);
          --input-bg: rgba(27,31,39,0.92); --input-text: #FFFFFF;
          --card-bg: linear-gradient(180deg, rgba(27,31,39,0.92), rgba(20,24,36,0.92));
          --card-bg2: linear-gradient(180deg, rgba(32,37,50,0.9), rgba(20,24,33,0.9));
          --badge-bg: rgba(212,175,55,0.14); --chip-bg: rgba(255,255,255,0.05);
          --btn-text: #111111; --listbox-bg: #FFFFFF; --listbox-text: #111111;
          --vip-card-shadow: 0 0 0 1px rgba(255,255,255,0.04) inset, 0 18px 45px rgba(0,0,0,0.55), 0 0 35px rgba(212,175,55,0.22);
        """
    else:
        root = """
          --bg: #F5F1E8; --surface: #FFFFFF; --card: #FFFFFF; --border: #E0D9C8;
          --gold: #B8860B; --gold2: #8B6508; --text: #1F1F1F;
          --muted: #4A4A4A; --muted2: #6E6E6E;
          --shadow: 0 6px 18px rgba(120,100,50,0.10);
          --sidebar-bg: linear-gradient(180deg, #FAF7F0 0%, #F0EBE0 100%);
          --input-bg: rgba(255,255,255,0.95); --input-text: #1F1F1F;
          --card-bg: linear-gradient(180deg, #FFFFFF, #FAF8F2);
          --card-bg2: linear-gradient(180deg, #FFFCF2, #F8F3E6);
          --badge-bg: rgba(184,134,11,0.12); --chip-bg: rgba(184,134,11,0.07);
          --btn-text: #111111; --listbox-bg: #FFFFFF; --listbox-text: #111111;
          --vip-card-shadow: 0 0 0 1px rgba(0,0,0,0.02) inset, 0 10px 30px rgba(120,100,50,0.15), 0 0 35px rgba(184,134,11,0.15);
        """

    st.markdown(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Vazirmatn:wght@300;400;600;700;800;900&display=swap');
        :root {{ {root} }}
        html, body, [class*="css"], .stApp {{
          direction: rtl !important; text-align: right !important;
          font-family: "Vazirmatn", system-ui, -apple-system, Segoe UI, Roboto, Arial, sans-serif !important;
          color: var(--text) !important; background: var(--bg) !important; font-size: 16px !important;
        }}
        .stApp, header, .main {{ background: var(--bg) !important; }}
        .block-container {{ padding-top: 1.0rem !important; padding-bottom: 2.2rem !important; }}
        section[data-testid="stSidebar"] {{ background: var(--sidebar-bg) !important; border-right: 1px solid var(--border); }}
        section[data-testid="stSidebar"] * {{ color: var(--text) !important; font-size: 15px !important; }}
        label {{ color: var(--gold2) !important; font-weight: 900 !important; font-size: 14px !important; }}
        .stCaption, .stCaption * {{ color: var(--muted2) !important; font-size: 13px !important; }}
        button[data-baseweb="tab"] {{
          color: var(--muted) !important; border-radius: 999px !important;
          background: transparent !important; border: 1px solid transparent !important;
          font-weight: 900 !important; padding: 10px 14px !important;
        }}
        button[data-baseweb="tab"][aria-selected="true"] {{
          color: #111 !important;
          background: linear-gradient(135deg, var(--gold), var(--gold2)) !important;
          border: 1px solid rgba(212,175,55,0.35) !important;
          box-shadow: 0 8px 20px rgba(212,175,55,0.18) !important;
        }}
        .stButton>button {{
          background: linear-gradient(135deg, var(--gold), var(--gold2)) !important;
          color: var(--btn-text) !important; border: 0 !important; border-radius: 14px !important;
          font-weight: 900 !important; padding: 0.6rem 0.9rem !important; font-size: 14px !important;
          box-shadow: 0 8px 20px rgba(212,175,55,0.14) !important;
          transition: transform .12s ease, box-shadow .12s ease;
        }}
        .stButton>button:hover {{ transform: translateY(-1px); box-shadow: 0 12px 26px rgba(212,175,55,0.22) !important; }}
        .stTextInput input, .stNumberInput input, .stTextArea textarea {{
          background: var(--input-bg) !important; color: var(--input-text) !important;
          border: 1px solid var(--border) !important; border-radius: 14px !important;
          padding: 10px 12px !important; font-size: 15px !important;
        }}
        .stTextInput input::placeholder, .stTextArea textarea::placeholder {{ color: var(--muted2) !important; }}
        [data-baseweb="select"] > div {{
          background: var(--input-bg) !important; border: 1px solid var(--border) !important; border-radius: 14px !important;
        }}
        [data-baseweb="select"] span, [data-baseweb="select"] input {{ color: var(--input-text) !important; }}
        ul[role="listbox"] {{
          background: var(--listbox-bg) !important; border: 1px solid var(--border) !important;
          border-radius: 14px !important; box-shadow: var(--shadow) !important;
        }}
        li[role="option"] {{ color: var(--listbox-text) !important; font-weight: 800 !important; }}
        li[role="option"]:hover {{ background: #F2F2F2 !important; }}
        .stDataFrame {{ background: var(--card-bg) !important; border: 1px solid var(--border) !important; border-radius: 18px !important; padding: 8px !important; }}
        .noor-vip-section {{ margin-top: 18px; margin-bottom: 10px; }}
        .noor-vip-title {{
          font-size: 26px; font-weight: 950;
          background: linear-gradient(90deg, var(--gold), var(--gold2));
          -webkit-background-clip: text; -webkit-text-fill-color: transparent;
        }}
        .noor-vip-line {{
          width: 64px; height: 4px; margin-top: 6px; border-radius: 10px;
          background: linear-gradient(90deg, var(--gold), var(--gold2));
        }}
        .noor-vip-wrap {{ display: flex; flex-direction: column; align-items: center; margin: 10px 0 18px 0; }}
        .noor-vip-card {{
          width: 180px; height: 180px; border-radius: 28px; padding: 14px;
          background: var(--card-bg2); border: 1px solid rgba(212,175,55,0.30);
          box-shadow: var(--vip-card-shadow); display: flex; align-items: center; justify-content: center;
        }}
        .noor-vip-card img {{ width: 140px; height: 140px; border-radius: 22px; object-fit: cover; }}
        .noor-vip-header-title {{
          margin-top: 12px; font-size: 30px; font-weight: 950;
          background: linear-gradient(90deg, var(--gold), var(--gold2));
          -webkit-background-clip: text; -webkit-text-fill-color: transparent;
        }}
        .noor-vip-sub {{ margin-top: 4px; color: var(--muted2); font-size: 14px; font-weight: 700; }}

        /* ======= Property cards ======= */
        .prop-card {{
          background: var(--card-bg);
          border: 1px solid var(--border);
          border-radius: 18px;
          padding: 14px 14px 12px 14px;
          box-shadow: var(--shadow);
          min-height: 200px;
          display: flex; flex-direction: column;
          transition: transform .15s ease, border-color .15s ease, box-shadow .15s ease;
        }}
        .prop-card:hover {{ border-color: rgba(212,175,55,0.55); box-shadow: 0 10px 28px rgba(212,175,55,0.15); }}
        .prop-card.pc-back {{ min-height: 260px; animation: pcFade .25s ease; }}
        @keyframes pcFade {{ from {{ opacity: 0; transform: scale(.98); }} to {{ opacity: 1; transform: scale(1); }} }}
        .pc-head {{ display: flex; justify-content: space-between; align-items: flex-start; gap: 8px; }}
        .pc-badge {{
          display: inline-block; padding: 3px 9px; border-radius: 999px;
          background: var(--badge-bg); color: var(--gold2) !important;
          font-size: 11px; font-weight: 900; border: 1px solid rgba(212,175,55,0.35);
        }}
        .pc-code {{ margin-top: 5px; font-size: 12px; color: var(--muted2); font-weight: 800; }}
        .pc-price-wrap {{ text-align: left; }}
        .pc-price {{ font-size: 17px; font-weight: 950; color: var(--gold); white-space: nowrap; }}
        .pc-deal {{ font-size: 11px; color: var(--muted2); font-weight: 700; margin-top: 2px; }}
        .pc-meta {{ margin-top: 10px; font-size: 13px; color: var(--muted); line-height: 1.7; }}
        .pc-stats {{ margin-top: 10px; display: flex; flex-wrap: wrap; gap: 6px; }}
        .pc-chip {{
          display: inline-block; padding: 3px 9px; border-radius: 999px;
          background: var(--chip-bg); color: var(--text) !important;
          font-size: 12px; font-weight: 800; border: 1px solid var(--border);
        }}
        .pc-back-body {{ margin-top: 10px; font-size: 13px; color: var(--muted); line-height: 1.9; }}
        .pc-back-body b {{ color: var(--gold2); }}
        @media (max-width: 640px) {{
          .prop-card {{ min-height: auto; }}
          .pc-price {{ font-size: 15px; }}
          .pc-chip {{ font-size: 11px; padding: 2px 7px; }}
        }}

        /* ======= Applicant cards ======= */
        .applicant-card {{
          background: var(--card-bg); border: 1px solid var(--border);
          border-radius: 16px; padding: 14px; box-shadow: var(--shadow);
        }}
        .ac-head {{ display: flex; justify-content: space-between; align-items: flex-start; gap: 8px; }}
        .ac-name {{ font-size: 16px; font-weight: 900; color: var(--text); }}
        .ac-phone {{ font-size: 12px; color: var(--muted2); margin-top: 3px; }}
        .ac-badge {{
          display: inline-block; background: var(--badge-bg); color: var(--gold2) !important;
          padding: 3px 9px; border-radius: 999px; font-size: 11px; font-weight: 900;
          border: 1px solid rgba(212,175,55,0.35); white-space: nowrap;
        }}
        .ac-meta {{ margin-top: 10px; display: flex; flex-wrap: wrap; gap: 5px; }}
        .ac-chip {{
          display: inline-block; padding: 3px 9px; border-radius: 999px;
          background: var(--chip-bg); border: 1px solid var(--border);
          font-size: 11px; font-weight: 800; color: var(--text);
        }}
        .ac-budget {{ margin-top: 10px; font-size: 13px; color: var(--muted); font-weight: 700; }}
        .ac-matches {{ margin-top: 12px; font-size: 13px; color: var(--muted); }}
        .ac-match-count {{ font-size: 18px; font-weight: 950; color: var(--gold); }}
        .match-panel-title {{
          margin-top: 10px; padding: 10px 12px;
          background: var(--badge-bg); border-radius: 12px;
          font-weight: 900; color: var(--gold2) !important;
          border: 1px solid rgba(212,175,55,0.35);
        }}
        .match-panel-contact {{ margin: 8px 0 12px 0; font-size: 14px; color: var(--muted); }}
        .match-card {{
          background: var(--card-bg2); border: 1px solid var(--border);
          border-radius: 12px; padding: 10px 12px; margin-bottom: 8px;
        }}
        .mc-head {{ display: flex; justify-content: space-between; align-items: flex-start; gap: 8px; }}
        .mc-code {{ font-size: 11px; color: var(--muted2); margin-top: 4px; font-weight: 800; }}
        .mc-amount {{ font-size: 14px; font-weight: 950; color: var(--gold); text-align: left; white-space: nowrap; }}
        .mc-region {{ margin-top: 6px; font-size: 12px; color: var(--muted); font-weight: 700; }}
        </style>
        """,
        unsafe_allow_html=True,
    )


apply_noor_theme(IS_DARK)


def show_vip_logo():
    st.markdown(
        f"""
        <div class="noor-vip-wrap">
          <div class="noor-vip-card"><img src="{NOOR_LOGO_URL}" alt="Noor Logo" /></div>
          <div class="noor-vip-header-title">متین ریلتی | Matin Realty</div>
          <div class="noor-vip-sub">سیستم مدیریت فایل‌ها و متقاضیان</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def vip_title(text: str):
    st.markdown(
        f"""
        <div class="noor-vip-section">
          <div class="noor-vip-title">{html.escape(text)}</div>
          <div class="noor-vip-line"></div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# =========================
# Helpers
# =========================
def normalize_text(x) -> str:
    if x is None:
        return ""
    try:
        if pd.isna(x):
            return ""
    except (TypeError, ValueError):
        pass
    s = str(x).replace("\u200c", "").replace("‌", "")
    for a, b in (("ي", "ی"), ("ك", "ک"), ("ۀ", "ه"), ("أ", "ا"), ("إ", "ا"), ("ؤ", "و")):
        s = s.replace(a, b)
    return s.strip()


def safe_html(x) -> str:
    return html.escape(normalize_text(x))


def normalize_deal_type(x) -> str:
    s = normalize_text(x)
    if not s:
        return ""
    if "رهن" in s or "اجاره" in s:
        return "رهن و اجاره"
    if "خرید" in s or "فروش" in s:
        return "خرید و فروش"
    return s


def now_utc():
    return datetime.utcnow()


def _to_num(v):
    if v is None:
        return None
    try:
        if pd.isna(v):
            return None
    except (TypeError, ValueError):
        pass
    try:
        return float(v)
    except Exception:
        return None


def _to_int(v):
    n = _to_num(v)
    return None if n is None else int(n)


def parse_price_million(v):
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = normalize_text(v).replace(",", "").replace("٬", "").replace(" ", "")
    if not s:
        return None
    m = re.search(r"(\d+(\.\d+)?)میلیارد", s)
    if m:
        return float(m.group(1)) * 1000.0
    m = re.search(r"(\d+(\.\d+)?)میلیون", s)
    if m:
        return float(m.group(1))
    m = re.search(r"(\d+(\.\d+)?)", s)
    if m:
        raw = float(m.group(1))
        return raw / 1_000_000.0 if raw >= 1_000_000 else raw
    return None


def billion_str_from_million(x):
    if x is None or (isinstance(x, float) and pd.isna(x)):
        return ""
    try:
        b = float(x) / 1000.0
        return f"{b:.2f} میلیارد" if b >= 1 else f"{float(x):.0f} میلیون"
    except Exception:
        return ""


NO_BEDROOM_KEYWORDS = ["زمین", "اداری", "تجاری", "مغازه", "سوله", "انبار", "کارگاه"]


def bedrooms_display(row) -> str:
    ptype = normalize_text(row.get("property_type", ""))
    if any(k in ptype for k in NO_BEDROOM_KEYWORDS):
        return ""
    b = row.get("bedrooms")
    if b is None or (isinstance(b, float) and pd.isna(b)):
        return ""
    try:
        bi = int(float(str(b)))
        return "" if bi <= 0 else str(bi)
    except Exception:
        return ""


def parse_multi(text) -> list:
    if text is None:
        return []
    try:
        if pd.isna(text):
            return []
    except (TypeError, ValueError):
        pass
    return [normalize_text(x) for x in str(text).split(",") if normalize_text(x)]


# =========================
# DB
# =========================
@st.cache_resource
def _make_conn():
    c = psycopg2.connect(
        DATABASE_URL, connect_timeout=10,
        keepalives=1, keepalives_idle=30, keepalives_interval=10, keepalives_count=3,
    )
    c.autocommit = True
    return c


def get_conn_safe():
    try:
        c = _make_conn()
        if c.closed:
            raise psycopg2.InterfaceError("closed")
        with c.cursor() as cur:
            cur.execute("select 1;")
        return c
    except Exception:
        try:
            _make_conn.clear()
        except Exception:
            pass
        return _make_conn()


def ensure_tables(conn):
    with conn.cursor() as cur:
        cur.execute("""
            create table if not exists properties (
              file_code text primary key,
              deal_type text, region text, address text, area_m2 numeric,
              price_million numeric, deposit_million numeric, rent_million numeric,
              property_type text, bedrooms integer, description text,
              owner_name text, owner_phone text, internal_notes text,
              updated_at timestamp
            );
        """)
        cur.execute("""
            create table if not exists applicants (
              id bigserial primary key, full_name text, phone text, deal_type text,
              desired_property_type text, region text,
              budget_min_million numeric, budget_max_million numeric, bedrooms_min integer,
              notes text, created_at timestamp, updated_at timestamp
            );
        """)
        cur.execute("""
            create table if not exists uploads (
              id bigserial primary key, uploaded_at timestamp, rows_read integer, rows_upserted integer
            );
        """)
        cur.execute("""
            create table if not exists property_images (
              id bigserial primary key,
              file_code text not null references properties(file_code) on delete cascade,
              image_url text not null, sort_order integer default 0,
              uploaded_at timestamp default now()
            );
        """)
        cur.execute("create index if not exists idx_images_file_code on property_images(file_code);")

        for stmt in (
            "alter table properties add column if not exists bedrooms integer;",
            "alter table properties add column if not exists deposit_million numeric;",
            "alter table properties add column if not exists rent_million numeric;",
            "alter table properties add column if not exists description text;",
            "alter table properties add column if not exists parking text;",
            "alter table properties add column if not exists storage text;",
            "alter table properties add column if not exists elevator text;",
            "alter table properties add column if not exists floor_number text;",
            "alter table properties add column if not exists units_per_floor integer;",
            "alter table properties add column if not exists year_built text;",
            "alter table properties add column if not exists cooling_system text;",
            "alter table properties add column if not exists heating_system text;",
            "alter table applicants add column if not exists notes text;",
            "alter table applicants add column if not exists bedrooms_min integer;",
            "alter table applicants add column if not exists budget_min_million numeric;",
            "alter table applicants add column if not exists budget_max_million numeric;",
        ):
            cur.execute(stmt)


# =========================
# Image helpers
# =========================
def upload_property_image(file_code: str, uploaded_file) -> str | None:
    if supabase is None:
        st.error("سرویس Supabase در دسترس نیست.")
        return None
    try:
        ts = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        safe_filename = re.sub(r"[^a-zA-Z0-9\.\-_]", "_", uploaded_file.name)
        path = f"{file_code}/{ts}_{safe_filename}"
        supabase.storage.from_("property-images").upload(path, uploaded_file.getvalue())
        return supabase.storage.from_("property-images").get_public_url(path)
    except Exception as e:
        st.error(f"خطا در آپلود تصویر: {e}")
        return None


def delete_property_image(image_id: int, image_url: str):
    if supabase is not None and image_url and "/public/property-images/" in image_url:
        try:
            path = image_url.split("/public/property-images/")[-1]
            if path:
                supabase.storage.from_("property-images").remove([path])
        except Exception as e:
            st.warning(f"حذف فایل از استوریج: {e}")
    conn = get_conn_safe()
    with conn.cursor() as cur:
        cur.execute("delete from property_images where id=%s", (int(image_id),))


def get_property_images(file_code: str) -> pd.DataFrame:
    return pd.read_sql_query(
        "select id, image_url, sort_order from property_images where file_code=%s order by sort_order, id",
        get_conn_safe(), params=(file_code,),
    )


def delete_property_fully(file_code: str):
    for _, row in get_property_images(file_code).iterrows():
        delete_property_image(int(row["id"]), row["image_url"])
    conn = get_conn_safe()
    with conn.cursor() as cur:
        cur.execute("delete from properties where file_code=%s", (file_code,))


@st.cache_data(ttl=180)
def fetch_filter_values(_dsn: str):
    conn = get_conn_safe()
    r1 = pd.read_sql_query(
        "select distinct trim(region) as v from properties where region is not null and trim(region)<>'' order by v", conn
    )
    r2 = pd.read_sql_query(
        "select distinct trim(property_type) as v from properties where property_type is not null and trim(property_type)<>'' order by v", conn
    )
    regions = [normalize_text(x) for x in r1["v"].tolist() if normalize_text(x)]
    ptypes = [normalize_text(x) for x in r2["v"].tolist() if normalize_text(x)]
    return regions, ptypes


def clear_caches():
    try:
        fetch_filter_values.clear()
    except Exception:
        pass


# =========================
# Init DB
# =========================
conn = get_conn_safe()
ensure_tables(conn)


# =========================
# Auth
# =========================
with st.sidebar:
    st.markdown("##### 🎨 ظاهر برنامه")
    st.radio("تم", THEME_OPTIONS, key="theme_choice", label_visibility="collapsed")
    if _ss_get("theme_choice", THEME_OPTIONS[0]) == THEME_OPTIONS[0]:
        h = get_local_hour()
        st.caption(f"منطقه: {APP_TIMEZONE} — ساعت {h:02d}:۰۰ — {'تاریک 🌙' if IS_DARK else 'روشن 🌞'}")
    st.divider()
    st.header("ورود مدیر")
    if _ss_get("role") != "admin":
        pwd = st.text_input("رمز مدیر", type="password", key="login_admin_pwd")
        if st.button("🔐 ورود", key="admin_login_btn"):
            if not pwd:
                st.error("رمز را وارد کنید.")
            elif secrets.compare_digest(pwd, ADMIN_PASSWORD):
                st.session_state.role = "admin"
                st.rerun()
            else:
                st.error("رمز مدیر اشتباه است.")
    else:
        st.success("ورود مدیر موفق بود.")
        if st.button("🚪 خروج", key="logout_btn"):
            st.session_state.role = None
            st.rerun()

if _ss_get("role") != "admin":
    show_vip_logo()
    st.info("برای استفاده از سامانه، رمز مدیر را از نوار کناری وارد کنید.")
    st.stop()

show_vip_logo()


# =========================
# Excel helpers
# =========================
def load_excel(file) -> pd.DataFrame:
    try:
        xls = pd.ExcelFile(file, engine="openpyxl")
        target = None
        for name in ("Database", "Sheet1"):
            if name in xls.sheet_names:
                target = name
                break
        target = target or xls.sheet_names[0]
        df = pd.read_excel(file, sheet_name=target, engine="openpyxl")
    except Exception as e:
        st.error(f"خواندن فایل اکسل ناموفق بود: {e}")
        st.stop()

    def norm_col(s):
        return normalize_text(s).replace(" ", "")

    cols = list(df.columns)
    cols_norm = {c: norm_col(c) for c in cols}
    cm = {}

    def find(key, pred):
        for c in cols:
            if pred(cols_norm[c]):
                cm[key] = c
                return

    find("file_code", lambda n: "کد" in n and ("فایل" in n or "ملک" in n))
    if "file_code" not in cm:
        find("file_code", lambda n: "کد" in n)
    find("deal_type", lambda n: "نوعمعامله" in n or ("نوع" in n and "معامله" in n))
    find("region", lambda n: "منطقه" in n)
    find("address", lambda n: "آدرس" in n or "ادرس" in n)
    find("area_m2", lambda n: "متراژ" in n)
    find("property_type", lambda n: "نوعملک" in n or ("نوع" in n and "ملک" in n))
    find("bedrooms", lambda n: "اتاقخواب" in n or "خواب" in n)
    find("description", lambda n: "توضیحات" in n or "شرح" in n)
    find("price_total", lambda n: "قیمتکل" in n or ("قیمت" in n and "کل" in n))
    if "price_total" not in cm:
        pl = [c for c in cols if "قیمت" in cols_norm[c]]
        if len(pl) == 1:
            cm["price_total"] = pl[0]
    find("owner_name", lambda n: "مالک" in n and ("نام" in n or "اسم" in n))
    find("owner_phone", lambda n: ("تماس" in n and "مالک" in n) or ("شماره" in n and "مالک" in n) or ("موبایل" in n and "مالک" in n))
    find("internal_notes", lambda n: "یادداشت" in n or "داخلی" in n or "نکته" in n)
    find("parking", lambda n: "پارکینگ" in n)
    find("storage", lambda n: "انباری" in n)
    find("elevator", lambda n: "آسانسور" in n)
    find("floor_number", lambda n: "طبقه" in n and "واحد" not in n and "کل" not in n and "تعداد" not in n)
    find("units_per_floor", lambda n: "واحدرطبقه" in n or ("واحد" in n and "طبقه" in n))
    find("year_built", lambda n: "سال" in n and "ساخت" in n)
    find("cooling_system", lambda n: "سرمایش" in n or "کولر" in n)
    find("heating_system", lambda n: "گرمایش" in n or "پکیج" in n or "بخاری" in n)

    required = ["file_code", "deal_type", "region", "property_type", "area_m2", "price_total"]
    missing = [k for k in required if k not in cm]
    if missing:
        st.error("ستون‌های لازم پیدا نشد: " + "، ".join(missing))
        st.stop()

    def col(k, default=""):
        return df[cm[k]] if k in cm else default

    out = pd.DataFrame({
        "file_code": df[cm["file_code"]].astype(str).str.strip(),
        "deal_type": df[cm["deal_type"]].apply(normalize_deal_type),
        "region": df[cm["region"]].astype(str).map(normalize_text),
        "address": col("address").astype(str).map(normalize_text) if "address" in cm else "",
        "area_m2": pd.to_numeric(df[cm["area_m2"]], errors="coerce"),
        "price_million": df[cm["price_total"]].apply(parse_price_million),
        "property_type": df[cm["property_type"]].astype(str).map(normalize_text),
        "bedrooms": pd.to_numeric(df[cm["bedrooms"]], errors="coerce") if "bedrooms" in cm else None,
        "description": col("description").astype(str).map(normalize_text) if "description" in cm else "",
        "owner_name": col("owner_name").astype(str).map(normalize_text) if "owner_name" in cm else "",
        "owner_phone": col("owner_phone").astype(str).map(normalize_text) if "owner_phone" in cm else "",
        "internal_notes": col("internal_notes").astype(str).map(normalize_text) if "internal_notes" in cm else "",
        "parking": col("parking").astype(str).map(normalize_text) if "parking" in cm else "",
        "storage": col("storage").astype(str).map(normalize_text) if "storage" in cm else "",
        "elevator": col("elevator").astype(str).map(normalize_text) if "elevator" in cm else "",
        "floor_number": col("floor_number").astype(str).map(normalize_text) if "floor_number" in cm else "",
        "units_per_floor": pd.to_numeric(df[cm["units_per_floor"]], errors="coerce") if "units_per_floor" in cm else None,
        "year_built": col("year_built").astype(str).map(normalize_text) if "year_built" in cm else "",
        "cooling_system": col("cooling_system").astype(str).map(normalize_text) if "cooling_system" in cm else "",
        "heating_system": col("heating_system").astype(str).map(normalize_text) if "heating_system" in cm else "",
        "updated_at": now_utc(),
    })
    return out[out["file_code"].notna() & (out["file_code"] != "")].copy()


def upsert_properties(conn, df: pd.DataFrame) -> int:
    rows = 0
    with conn.cursor() as cur:
        for _, r in df.iterrows():
            cur.execute("""
                insert into properties
                  (file_code, deal_type, region, address, area_m2, price_million, property_type, bedrooms,
                   description, owner_name, owner_phone, internal_notes,
                   parking, storage, elevator, floor_number, units_per_floor, year_built,
                   cooling_system, heating_system, updated_at)
                values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s, now())
                on conflict (file_code) do update set
                  deal_type=excluded.deal_type, region=excluded.region, address=excluded.address,
                  area_m2=excluded.area_m2, price_million=excluded.price_million,
                  property_type=excluded.property_type, bedrooms=excluded.bedrooms,
                  description=excluded.description, owner_name=excluded.owner_name,
                  owner_phone=excluded.owner_phone, internal_notes=excluded.internal_notes,
                  parking=excluded.parking, storage=excluded.storage, elevator=excluded.elevator,
                  floor_number=excluded.floor_number, units_per_floor=excluded.units_per_floor,
                  year_built=excluded.year_built, cooling_system=excluded.cooling_system,
                  heating_system=excluded.heating_system, updated_at=excluded.updated_at
            """, (
                normalize_text(r["file_code"]), normalize_deal_type(r["deal_type"]),
                normalize_text(r["region"]), normalize_text(r["address"]),
                _to_num(r["area_m2"]), _to_num(r["price_million"]),
                normalize_text(r["property_type"]), _to_int(r.get("bedrooms")),
                normalize_text(r.get("description", "")), normalize_text(r.get("owner_name", "")),
                normalize_text(r.get("owner_phone", "")), normalize_text(r.get("internal_notes", "")),
                normalize_text(r.get("parking", "")), normalize_text(r.get("storage", "")),
                normalize_text(r.get("elevator", "")), normalize_text(r.get("floor_number", "")),
                _to_int(r.get("units_per_floor")), normalize_text(r.get("year_built", "")),
                normalize_text(r.get("cooling_system", "")), normalize_text(r.get("heating_system", "")),
            ))
            rows += 1
    return rows


# =========================
# Property cards
# =========================
def _card_front_html(r: dict) -> str:
    code = safe_html(r.get("file_code", ""))
    ptype = safe_html(r.get("property_type", "") or "ملک")
    deal = safe_html(normalize_deal_type(r.get("deal_type", "")) or "")
    region = safe_html(r.get("region", ""))
    price = billion_str_from_million(r.get("price_million"))
    area = _to_num(r.get("area_m2"))
    bed = bedrooms_display(r)
    floor = safe_html(r.get("floor_number", "") or "")
    units = _to_int(r.get("units_per_floor"))
    parking = safe_html(r.get("parking", "") or "")
    storage = safe_html(r.get("storage", "") or "")
    elevator = safe_html(r.get("elevator", "") or "")

    meta_parts = []
    if region:
        meta_parts.append(f"📍 {region}")
    if floor:
        meta_parts.append(f"🏢 طبقه {floor}")
    meta_html = " • ".join(meta_parts) if meta_parts else "<span style='opacity:.6'>—</span>"

    chips = []
    if area is not None:
        chips.append(f"📐 {int(area)} متر")
    if bed:
        chips.append(f"🛏 {bed} خواب")
    if units:
        chips.append(f"🚪 {units} واحد/طبقه")
    if parking:
        chips.append(f"🚗 {parking}")
    if storage:
        chips.append(f"📦 {storage}")
    if elevator:
        chips.append(f"🛗 {elevator}")
    chips_html = "".join(f'<span class="pc-chip">{c}</span>' for c in chips)

    return f"""
    <div class="prop-card">
      <div class="pc-head">
        <div>
          <div class="pc-badge">{ptype}</div>
          <div class="pc-code">کد: {code}</div>
        </div>
        <div class="pc-price-wrap">
          <div class="pc-price">{price or '—'}</div>
          <div class="pc-deal">{deal}</div>
        </div>
      </div>
      <div class="pc-meta">{meta_html}</div>
      <div class="pc-stats">{chips_html}</div>
    </div>
    """


def _card_back_html(r: dict) -> str:
    code = safe_html(r.get("file_code", ""))
    ptype = safe_html(r.get("property_type", "") or "ملک")
    deal = safe_html(normalize_deal_type(r.get("deal_type", "")) or "")
    region = safe_html(r.get("region", ""))
    price = billion_str_from_million(r.get("price_million"))
    deposit = billion_str_from_million(r.get("deposit_million"))
    rent = r.get("rent_million")
    rent_str = f"{int(float(rent))} میلیون" if rent is not None and not (isinstance(rent, float) and pd.isna(rent)) else ""
    address = safe_html(r.get("address", "") or "—")
    cooling = safe_html(r.get("cooling_system", "") or "—")
    heating = safe_html(r.get("heating_system", "") or "—")
    year = safe_html(r.get("year_built", "") or "—")
    floor = safe_html(r.get("floor_number", "") or "—")
    units = _to_int(r.get("units_per_floor"))
    units_str = str(units) if units else "—"
    owner = safe_html(r.get("owner_name", "") or "—")
    owner_phone = safe_html(r.get("owner_phone", "") or "—")
    desc = safe_html(r.get("description", "") or "—")
    notes = safe_html(r.get("internal_notes", "") or "")
    area = _to_num(r.get("area_m2"))
    bed = bedrooms_display(r)

    deal_amounts = f"<b>قیمت:</b> {price or '—'}"
    if deal == "رهن و اجاره":
        parts = []
        if deposit: parts.append(f"رهن {deposit}")
        if rent_str: parts.append(f"اجاره {rent_str}")
        if parts:
            deal_amounts = "<b>رهن/اجاره:</b> " + " • ".join(parts)

    notes_html = f"<div><b>یادداشت:</b> {notes}</div>" if notes else ""

    return f"""
    <div class="prop-card pc-back">
      <div class="pc-head">
        <div>
          <div class="pc-badge">{ptype}</div>
          <div class="pc-code">کد: {code}</div>
        </div>
        <div class="pc-price-wrap">
          <div class="pc-price">{price or '—'}</div>
          <div class="pc-deal">{deal}</div>
        </div>
      </div>
      <div class="pc-back-body">
        <div><b>منطقه:</b> {region or '—'} • <b>متراژ:</b> {int(area) if area else '—'} متر • <b>خواب:</b> {bed or '—'}</div>
        <div><b>آدرس:</b> {address}</div>
        <div><b>طبقه:</b> {floor} • <b>واحد در طبقه:</b> {units_str} • <b>سال ساخت:</b> {year}</div>
        <div><b>سرمایش:</b> {cooling} • <b>گرمایش:</b> {heating}</div>
        <div>{deal_amounts}</div>
        <div><b>مالک:</b> {owner} • <b>تلفن:</b> {owner_phone}</div>
        <div><b>توضیحات:</b> {desc}</div>
        {notes_html}
      </div>
    </div>
    """


def _render_card_edit_form(code: str, prefix: str):
    ex = pd.read_sql_query("select * from properties where file_code=%s", conn, params=(code,))
    if ex.empty:
        st.error("فایل پیدا نشد.")
        return
    r = ex.iloc[0].to_dict()

    def v(k, d=""):
        val = r.get(k)
        if val is None or (isinstance(val, float) and pd.isna(val)):
            return d
        return val

    st.markdown("**✏️ ویرایش فایل**")
    with st.form(f"{prefix}_edit_form_{code}"):
        deal_type = st.selectbox(
            "نوع معامله", ["خرید و فروش", "رهن و اجاره"],
            index=0 if normalize_deal_type(v("deal_type")) == "خرید و فروش" else 1,
            key=f"{prefix}_ef_deal_{code}",
        )
        property_type = st.text_input("نوع ملک", value=str(v("property_type")), key=f"{prefix}_ef_ptype_{code}")
        region = st.text_input("منطقه", value=str(v("region")), key=f"{prefix}_ef_region_{code}")
        address = st.text_input("آدرس", value=str(v("address")), key=f"{prefix}_ef_addr_{code}")

        c1, c2, c3 = st.columns(3)
        with c1:
            area_m2 = st.number_input("متراژ", min_value=0.0, value=float(v("area_m2", 0.0) or 0.0), step=1.0, key=f"{prefix}_ef_area_{code}")
        with c2:
            bedrooms = st.number_input("خواب", min_value=0, value=int(v("bedrooms", 0) or 0), step=1, key=f"{prefix}_ef_bed_{code}")
        with c3:
            price_million = st.number_input("قیمت (میلیون)", min_value=0.0, value=float(v("price_million", 0.0) or 0.0), step=50.0, key=f"{prefix}_ef_price_{code}")

        c1, c2 = st.columns(2)
        with c1:
            deposit_million = st.number_input("رهن (میلیون)", min_value=0.0, value=float(v("deposit_million", 0.0) or 0.0), step=50.0, key=f"{prefix}_ef_dep_{code}")
        with c2:
            rent_million = st.number_input("اجاره (میلیون)", min_value=0.0, value=float(v("rent_million", 0.0) or 0.0), step=1.0, key=f"{prefix}_ef_rent_{code}")

        c1, c2, c3 = st.columns(3)
        with c1:
            floor_number = st.text_input("طبقه", value=str(v("floor_number")), key=f"{prefix}_ef_floor_{code}")
        with c2:
            units_per_floor = st.number_input("واحد در طبقه", min_value=0, value=int(v("units_per_floor", 0) or 0), step=1, key=f"{prefix}_ef_units_{code}")
        with c3:
            year_built = st.text_input("سال ساخت", value=str(v("year_built")), key=f"{prefix}_ef_year_{code}")

        c1, c2, c3 = st.columns(3)
        with c1:
            parking = st.text_input("پارکینگ", value=str(v("parking")), key=f"{prefix}_ef_park_{code}")
        with c2:
            storage = st.text_input("انباری", value=str(v("storage")), key=f"{prefix}_ef_stor_{code}")
        with c3:
            elevator = st.text_input("آسانسور", value=str(v("elevator")), key=f"{prefix}_ef_elev_{code}")

        cooling_cur = normalize_text(v("cooling_system"))
        heating_cur = normalize_text(v("heating_system"))
        cooling_idx = COOLING_OPTIONS.index(cooling_cur) if cooling_cur in COOLING_OPTIONS else 0
        heating_idx = HEATING_OPTIONS.index(heating_cur) if heating_cur in HEATING_OPTIONS else 0
        c1, c2 = st.columns(2)
        with c1:
            cooling_system = st.selectbox("سرمایش", COOLING_OPTIONS, index=cooling_idx, key=f"{prefix}_ef_cool_{code}")
        with c2:
            heating_system = st.selectbox("گرمایش", HEATING_OPTIONS, index=heating_idx, key=f"{prefix}_ef_heat_{code}")

        description = st.text_area("توضیحات", value=str(v("description")), key=f"{prefix}_ef_desc_{code}")
        owner_name = st.text_input("مالک", value=str(v("owner_name")), key=f"{prefix}_ef_owner_{code}")
        owner_phone = st.text_input("شماره مالک", value=str(v("owner_phone")), key=f"{prefix}_ef_oph_{code}")
        internal_notes = st.text_area("یادداشت", value=str(v("internal_notes")), key=f"{prefix}_ef_notes_{code}")

        if st.form_submit_button("💾 ذخیره تغییرات"):
            with conn.cursor() as cur:
                cur.execute("""
                    update properties set
                      deal_type=%s, property_type=%s, region=%s, address=%s,
                      area_m2=%s, bedrooms=%s, price_million=%s, deposit_million=%s, rent_million=%s,
                      floor_number=%s, units_per_floor=%s, year_built=%s,
                      parking=%s, storage=%s, elevator=%s,
                      cooling_system=%s, heating_system=%s,
                      description=%s, owner_name=%s, owner_phone=%s, internal_notes=%s,
                      updated_at=now()
                    where file_code=%s
                """, (
                    normalize_deal_type(deal_type), normalize_text(property_type),
                    normalize_text(region), normalize_text(address),
                    float(area_m2) if area_m2 else None, int(bedrooms) if bedrooms else 0,
                    float(price_million) if price_million else None,
                    float(deposit_million) if deposit_million else None,
                    float(rent_million) if rent_million else None,
                    normalize_text(floor_number), int(units_per_floor) if units_per_floor else None,
                    normalize_text(year_built),
                    normalize_text(parking), normalize_text(storage), normalize_text(elevator),
                    normalize_text(cooling_system), normalize_text(heating_system),
                    normalize_text(description), normalize_text(owner_name),
                    normalize_text(owner_phone), normalize_text(internal_notes),
                    code,
                ))
            clear_caches()
            st.session_state[f"{prefix}_edit_open_{code}"] = False
            st.success("ذخیره شد.")
            st.rerun()


def _render_one_card(r: dict, prefix: str):
    code = normalize_text(r.get("file_code"))
    if not code:
        return
    flip_key = f"{prefix}_flip_{code}"
    pending_key = f"{prefix}_del_pending_{code}"
    edit_key = f"{prefix}_edit_open_{code}"

    flipped = st.session_state.get(flip_key, False)

    if not flipped:
        st.markdown(_card_front_html(r), unsafe_allow_html=True)
        if st.button("👁 جزئیات", key=f"{prefix}_flipbtn_{code}", use_container_width=True):
            st.session_state[flip_key] = True
            st.rerun()
        return

    st.markdown(_card_back_html(r), unsafe_allow_html=True)

    c1, c2 = st.columns(2)
    with c1:
        if st.button("⬅️ بستن", key=f"{prefix}_close_{code}", use_container_width=True):
            st.session_state[flip_key] = False
            st.session_state[edit_key] = False
            st.session_state[pending_key] = False
            st.rerun()
    with c2:
        if st.button("✏️ ویرایش", key=f"{prefix}_editbtn_{code}", use_container_width=True):
            st.session_state[edit_key] = not st.session_state.get(edit_key, False)
            st.rerun()

    if st.session_state.get(edit_key):
        _render_card_edit_form(code, prefix)

    if st.session_state.get(pending_key):
        st.error(f"⚠️ آیا از حذف «{code}» مطمئنید؟ تصاویر هم پاک می‌شوند.")
        cc1, cc2 = st.columns(2)
        with cc1:
            if st.button("✅ تایید حذف", key=f"{prefix}_delyes_{code}", use_container_width=True):
                try:
                    delete_property_fully(code)
                    clear_caches()
                    for k in (flip_key, pending_key, edit_key):
                        st.session_state[k] = False
                    st.success("حذف شد.")
                    st.rerun()
                except Exception as e:
                    st.error(f"خطا: {e}")
        with cc2:
            if st.button("❌ انصراف", key=f"{prefix}_delno_{code}", use_container_width=True):
                st.session_state[pending_key] = False
                st.rerun()
    else:
        if st.button("🗑 حذف", key=f"{prefix}_delbtn_{code}", use_container_width=True):
            st.session_state[pending_key] = True
            st.rerun()


def _render_files_cards(deal_filter, prefix: str):
    regions, ptypes = fetch_filter_values(DATABASE_URL)

    c1, c2, c3 = st.columns([1.3, 1, 0.8])
    with c1:
        q = st.text_input("جستجو", placeholder="کد فایل / منطقه / نوع ملک ...", key=f"{prefix}_q")
    with c2:
        if deal_filter is None:
            deal = st.selectbox("نوع معامله", ["همه", "خرید و فروش", "رهن و اجاره"], key=f"{prefix}_deal")
        else:
            st.text_input("نوع معامله", value=deal_filter, disabled=True, key=f"{prefix}_deal_ro")
            deal = deal_filter
    with c3:
        page_size = st.selectbox("تعداد در صفحه", [6, 9, 12, 18, 24], index=2, key=f"{prefix}_ps")

    r1, r2 = st.columns([1, 1])
    with r1:
        sel_regions = st.multiselect("فیلتر منطقه", options=regions, default=[], key=f"{prefix}_ms_region")
    with r2:
        sel_ptypes = st.multiselect("فیلتر نوع ملک", options=ptypes, default=[], key=f"{prefix}_ms_ptype")

    # --- تشخیص تغییر فیلتر و ریست صفحه ---
    filter_sig = "|".join([
        (q or "").strip(),
        str(deal or ""),
        ",".join(sorted(sel_regions or [])),
        ",".join(sorted(sel_ptypes or [])),
        str(page_size),
    ])
    sig_key = f"{prefix}_filter_sig"
    page_key = f"{prefix}_page"
    if st.session_state.get(sig_key) != filter_sig:
        st.session_state[sig_key] = filter_sig
        if page_key in st.session_state:
            del st.session_state[page_key]

    # --- ساخت where ---
    where = ["1=1"]
    params = []
    if q.strip():
        like = f"%{q.strip()}%"
        where.append("(file_code ILIKE %s OR region ILIKE %s OR property_type ILIKE %s)")
        params += [like, like, like]
    if deal_filter is not None:
        where.append("lower(trim(deal_type)) = lower(trim(%s))")
        params.append(deal_filter)
    elif deal != "همه":
        where.append("lower(trim(deal_type)) = lower(trim(%s))")
        params.append(deal)
    if sel_regions:
        where.append("lower(trim(region)) = any(%s)")
        params.append([normalize_text(x).lower() for x in sel_regions])
    if sel_ptypes:
        where.append("lower(trim(property_type)) = any(%s)")
        params.append([normalize_text(x).lower() for x in sel_ptypes])

    where_sql = " and ".join(where)

    # --- شمارش با مدیریت خطا ---
    try:
        count_df = pd.read_sql_query(
            f"select count(*) as c from properties where {where_sql}",
            conn,
            params=tuple(params),
        )
        total = int(count_df.iloc[0]["c"])
    except Exception as e:
        st.error(f"خطا در شمارش فایل‌ها: {e}")
        return

    if total == 0:
        st.info("فایلی پیدا نشد.")
        return

    total_pages = max(1, (total + page_size - 1) // page_size)

    # --- اعتبارسنجی صفحهٔ ذخیره‌شده ---
    if page_key in st.session_state:
        try:
            stored = st.session_state[page_key]
            if (not isinstance(stored, int)) or stored < 1 or stored > total_pages:
                del st.session_state[page_key]
        except Exception:
            try:
                del st.session_state[page_key]
            except Exception:
                pass

    pc1, pc2 = st.columns([1, 3])
    with pc1:
        page = st.number_input(
            "صفحه",
            min_value=1,
            max_value=total_pages,
            value=1,
            step=1,
            key=page_key,
        )
    with pc2:
        st.caption(f"مجموع {total} فایل — صفحه {page} از {total_pages}")

    offset = (page - 1) * page_size

    # --- بارگذاری داده‌ها ---
    try:
        rows = pd.read_sql_query(f"""
            select file_code, deal_type, property_type, region, address, area_m2, bedrooms,
                   price_million, deposit_million, rent_million,
                   parking, storage, elevator, floor_number, units_per_floor, year_built,
                   cooling_system, heating_system,
                   owner_name, owner_phone, description, internal_notes
            from properties
            where {where_sql}
            order by updated_at desc nulls last
            limit %s offset %s
        """, conn, params=tuple(params + [int(page_size), int(offset)]))
    except Exception as e:
        st.error(f"خطا در بارگذاری فایل‌ها: {e}")
        return

    if rows.empty:
        st.info("در این صفحه فایلی نیست.")
        return

    per_row = 3
    data = rows.to_dict("records")
    for i in range(0, len(data), per_row):
        cols = st.columns(per_row)
        for j in range(per_row):
            if i + j < len(data):
                with cols[j]:
                    _render_one_card(data[i + j], prefix)


def admin_files_list_tab():
    vip_title("لیست فایل‌ها")
    st.caption("👁 روی هر کارت «جزئیات» بزنید تا پشت کارت با تمام اطلاعات باز شود.")
    tab_sale, tab_rent, tab_all = st.tabs(["🏠 خرید و فروش", "🔑 رهن و اجاره", "📋 همه فایل‌ها"])
    with tab_sale:
        _render_files_cards(deal_filter="خرید و فروش", prefix="sale")
    with tab_rent:
        _render_files_cards(deal_filter="رهن و اجاره", prefix="rent")
    with tab_all:
        _render_files_cards(deal_filter=None, prefix="all")


# =========================
# Admin — Add/Edit form
# =========================
def admin_add_edit_property_tab():
    vip_title("ثبت / ویرایش فایل")
    code_lookup = st.text_input("کد فایل برای ویرایش/بررسی", key="prop_lookup").strip()

    existing = None
    if code_lookup:
        ex = pd.read_sql_query("select * from properties where file_code=%s", conn, params=(code_lookup,))
        if not ex.empty:
            existing = ex.iloc[0].to_dict()
            st.info("این کد وجود دارد. ذخیره = آپدیت.")
        else:
            st.success("کد جدید است.")

    def exv(k, d=""):
        if not existing:
            return d
        val = existing.get(k)
        if val is None or (isinstance(val, float) and pd.isna(val)):
            return d
        return val

    with st.form("prop_form"):
        file_code = st.text_input("کد فایل *", value=str(code_lookup or ""), key="prop_code")
        deal_type = st.selectbox(
            "نوع معامله", ["خرید و فروش", "رهن و اجاره"],
            index=0 if normalize_deal_type(exv("deal_type", "خرید و فروش")) == "خرید و فروش" else 1,
            key="prop_deal",
        )
        property_type = st.text_input("نوع ملک", value=str(exv("property_type")), key="prop_ptype")
        region = st.text_input("منطقه", value=str(exv("region")), key="prop_region")
        address = st.text_input("آدرس", value=str(exv("address")), key="prop_addr")

        c1, c2, c3 = st.columns(3)
        with c1:
            area_m2 = st.number_input("متراژ", min_value=0.0, value=float(exv("area_m2", 0.0) or 0.0), step=1.0, key="prop_area")
        with c2:
            bedrooms = st.number_input("خواب", min_value=0, value=int(exv("bedrooms", 0) or 0), step=1, key="prop_bed")
        with c3:
            price_million = st.number_input("قیمت (میلیون)", min_value=0.0, value=float(exv("price_million", 0.0) or 0.0), step=50.0, key="prop_price")

        st.markdown("**رهن و اجاره (برای فایل‌های اجاره‌ای):**")
        c1, c2 = st.columns(2)
        with c1:
            deposit_million = st.number_input("رهن (میلیون)", min_value=0.0, value=float(exv("deposit_million", 0.0) or 0.0), step=50.0, key="prop_dep")
        with c2:
            rent_million = st.number_input("اجاره (میلیون)", min_value=0.0, value=float(exv("rent_million", 0.0) or 0.0), step=1.0, key="prop_rent")

        st.markdown("**مشخصات ساختمان:**")
        c1, c2, c3 = st.columns(3)
        with c1:
            floor_number = st.text_input("طبقه", value=str(exv("floor_number")), placeholder="مثلاً ۳ یا همکف", key="prop_floor")
        with c2:
            units_per_floor = st.number_input("واحد در طبقه", min_value=0, value=int(exv("units_per_floor", 0) or 0), step=1, key="prop_units")
        with c3:
            year_built = st.text_input("سال ساخت", value=str(exv("year_built")), placeholder="۱۳۹۵ یا ۵ سال", key="prop_year")

        c1, c2, c3 = st.columns(3)
        with c1:
            parking = st.text_input("پارکینگ", value=str(exv("parking")), placeholder="دارد / ۲ عدد", key="prop_park")
        with c2:
            storage = st.text_input("انباری", value=str(exv("storage")), placeholder="دارد / ندارد", key="prop_stor")
        with c3:
            elevator = st.text_input("آسانسور", value=str(exv("elevator")), placeholder="دارد / ندارد", key="prop_elev")

        cooling_cur = normalize_text(exv("cooling_system"))
        heating_cur = normalize_text(exv("heating_system"))
        cooling_idx = COOLING_OPTIONS.index(cooling_cur) if cooling_cur in COOLING_OPTIONS else 0
        heating_idx = HEATING_OPTIONS.index(heating_cur) if heating_cur in HEATING_OPTIONS else 0
        c1, c2 = st.columns(2)
        with c1:
            cooling_system = st.selectbox("سرمایش", COOLING_OPTIONS, index=cooling_idx, key="prop_cool")
        with c2:
            heating_system = st.selectbox("گرمایش", HEATING_OPTIONS, index=heating_idx, key="prop_heat")

        description = st.text_area("توضیحات", value=str(exv("description")), key="prop_desc")
        owner_name = st.text_input("مالک", value=str(exv("owner_name")), key="prop_owner")
        owner_phone = st.text_input("شماره مالک", value=str(exv("owner_phone")), key="prop_owner_phone")
        internal_notes = st.text_area("یادداشت داخلی", value=str(exv("internal_notes")), key="prop_notes")

        colA, colB, _ = st.columns([1, 1, 2])
        save_btn = colA.form_submit_button("💾 ذخیره")
        del_btn = colB.form_submit_button("🗑 حذف")

    if save_btn:
        if not file_code.strip():
            st.error("کد فایل الزامی است.")
            return
        with conn.cursor() as cur:
            cur.execute("""
                insert into properties
                  (file_code, deal_type, region, address, area_m2, price_million, deposit_million, rent_million,
                   property_type, bedrooms, description, owner_name, owner_phone, internal_notes,
                   parking, storage, elevator, floor_number, units_per_floor, year_built,
                   cooling_system, heating_system, updated_at)
                values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s, now())
                on conflict (file_code) do update set
                  deal_type=excluded.deal_type, region=excluded.region, address=excluded.address,
                  area_m2=excluded.area_m2, price_million=excluded.price_million,
                  deposit_million=excluded.deposit_million, rent_million=excluded.rent_million,
                  property_type=excluded.property_type, bedrooms=excluded.bedrooms,
                  description=excluded.description, owner_name=excluded.owner_name,
                  owner_phone=excluded.owner_phone, internal_notes=excluded.internal_notes,
                  parking=excluded.parking, storage=excluded.storage, elevator=excluded.elevator,
                  floor_number=excluded.floor_number, units_per_floor=excluded.units_per_floor,
                  year_built=excluded.year_built, cooling_system=excluded.cooling_system,
                  heating_system=excluded.heating_system, updated_at=excluded.updated_at
            """, (
                normalize_text(file_code), normalize_deal_type(deal_type),
                normalize_text(region), normalize_text(address),
                float(area_m2) if area_m2 else None, float(price_million) if price_million else None,
                float(deposit_million) if deposit_million else None, float(rent_million) if rent_million else None,
                normalize_text(property_type), int(bedrooms) if bedrooms else 0,
                normalize_text(description), normalize_text(owner_name),
                normalize_text(owner_phone), normalize_text(internal_notes),
                normalize_text(parking), normalize_text(storage), normalize_text(elevator),
                normalize_text(floor_number), int(units_per_floor) if units_per_floor else None,
                normalize_text(year_built), normalize_text(cooling_system), normalize_text(heating_system),
            ))
        clear_caches()
        st.success("ذخیره شد.")
        st.rerun()

    if del_btn:
        if not file_code.strip():
            st.error("کد فایل را وارد کنید.")
            return
        delete_property_fully(file_code.strip())
        clear_caches()
        st.success("حذف شد.")
        st.rerun()


# =========================
# Images / Excel
# =========================
def admin_manage_images_tab():
    vip_title("مدیریت تصاویر")
    if supabase is None:
        st.warning("سرویس Supabase در دسترس نیست یا تنظیم نشده. آپلود تصویر غیرفعال است.")
    files_df = pd.read_sql_query("select file_code, property_type, region from properties order by file_code", conn)
    if files_df.empty:
        st.info("هیچ فایلی وجود ندارد.")
        return

    file_code = st.selectbox(
        "کد فایل",
        options=files_df["file_code"].tolist(),
        format_func=lambda x: f"{x} — {files_df.loc[files_df['file_code']==x, 'property_type'].iloc[0] or '—'}",
        key="img_file_code",
    )
    images_df = get_property_images(file_code)
    st.subheader("تصاویر موجود")
    if not images_df.empty:
        cols = st.columns(min(3, len(images_df)))
        for idx, row in images_df.iterrows():
            with cols[idx % len(cols)]:
                st.image(row["image_url"], use_container_width=True)
                if st.button(f"🗑 حذف {idx+1}", key=f"del_img_{row['id']}"):
                    delete_property_image(int(row["id"]), row["image_url"])
                    st.rerun()
    else:
        st.info("تصویری ثبت نشده.")

    st.subheader("آپلود تصاویر")
    uploaded_files = st.file_uploader("JPG/PNG", type=["jpg", "jpeg", "png"], accept_multiple_files=True, key="img_uploader_admin")
    if uploaded_files and st.button("📤 آپلود", key="upload_images_btn_admin"):
        if supabase is None:
            st.error("Supabase در دسترس نیست.")
        else:
            start = int(images_df["sort_order"].max()) + 1 if not images_df.empty else 0
            ok = 0
            for i, uf in enumerate(uploaded_files):
                url = upload_property_image(file_code, uf)
                if url:
                    with conn.cursor() as cur:
                        cur.execute("insert into property_images (file_code, image_url, sort_order) values (%s,%s,%s)",
                                    (file_code, url, start + i))
                    ok += 1
            if ok:
                st.success(f"{ok} تصویر آپلود شد.")
                st.rerun()


def admin_upload_tab():
    vip_title("آپلود اکسل")
    st.caption("ستون‌های اختیاری جدید: پارکینگ، انباری، آسانسور، طبقه، واحد در طبقه، سال ساخت، سرمایش، گرمایش")
    up = st.file_uploader("آپلود Excel", type=["xlsx"], key="adm_upload_excel")
    if up is None:
        return
    df = load_excel(up)
    st.write("پیش‌نمایش:", df.head(30))
    if st.button("بروزرسانی دیتابیس", key="adm_do_upsert"):
        n = upsert_properties(conn, df)
        with conn.cursor() as cur:
            cur.execute("insert into uploads(uploaded_at, rows_read, rows_upserted) values (%s,%s,%s)",
                        (now_utc(), int(len(df)), int(n)))
        clear_caches()
        st.success(f"{n} ردیف درج/آپدیت شد.")
        st.rerun()


# =========================
# Applicants (upgraded)
# =========================
def match_applicant(app_row: dict, limit: int = 100) -> pd.DataFrame:
    where = ["1=1"]
    params = []

    deal = normalize_deal_type(app_row.get("deal_type"))
    if deal:
        where.append("lower(trim(deal_type)) = lower(trim(%s))")
        params.append(deal)

    regions = parse_multi(app_row.get("region"))
    if regions:
        ph = ",".join(["%s"] * len(regions))
        where.append(f"lower(trim(region)) IN ({ph})")
        params.extend([r.lower() for r in regions])

    ptypes = parse_multi(app_row.get("desired_property_type"))
    if ptypes:
        ph = ",".join(["%s"] * len(ptypes))
        where.append(f"lower(trim(property_type)) IN ({ph})")
        params.extend([p.lower() for p in ptypes])

    bmin = app_row.get("budget_min_million")
    if bmin is not None and not (isinstance(bmin, float) and pd.isna(bmin)):
        try:
            v = float(bmin)
            if v > 0:
                where.append("price_million is not null and price_million >= %s")
                params.append(v)
        except Exception:
            pass

    bmax = app_row.get("budget_max_million")
    if bmax is not None and not (isinstance(bmax, float) and pd.isna(bmax)):
        try:
            v = float(bmax)
            if v > 0:
                where.append("price_million is not null and price_million <= %s")
                params.append(v)
        except Exception:
            pass

    bedmin = app_row.get("bedrooms_min")
    if bedmin is not None and not (isinstance(bedmin, float) and pd.isna(bedmin)):
        try:
            v = int(float(bedmin))
            if v > 0:
                where.append("(bedrooms is null OR bedrooms >= %s)")
                params.append(v)
        except Exception:
            pass

    q = f"""
        select file_code, deal_type, region, property_type, bedrooms, area_m2,
               price_million, deposit_million, rent_million, parking, storage, elevator,
               description, updated_at
        from properties
        where {" and ".join(where)}
        order by updated_at desc nulls last
        limit {int(limit)}
    """
    return pd.read_sql_query(q, conn, params=tuple(params))


def _applicant_summary_html(app: dict, match_count: int) -> str:
    name = safe_html(app.get("full_name") or "بدون نام")
    phone = safe_html(app.get("phone") or "—")
    deal = safe_html(normalize_deal_type(app.get("deal_type")) or "—")

    regions = parse_multi(app.get("region"))
    ptypes = parse_multi(app.get("desired_property_type"))

    regions_str = " • ".join(safe_html(r) for r in regions) if regions else "همه مناطق"
    ptypes_str = " • ".join(safe_html(p) for p in ptypes) if ptypes else "همه انواع"

    bmin = app.get("budget_min_million")
    bmax = app.get("budget_max_million")
    budget_parts = []
    if bmin is not None and not (isinstance(bmin, float) and pd.isna(bmin)) and float(bmin) > 0:
        budget_parts.append(f"از {int(float(bmin)):,}")
    if bmax is not None and not (isinstance(bmax, float) and pd.isna(bmax)) and float(bmax) > 0:
        budget_parts.append(f"تا {int(float(bmax)):,}")
    budget = " ".join(budget_parts) + " میلیون" if budget_parts else "بدون محدودیت"

    bedmin = app.get("bedrooms_min")
    bed_html = ""
    if bedmin is not None and not (isinstance(bedmin, float) and pd.isna(bedmin)) and int(bedmin) > 0:
        bed_html = f'<span class="ac-chip">🛏 حداقل {int(bedmin)} خواب</span>'

    return f"""
    <div class="applicant-card">
      <div class="ac-head">
        <div>
          <div class="ac-name">{name}</div>
          <div class="ac-phone">📞 {phone}</div>
        </div>
        <div class="ac-badge">{deal}</div>
      </div>
      <div class="ac-meta">
        <span class="ac-chip">📍 {regions_str}</span>
        <span class="ac-chip">🏠 {ptypes_str}</span>
        {bed_html}
      </div>
      <div class="ac-budget">💰 {safe_html(budget)}</div>
      <div class="ac-matches">
        <span class="ac-match-count">{match_count}</span> مورد مناسب پیدا شد
      </div>
    </div>
    """


def _property_mini_card_html(prop: dict) -> str:
    code = safe_html(prop.get("file_code") or "")
    ptype = safe_html(prop.get("property_type") or "ملک")
    region = safe_html(prop.get("region") or "—")
    deal = normalize_deal_type(prop.get("deal_type") or "")

    area = prop.get("area_m2")
    area_str = ""
    try:
        if area is not None and not (isinstance(area, float) and pd.isna(area)):
            area_str = f"{int(float(area))} متر"
    except Exception:
        pass

    bed = bedrooms_display(prop)
    price = billion_str_from_million(prop.get("price_million"))
    deposit = billion_str_from_million(prop.get("deposit_million"))
    rent = prop.get("rent_million")
    rent_str = ""
    try:
        if rent is not None and not (isinstance(rent, float) and pd.isna(rent)):
            rent_str = f"{int(float(rent))} میلیون"
    except Exception:
        pass

    parking = safe_html(prop.get("parking") or "")
    storage = safe_html(prop.get("storage") or "")
    elevator = safe_html(prop.get("elevator") or "")

    if deal == "رهن و اجاره" and (deposit or rent_str):
        parts = []
        if deposit:
            parts.append(f"رهن: {deposit}")
        if rent_str:
            parts.append(f"اجاره: {rent_str}")
        amount_html = " • ".join(parts)
    else:
        amount_html = price or "—"

    chips = []
    if area_str:
        chips.append(f"📐 {area_str}")
    if bed:
        chips.append(f"🛏 {bed} خواب")
    if parking:
        chips.append(f"🚗 {parking}")
    if storage:
        chips.append(f"📦 {storage}")
    if elevator:
        chips.append(f"🛗 {elevator}")
    chips_html = "".join(f'<span class="ac-chip">{c}</span>' for c in chips)

    return f"""
    <div class="match-card">
      <div class="mc-head">
        <div>
          <div class="ac-badge">{ptype}</div>
          <div class="mc-code">کد: {code}</div>
        </div>
        <div class="mc-amount">{amount_html}</div>
      </div>
      <div class="mc-region">📍 {region}</div>
      <div class="ac-meta">{chips_html}</div>
    </div>
    """


def _render_applicant_block(app: dict, matches_df: pd.DataFrame, index: int):
    aid = int(app["id"])
    expand_key = f"app_expand_{aid}"
    match_count = len(matches_df)

    st.markdown(_applicant_summary_html(app, match_count), unsafe_allow_html=True)

    if match_count > 0:
        if st.button(
            f"👁 مشاهده {match_count} مورد مناسب",
            key=f"app_btn_{aid}",
            use_container_width=True,
        ):
            st.session_state[expand_key] = not st.session_state.get(expand_key, False)
            st.rerun()
    else:
        st.button("موردی یافت نشد", key=f"app_btn_{aid}", use_container_width=True, disabled=True)

    if st.session_state.get(expand_key, False) and match_count > 0:
        st.markdown(
            f"<div class='match-panel-title'>📋 موارد مناسب برای «{safe_html(app.get('full_name') or '')}»</div>",
            unsafe_allow_html=True,
        )
        st.markdown(
            f"<div class='match-panel-contact'>📞 تماس: <b>{safe_html(app.get('phone') or '—')}</b></div>",
            unsafe_allow_html=True,
        )
        if app.get("notes"):
            st.caption(f"📝 یادداشت: {app['notes']}")

        for m in matches_df.head(5).to_dict("records"):
            st.markdown(_property_mini_card_html(m), unsafe_allow_html=True)

        if match_count > 5:
            st.caption(f"و {match_count - 5} مورد دیگر...")


def applicants_tab():
    vip_title("متقاضیان")

    with st.expander("➕ ثبت متقاضی جدید", expanded=False):
        regions_all, ptypes_all = fetch_filter_values(DATABASE_URL)

        with st.form("app_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            with c1:
                full_name = st.text_input("نام و نام خانوادگی *", key="app_name")
            with c2:
                phone = st.text_input("شماره تماس *", key="app_phone")

            deal_type = st.selectbox(
                "نوع معامله *", ["خرید و فروش", "رهن و اجاره"], key="app_deal"
            )

            st.markdown("**📍 مناطق موردنظر** — خالی = همهٔ مناطق")
            sel_regions = st.multiselect(
                "مناطق", options=regions_all, default=[], key="app_regions"
            )

            st.markdown("**🏠 نوع ملک موردنظر** — خالی = همهٔ انواع")
            sel_ptypes = st.multiselect(
                "نوع ملک", options=ptypes_all, default=[], key="app_ptypes"
            )

            st.markdown("**💰 بودجه (میلیون تومان)**")
            c1, c2, c3 = st.columns(3)
            with c1:
                budget_min = st.number_input(
                    "حداقل بودجه", min_value=0.0, value=0.0, step=50.0, key="app_bmin"
                )
            with c2:
                budget_max = st.number_input(
                    "حداکثر بودجه", min_value=0.0, value=5000.0, step=50.0, key="app_bmax"
                )
            with c3:
                bedrooms_min = st.number_input(
                    "حداقل خواب", min_value=0, value=0, step=1, key="app_bedmin"
                )

            notes = st.text_area("توضیحات/نیازها", key="app_notes")

            if st.form_submit_button("📝 ثبت متقاضی"):
                if not normalize_text(full_name) or not normalize_text(phone):
                    st.error("نام و شمارهٔ تماس الزامی است.")
                else:
                    with conn.cursor() as cur:
                        cur.execute(
                            """
                            insert into applicants(
                                full_name, phone, deal_type, desired_property_type, region,
                                budget_min_million, budget_max_million, bedrooms_min,
                                notes, created_at, updated_at
                            )
                            values (%s,%s,%s,%s,%s,%s,%s,%s,%s, now(), now())
                            """,
                            (
                                normalize_text(full_name),
                                normalize_text(phone),
                                normalize_deal_type(deal_type),
                                ",".join(sel_ptypes),
                                ",".join(sel_regions),
                                float(budget_min) if budget_min else 0.0,
                                float(budget_max) if budget_max else None,
                                int(bedrooms_min) if bedrooms_min else 0,
                                normalize_text(notes),
                            ),
                        )
                    st.success("متقاضی ثبت شد.")
                    st.rerun()

    apps_df = pd.read_sql_query(
        """
        select id, full_name, phone, deal_type, desired_property_type, region,
               budget_min_million, budget_max_million, bedrooms_min, notes, created_at
        from applicants
        order by created_at desc
        limit 100
        """,
        conn,
    )

    if apps_df.empty:
        st.info("هنوز متقاضی ثبت نشده است.")
        return

    apps_list = apps_df.to_dict("records")

    with st.spinner("در حال یافتن موارد مناسب برای همهٔ متقاضیان..."):
        rows = [(app, match_applicant(app, limit=100)) for app in apps_list]

    only_with = st.checkbox(
        "فقط متقاضیان با مورد مناسب", value=False, key="app_only_matched"
    )
    if only_with:
        rows = [(a, m) for a, m in rows if not m.empty]

    if not rows:
        st.info("با فیلتر فعلی، متقاضی‌ای نمایش داده نمی‌شود.")
    else:
        vip_title(f"لیست متقاضیان ({len(rows)} نفر)")
        per_row = 2
        for i in range(0, len(rows), per_row):
            cols = st.columns(per_row)
            for j in range(per_row):
                if i + j < len(rows):
                    app, matches = rows[i + j]
                    with cols[j]:
                        _render_applicant_block(app, matches, i + j)
                        st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)

    st.divider()
    vip_title("حذف متقاضی")
    del_id = st.selectbox(
        "انتخاب متقاضی برای حذف",
        apps_df["id"].tolist(),
        format_func=lambda x: f"{int(x)} — {apps_df.loc[apps_df['id']==x, 'full_name'].iloc[0]}",
        key="delete_applicant_select",
    )
    if st.button("🗑 حذف متقاضی", key="delete_applicant_btn"):
        name = apps_df.loc[apps_df["id"] == del_id, "full_name"].iloc[0]
        st.warning(f"آیا از حذف «{name}» مطمئنید؟")
        c1, c2 = st.columns(2)
        if c1.button("✅ بله، حذف شود", key="confirm_del_app"):
            with conn.cursor() as cur:
                cur.execute("delete from applicants where id=%s", (int(del_id),))
            st.success("حذف شد.")
            st.rerun()
        if c2.button("❌ انصراف", key="cancel_del_app"):
            st.rerun()


# =========================
# Main Tabs
# =========================
t1, t2, t3, t4, t5, t6 = st.tabs(
    ["لیست فایل‌ها", "آپلود اکسل", "ثبت/ویرایش فایل", "مدیریت تصاویر", "متقاضیان", "راهنما"]
)
with t1:
    admin_files_list_tab()
with t2:
    admin_upload_tab()
with t3:
    admin_add_edit_property_tab()
with t4:
    admin_manage_images_tab()
with t5:
    applicants_tab()
with t6:
    vip_title("راهنما")
    st.write("قیمت‌ها بر حسب **میلیون** هستند. مثال: **۵ میلیارد = ۵۰۰۰**")
    st.write("در تب «لیست فایل‌ها»، هر کارت شامل خلاصه است و با زدن «جزئیات» پشت آن با تمام اطلاعات باز می‌شود.")
    st.write("در پشت کارت می‌توانید فایل را **ویرایش** یا **حذف** کنید.")
    st.write("در تب «متقاضیان»، منطقه و نوع ملک به‌صورت چندانتخابی هستند و همهٔ متقاضیان به‌طور خودکار با فایل‌ها مچ می‌شوند.")
    st.write("روی دکمهٔ «مشاهده N مورد مناسب» بزنید تا فایل‌های پیشنهادی و شمارهٔ تماس متقاضی نمایش داده شود.")
    st.caption(f"حالت خودکار تم: روشن ۷صبح–۷شب به وقت {APP_TIMEZONE}")
