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


# =========================
# Streamlit config (MUST be first st.*)
# =========================
st.set_page_config(page_title="Matin Realty", layout="wide")


# =========================
# ENV
# =========================
DATABASE_URL = os.environ.get("DATABASE_URL", "").strip()
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "").strip()
SUPABASE_URL = os.environ.get("SUPABASE_URL", "").strip()
SUPABASE_SERVICE_ROLE_KEY = os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "").strip()
APP_TIMEZONE = os.environ.get("APP_TIMEZONE", "Asia/Tehran").strip()

NOOR_LOGO_URL = "https://tpjkzusrrkwppbhsmsno.supabase.co/storage/v1/object/public/logos/noor.png"

if not DATABASE_URL:
    st.error("متغیر محیطی DATABASE_URL تنظیم نشده است.")
    st.stop()

if not ADMIN_PASSWORD:
    st.error("متغیر محیطی ADMIN_PASSWORD تنظیم نشده است.")
    st.stop()


# =========================
# Supabase client
# =========================
@st.cache_resource
def get_supabase_client() -> Client | None:
    if not SUPABASE_URL or not SUPABASE_SERVICE_ROLE_KEY:
        return None
    try:
        return create_client(SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY)
    except Exception as e:
        st.warning(f"اتصال به Supabase ناموفق بود: {e}")
        return None


supabase = get_supabase_client()


# ==========================================
# Theme system (light / dark / auto)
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
    hour = get_local_hour()
    return not (7 <= hour < 19)


_current_theme_choice = st.session_state.get("theme_choice", THEME_OPTIONS[0])
IS_DARK = resolve_is_dark(_current_theme_choice)


def apply_noor_theme(is_dark: bool):
    if is_dark:
        root = """
          --bg: #1B1F27;
          --surface: #171A20;
          --card: #1B1F27;
          --border: #2B3140;
          --gold: #D4AF37;
          --gold2: #B9922B;
          --text: #E7EAF2;
          --muted: #B8BED0;
          --muted2: #8D94AA;
          --shadow: 0 10px 30px rgba(0,0,0,0.35);
          --shadow2: 0 12px 34px rgba(0,0,0,0.45);
          --sidebar-bg: linear-gradient(180deg, #141721 0%, #10131a 100%);
          --sidebar-text: #E7EAF2;
          --input-bg: rgba(27,31,39,0.92);
          --input-text: #FFFFFF;
          --card-bg: linear-gradient(180deg, rgba(27,31,39,0.92), rgba(20,24,36,0.92));
          --badge-bg: rgba(212,175,55,0.14);
          --vip-card-bg: linear-gradient(180deg, rgba(32,37,50,0.75), rgba(20,24,33,0.85));
          --vip-card-shadow: 0 0 0 1px rgba(255,255,255,0.04) inset, 0 18px 45px rgba(0,0,0,0.55), 0 0 35px rgba(212,175,55,0.22);
          --btn-text: #111111;
          --divider: rgba(43,49,64,0.9);
          --listbox-bg: #FFFFFF;
          --listbox-text: #111111;
        """
    else:
        root = """
          --bg: #F5F1E8;
          --surface: #FFFFFF;
          --card: #FFFFFF;
          --border: #E0D9C8;
          --gold: #B8860B;
          --gold2: #8B6508;
          --text: #1F1F1F;
          --muted: #4A4A4A;
          --muted2: #6E6E6E;
          --shadow: 0 6px 18px rgba(120,100,50,0.10);
          --shadow2: 0 10px 26px rgba(120,100,50,0.16);
          --sidebar-bg: linear-gradient(180deg, #FAF7F0 0%, #F0EBE0 100%);
          --sidebar-text: #1F1F1F;
          --input-bg: rgba(255,255,255,0.95);
          --input-text: #1F1F1F;
          --card-bg: linear-gradient(180deg, #FFFFFF, #FAF8F2);
          --badge-bg: rgba(184,134,11,0.12);
          --vip-card-bg: linear-gradient(180deg, rgba(255,252,242,0.95), rgba(248,243,230,0.95));
          --vip-card-shadow: 0 0 0 1px rgba(0,0,0,0.02) inset, 0 10px 30px rgba(120,100,50,0.15), 0 0 35px rgba(184,134,11,0.15);
          --btn-text: #111111;
          --divider: rgba(200,190,165,0.6);
          --listbox-bg: #FFFFFF;
          --listbox-text: #111111;
        """

    st.markdown(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Vazirmatn:wght@300;400;600;700;800;900&display=swap');

        :root {{ {root} }}

        html, body, [class*="css"], .stApp {{
          direction: rtl !important;
          text-align: right !important;
          font-family: "Vazirmatn", system-ui, -apple-system, Segoe UI, Roboto, Arial, sans-serif !important;
          color: var(--text) !important;
          background: var(--bg) !important;
          font-size: 17px !important;
        }}
        .stApp {{ background: var(--bg) !important; }}
        header {{ background: var(--bg) !important; }}
        .main {{ background: var(--bg) !important; }}
        .block-container {{
          padding-top: 1.0rem !important;
          padding-bottom: 2.2rem !important;
        }}
        section[data-testid="stSidebar"] {{
          background: var(--sidebar-bg) !important;
          border-right: 1px solid var(--border);
        }}
        section[data-testid="stSidebar"] * {{
          color: var(--sidebar-text) !important;
          font-size: 15px !important;
        }}
        label {{
          color: var(--gold2) !important;
          font-weight: 900 !important;
          font-size: 15px !important;
        }}
        .stCaption, .stCaption * {{
          color: var(--muted2) !important;
          font-size: 13px !important;
        }}
        button[data-baseweb="tab"] {{
          color: var(--muted) !important;
          border-radius: 999px !important;
          background: transparent !important;
          border: 1px solid transparent !important;
          font-weight: 900 !important;
          padding: 10px 14px !important;
        }}
        button[data-baseweb="tab"][aria-selected="true"] {{
          color: #111 !important;
          background: linear-gradient(135deg, var(--gold), var(--gold2)) !important;
          border: 1px solid rgba(212,175,55,0.35) !important;
          box-shadow: 0 8px 20px rgba(212,175,55,0.18) !important;
        }}
        .stButton>button {{
          background: linear-gradient(135deg, var(--gold), var(--gold2)) !important;
          color: var(--btn-text) !important;
          border: 0 !important;
          border-radius: 16px !important;
          font-weight: 950 !important;
          padding: 0.85rem 1.1rem !important;
          font-size: 16px !important;
          box-shadow: 0 12px 28px rgba(212,175,55,0.14) !important;
          transition: transform .12s ease, box-shadow .12s ease, opacity .12s ease;
        }}
        .stButton>button:hover {{
          transform: translateY(-1px);
          box-shadow: 0 16px 34px rgba(212,175,55,0.20) !important;
          opacity: 0.98;
        }}
        .stTextInput input, .stNumberInput input, .stTextArea textarea {{
          background: var(--input-bg) !important;
          color: var(--input-text) !important;
          border: 1px solid var(--border) !important;
          border-radius: 16px !important;
          padding: 12px 14px !important;
          font-size: 16px !important;
          box-shadow: inset 0 0 0 1px rgba(255,255,255,0.02);
        }}
        .stTextInput input::placeholder, .stTextArea textarea::placeholder {{
          color: var(--muted2) !important;
          opacity: 1 !important;
        }}
        [data-baseweb="select"] > div {{
          background: var(--input-bg) !important;
          border: 1px solid var(--border) !important;
          border-radius: 16px !important;
        }}
        [data-baseweb="select"] span, [data-baseweb="select"] input {{
          color: var(--input-text) !important;
          font-size: 16px !important;
        }}
        ul[role="listbox"] {{
          background: var(--listbox-bg) !important;
          border: 1px solid var(--border) !important;
          border-radius: 16px !important;
          overflow: hidden !important;
          box-shadow: var(--shadow2) !important;
        }}
        li[role="option"] {{
          color: var(--listbox-text) !important;
          font-size: 16px !important;
          font-weight: 800 !important;
        }}
        li[role="option"]:hover {{
          background: #F2F2F2 !important;
          color: #111111 !important;
        }}
        [data-baseweb="tag"] {{
          background: var(--badge-bg) !important;
          border: 1px solid rgba(212,175,55,0.40) !important;
          color: var(--gold2) !important;
          font-weight: 950 !important;
          border-radius: 999px !important;
        }}
        .stDataFrame {{
          background: var(--card-bg) !important;
          border: 1px solid var(--border) !important;
          border-radius: 18px !important;
          padding: 8px !important;
        }}
        .noor-vip-section {{ margin-top: 18px; margin-bottom: 10px; }}
        .noor-vip-title {{
          font-size: 28px;
          font-weight: 950;
          background: linear-gradient(90deg, var(--gold), #FFE07A, var(--gold2));
          -webkit-background-clip: text;
          -webkit-text-fill-color: transparent;
          text-shadow: 0 0 12px rgba(212,175,55,0.12);
        }}
        .noor-vip-line {{
          width: 64px;
          height: 4px;
          margin-top: 7px;
          border-radius: 10px;
          background: linear-gradient(90deg, var(--gold), var(--gold2));
          box-shadow: 0 0 12px rgba(212,175,55,0.35);
        }}
        .noor-vip-wrap {{
          display:flex;
          flex-direction:column;
          align-items:center;
          justify-content:center;
          margin: 10px 0 18px 0;
        }}
        .noor-vip-card {{
          width: 210px;
          height: 210px;
          border-radius: 34px;
          padding: 18px;
          background: var(--vip-card-bg);
          border: 1px solid rgba(212,175,55,0.30);
          box-shadow: var(--vip-card-shadow);
          backdrop-filter: blur(10px);
          display:flex;
          align-items:center;
          justify-content:center;
        }}
        .noor-vip-card img {{
          width: 160px;
          height: 160px;
          border-radius: 26px;
          object-fit: cover;
          box-shadow: 0 10px 30px rgba(0,0,0,0.55);
        }}
        .noor-vip-header-title {{
          margin-top: 12px;
          font-size: 34px;
          font-weight: 950;
          background: linear-gradient(90deg, var(--gold), var(--gold2));
          -webkit-background-clip: text;
          -webkit-text-fill-color: transparent;
        }}
        .noor-vip-sub {{
          margin-top: 6px;
          color: var(--muted2);
          font-size: 15px;
          font-weight: 700;
        }}
        div[data-testid="stSlider"] {{
          direction: ltr !important;
          text-align: left !important;
          width: 100% !important;
        }}
        @media (max-width: 640px) {{
          .block-container {{ padding-left: 0.9rem !important; padding-right: 0.9rem !important; }}
          .noor-vip-card {{ width: 190px; height: 190px; }}
          .noor-vip-card img {{ width: 145px; height: 145px; }}
          .noor-vip-header-title {{ font-size: 28px; }}
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


apply_noor_theme(IS_DARK)


def show_vip_logo():
    st.markdown(
        f"""
        <div class="noor-vip-wrap">
          <div class="noor-vip-card">
            <img src="{NOOR_LOGO_URL}" alt="Noor Logo" />
          </div>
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
# Text helpers
# =========================
def normalize_text(x) -> str:
    if x is None:
        return ""
    try:
        if pd.isna(x):
            return ""
    except (TypeError, ValueError):
        pass
    s = str(x)
    s = s.replace("\u200c", "").replace("‌", "")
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
        if raw >= 1_000_000:
            return raw / 1_000_000.0
        return raw
    return None


def toman_str_from_million(x):
    if x is None or (isinstance(x, float) and pd.isna(x)):
        return ""
    try:
        return f"{int(round(float(x) * 1_000_000)):,} تومان"
    except Exception:
        return ""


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


# =========================
# DB
# =========================
@st.cache_resource
def _make_conn():
    conn = psycopg2.connect(
        DATABASE_URL,
        connect_timeout=10,
        keepalives=1,
        keepalives_idle=30,
        keepalives_interval=10,
        keepalives_count=3,
    )
    conn.autocommit = True
    return conn


def get_conn_safe():
    try:
        conn = _make_conn()
        if conn.closed:
            raise psycopg2.InterfaceError("closed connection")
        with conn.cursor() as cur:
            cur.execute("select 1;")
        return conn
    except Exception:
        try:
            _make_conn.clear()
        except Exception:
            pass
        return _make_conn()


def ensure_tables(conn):
    with conn.cursor() as cur:
        cur.execute(
            """
            create table if not exists properties (
              file_code text primary key,
              deal_type text,
              region text,
              address text,
              area_m2 numeric,
              price_million numeric,
              deposit_million numeric,
              rent_million numeric,
              property_type text,
              bedrooms integer,
              description text,
              owner_name text,
              owner_phone text,
              internal_notes text,
              updated_at timestamp
            );
            """
        )
        cur.execute(
            """
            create table if not exists applicants (
              id bigserial primary key,
              full_name text,
              phone text,
              deal_type text,
              desired_property_type text,
              region text,
              budget_min_million numeric,
              budget_max_million numeric,
              bedrooms_min integer,
              notes text,
              created_at timestamp,
              updated_at timestamp
            );
            """
        )
        cur.execute(
            """
            create table if not exists uploads (
              id bigserial primary key,
              uploaded_at timestamp,
              rows_read integer,
              rows_upserted integer
            );
            """
        )
        cur.execute(
            """
            create table if not exists property_images (
              id bigserial primary key,
              file_code text not null references properties(file_code) on delete cascade,
              image_url text not null,
              sort_order integer default 0,
              uploaded_at timestamp default now()
            );
            """
        )
        cur.execute("create index if not exists idx_images_file_code on property_images(file_code);")

        for stmt in (
            "alter table properties add column if not exists bedrooms integer;",
            "alter table properties add column if not exists deposit_million numeric;",
            "alter table properties add column if not exists rent_million numeric;",
            "alter table properties add column if not exists description text;",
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
        file_path = f"{file_code}/{ts}_{safe_filename}"
        supabase.storage.from_("property-images").upload(file_path, uploaded_file.getvalue())
        return supabase.storage.from_("property-images").get_public_url(file_path)
    except Exception as e:
        st.error(f"خطا در آپلود تصویر: {e}")
        return None


def delete_property_image(image_id: int, image_url: str):
    if supabase is not None and image_url:
        try:
            if "/public/property-images/" in image_url:
                path = image_url.split("/public/property-images/")[-1]
                if path:
                    supabase.storage.from_("property-images").remove([path])
        except Exception as e:
            st.warning(f"حذف فایل از استوریج با خطا مواجه شد: {e}")
    conn = get_conn_safe()
    with conn.cursor() as cur:
        cur.execute("delete from property_images where id=%s", (int(image_id),))


def get_property_images(file_code: str) -> pd.DataFrame:
    conn = get_conn_safe()
    return pd.read_sql_query(
        "select id, image_url, sort_order from property_images where file_code=%s order by sort_order, id",
        conn,
        params=(file_code,),
    )


def delete_property_fully(file_code: str):
    images_df = get_property_images(file_code)
    for _, row in images_df.iterrows():
        delete_property_image(int(row["id"]), row["image_url"])
    conn = get_conn_safe()
    with conn.cursor() as cur:
        cur.execute("delete from properties where file_code=%s", (file_code,))


# =========================
# Cache helpers
# =========================
@st.cache_data(ttl=180)
def fetch_filter_values(_dsn: str):
    conn = get_conn_safe()
    r1 = pd.read_sql_query(
        "select distinct trim(region) as v from properties where region is not null and trim(region)<>'' order by v",
        conn,
    )
    r2 = pd.read_sql_query(
        "select distinct trim(property_type) as v from properties where property_type is not null and trim(property_type)<>'' order by v",
        conn,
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
# Auth (admin only) + Theme toggle
# =========================
if "role" not in st.session_state:
    st.session_state.role = None

with st.sidebar:
    st.markdown("##### 🎨 ظاهر برنامه")
    st.radio(
        "تم",
        THEME_OPTIONS,
        key="theme_choice",
        label_visibility="collapsed",
    )
    if st.session_state.get("theme_choice", THEME_OPTIONS[0]) == THEME_OPTIONS[0]:
        _h = get_local_hour()
        _state_txt = "تاریک 🌙" if IS_DARK else "روشن 🌞"
        st.caption(f"منطقه: {APP_TIMEZONE} — ساعت {_h:02d}:۰۰ — حالت فعلی: {_state_txt}")

    st.divider()

    st.header("ورود مدیر")
    if st.session_state.role != "admin":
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

if st.session_state.role != "admin":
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
        if target is None:
            target = xls.sheet_names[0]
        df = pd.read_excel(file, sheet_name=target, engine="openpyxl")
    except Exception as e:
        st.error(f"خواندن فایل اکسل ناموفق بود: {e}")
        st.stop()

    def norm_col(s):
        return normalize_text(s).replace(" ", "")

    cols = list(df.columns)
    cols_norm = {c: norm_col(c) for c in cols}
    col_map = {}

    def find_col(key, predicate):
        for c in cols:
            if predicate(cols_norm[c]):
                col_map[key] = c
                return

    find_col("file_code", lambda n: ("کد" in n) and ("فایل" in n or "ملک" in n))
    if "file_code" not in col_map:
        find_col("file_code", lambda n: "کد" in n)
    find_col("deal_type", lambda n: ("نوعمعامله" in n) or ("نوع" in n and "معامله" in n))
    find_col("region", lambda n: "منطقه" in n)
    find_col("address", lambda n: ("آدرس" in n) or ("ادرس" in n))
    find_col("area_m2", lambda n: "متراژ" in n)
    find_col("property_type", lambda n: ("نوعملک" in n) or ("نوع" in n and "ملک" in n))
    find_col("bedrooms", lambda n: ("اتاقخواب" in n) or ("خواب" in n))
    find_col("description", lambda n: ("توضیحات" in n) or ("شرح" in n))
    find_col("price_total", lambda n: ("قیمتکل" in n) or (("قیمت" in n) and ("کل" in n)))
    if "price_total" not in col_map:
        price_like = [c for c in cols if "قیمت" in cols_norm[c]]
        if len(price_like) == 1:
            col_map["price_total"] = price_like[0]
    find_col("owner_name", lambda n: ("مالک" in n) and (("نام" in n) or ("اسم" in n)))
    find_col(
        "owner_phone",
        lambda n: (("تماس" in n and "مالک" in n) or ("شماره" in n and "مالک" in n) or ("موبایل" in n and "مالک" in n)),
    )
    find_col("internal_notes", lambda n: ("یادداشت" in n) or ("داخلی" in n) or ("نکته" in n))

    required = ["file_code", "deal_type", "region", "property_type", "area_m2", "price_total"]
    missing = [k for k in required if k not in col_map]
    if missing:
        st.error("ستون‌های لازم پیدا نشد: " + "، ".join(missing))
        st.stop()

    out = pd.DataFrame(
        {
            "file_code": df[col_map["file_code"]].astype(str).str.strip(),
            "deal_type": df[col_map["deal_type"]].apply(normalize_deal_type),
            "region": df[col_map["region"]].astype(str).map(normalize_text),
            "address": df[col_map["address"]].astype(str).map(normalize_text) if "address" in col_map else "",
            "area_m2": pd.to_numeric(df[col_map["area_m2"]], errors="coerce"),
            "price_million": df[col_map["price_total"]].apply(parse_price_million),
            "property_type": df[col_map["property_type"]].astype(str).map(normalize_text),
            "bedrooms": pd.to_numeric(df[col_map["bedrooms"]], errors="coerce") if "bedrooms" in col_map else None,
            "description": df[col_map["description"]].astype(str).map(normalize_text) if "description" in col_map else "",
            "owner_name": df[col_map["owner_name"]].astype(str).map(normalize_text) if "owner_name" in col_map else "",
            "owner_phone": df[col_map["owner_phone"]].astype(str).map(normalize_text) if "owner_phone" in col_map else "",
            "internal_notes": df[col_map["internal_notes"]].astype(str).map(normalize_text) if "internal_notes" in col_map else "",
            "updated_at": now_utc(),
        }
    )
    out = out[out["file_code"].notna() & (out["file_code"] != "")].copy()
    return out


def upsert_properties(conn, df: pd.DataFrame) -> int:
    rows = 0
    with conn.cursor() as cur:
        for _, r in df.iterrows():
            cur.execute(
                """
                insert into properties
                  (file_code, deal_type, region, address, area_m2, price_million, property_type, bedrooms,
                   description, owner_name, owner_phone, internal_notes, updated_at)
                values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s, now())
                on conflict (file_code) do update set
                  deal_type=excluded.deal_type,
                  region=excluded.region,
                  address=excluded.address,
                  area_m2=excluded.area_m2,
                  price_million=excluded.price_million,
                  property_type=excluded.property_type,
                  bedrooms=excluded.bedrooms,
                  description=excluded.description,
                  owner_name=excluded.owner_name,
                  owner_phone=excluded.owner_phone,
                  internal_notes=excluded.internal_notes,
                  updated_at=excluded.updated_at
                """,
                (
                    normalize_text(r["file_code"]),
                    normalize_deal_type(r["deal_type"]),
                    normalize_text(r["region"]),
                    normalize_text(r["address"]),
                    None if pd.isna(r["area_m2"]) else float(r["area_m2"]),
                    None
                    if r["price_million"] is None
                    or (isinstance(r["price_million"], float) and pd.isna(r["price_million"]))
                    else float(r["price_million"]),
                    normalize_text(r["property_type"]),
                    None
                    if r.get("bedrooms") is None
                    or (isinstance(r.get("bedrooms"), float) and pd.isna(r.get("bedrooms")))
                    else int(float(r.get("bedrooms"))),
                    normalize_text(r.get("description", "")),
                    normalize_text(r.get("owner_name", "")),
                    normalize_text(r.get("owner_phone", "")),
                    normalize_text(r.get("internal_notes", "")),
                ),
            )
            rows += 1
    return rows


# =========================
# Admin UI — Files table (editable + bulk delete)
# =========================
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


def _is_blank(v):
    if v is None:
        return True
    try:
        if pd.isna(v):
            return True
    except (TypeError, ValueError):
        pass
    if isinstance(v, str) and not v.strip():
        return True
    return False


def _render_files_table(deal_filter, prefix: str):
    regions, ptypes = fetch_filter_values(DATABASE_URL)

    c1, c2, c3 = st.columns([1.3, 1, 0.8])
    with c1:
        q = st.text_input(
            "جستجو",
            placeholder="کد فایل / منطقه / نوع ملک ...",
            key=f"{prefix}_q",
        )
    with c2:
        if deal_filter is None:
            deal = st.selectbox(
                "نوع معامله",
                ["همه", "خرید و فروش", "رهن و اجاره"],
                key=f"{prefix}_deal",
            )
        else:
            st.text_input(
                "نوع معامله",
                value=deal_filter,
                disabled=True,
                key=f"{prefix}_deal_ro",
            )
            deal = deal_filter
    with c3:
        page_size = st.selectbox(
            "تعداد در صفحه", [20, 50, 100, 200], index=1, key=f"{prefix}_ps"
        )

    r1, r2 = st.columns([1, 1])
    with r1:
        sel_regions = st.multiselect(
            "فیلتر منطقه", options=regions, default=[], key=f"{prefix}_ms_region"
        )
    with r2:
        sel_ptypes = st.multiselect(
            "فیلتر نوع ملک", options=ptypes, default=[], key=f"{prefix}_ms_ptype"
        )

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

    count_df = pd.read_sql_query(
        f"select count(*) as c from properties where {where_sql}",
        conn,
        params=tuple(params),
    )
    total = int(count_df.iloc[0]["c"])
    if total == 0:
        st.info("فایلی پیدا نشد.")
        return

    total_pages = max(1, (total + page_size - 1) // page_size)
    pc1, pc2 = st.columns([1, 3])
    with pc1:
        page = st.number_input(
            "صفحه",
            min_value=1,
            max_value=total_pages,
            value=1,
            step=1,
            key=f"{prefix}_page",
        )
    with pc2:
        st.caption(f"مجموع {total} فایل — صفحه {page} از {total_pages}")

    offset = (page - 1) * page_size

    base = pd.read_sql_query(
        f"""
        select file_code, deal_type, property_type, region, area_m2, bedrooms,
               price_million, deposit_million, rent_million,
               owner_name, owner_phone, description
        from properties
        where {where_sql}
        order by updated_at desc nulls last
        limit %s offset %s
        """,
        conn,
        params=tuple(params + [int(page_size), int(offset)]),
    )

    if base.empty:
        st.info("در این صفحه فایلی نیست.")
        return

    display = pd.DataFrame(
        {
            "انتخاب": [False] * len(base),
            "کد فایل": base["file_code"].fillna("").astype(str),
            "نوع معامله": base["deal_type"].fillna("خرید و فروش").astype(str),
            "نوع ملک": base["property_type"].fillna("").astype(str),
            "منطقه": base["region"].fillna("").astype(str),
            "متراژ": pd.to_numeric(base["area_m2"], errors="coerce"),
            "خواب": pd.to_numeric(base["bedrooms"], errors="coerce"),
            "قیمت (میلیون)": pd.to_numeric(base["price_million"], errors="coerce"),
            "رهن (میلیون)": pd.to_numeric(base["deposit_million"], errors="coerce"),
            "اجاره (میلیون)": pd.to_numeric(base["rent_million"], errors="coerce"),
            "مالک": base["owner_name"].fillna("").astype(str),
            "شماره مالک": base["owner_phone"].fillna("").astype(str),
            "توضیحات": base["description"].fillna("").astype(str),
        }
    )

    ver_key = f"{prefix}_editor_ver"
    if ver_key not in st.session_state:
        st.session_state[ver_key] = 0

    editor_key = f"{prefix}_editor_{page}_{st.session_state[ver_key]}"

    edited = st.data_editor(
        display,
        hide_index=True,
        use_container_width=True,
        key=editor_key,
        num_rows="fixed",
        column_config={
            "انتخاب": st.column_config.CheckboxColumn(
                "انتخاب", width="small", help="برای حذف گروهی، تیک بزنید"
            ),
            "کد فایل": st.column_config.TextColumn(
                "کد فایل", disabled=True, width="small"
            ),
            "نوع معامله": st.column_config.SelectboxColumn(
                "نوع معامله",
                options=["خرید و فروش", "رهن و اجاره"],
                required=True,
                width="small",
            ),
            "نوع ملک": st.column_config.TextColumn("نوع ملک", width="small"),
            "منطقه": st.column_config.TextColumn("منطقه", width="small"),
            "متراژ": st.column_config.NumberColumn(
                "متراژ", min_value=0.0, step=1.0, format="%.0f"
            ),
            "خواب": st.column_config.NumberColumn(
                "خواب", min_value=0, step=1, format="%.0f"
            ),
            "قیمت (میلیون)": st.column_config.NumberColumn(
                "قیمت (میلیون)", min_value=0.0, step=50.0, format="%.0f"
            ),
            "رهن (میلیون)": st.column_config.NumberColumn(
                "رهن (میلیون)", min_value=0.0, step=50.0, format="%.0f"
            ),
            "اجاره (میلیون)": st.column_config.NumberColumn(
                "اجاره (میلیون)", min_value=0.0, step=1.0, format="%.0f"
            ),
            "مالک": st.column_config.TextColumn("مالک"),
            "شماره مالک": st.column_config.TextColumn("شماره مالک"),
            "توضیحات": st.column_config.TextColumn("توضیحات", width="large"),
        },
    )

    # ---------- تشخیص تغییرات ----------
    original = display.drop(columns=["انتخاب"]).reset_index(drop=True)
    current = edited.drop(columns=["انتخاب"]).reset_index(drop=True)

    changed_idx = []
    for i in range(len(current)):
        for col in current.columns:
            ov = original.at[i, col]
            nv = current.at[i, col]
            o_blank = _is_blank(ov)
            n_blank = _is_blank(nv)
            if o_blank and n_blank:
                continue
            if o_blank != n_blank:
                changed_idx.append(i)
                break
            # عددی
            try:
                of = float(ov) if not isinstance(ov, str) else None
                nf = float(nv) if not isinstance(nv, str) else None
            except Exception:
                of = nf = None
            if of is not None and nf is not None:
                if abs(of - nf) > 1e-6:
                    changed_idx.append(i)
                    break
                continue
            if str(ov).strip() != str(nv).strip():
                changed_idx.append(i)
                break

    # ---------- ذخیره تغییرات ----------
    if changed_idx:
        st.info(f"✏️ {len(changed_idx)} ردیف تغییر کرده است.")

        if st.button(
            "💾 ذخیره تغییرات",
            key=f"{prefix}_save_btn_{page}",
            type="primary",
        ):
            updated = 0
            with conn.cursor() as cur:
                for i in changed_idx:
                    row = current.iloc[i]
                    fc = str(row["کد فایل"]).strip()
                    if not fc:
                        continue
                    try:
                        cur.execute(
                            """
                            update properties set
                              deal_type=%s, property_type=%s, region=%s,
                              area_m2=%s, bedrooms=%s,
                              price_million=%s, deposit_million=%s, rent_million=%s,
                              owner_name=%s, owner_phone=%s, description=%s,
                              updated_at=now()
                            where file_code=%s
                            """,
                            (
                                normalize_deal_type(row["نوع معامله"]),
                                normalize_text(row["نوع ملک"]),
                                normalize_text(row["منطقه"]),
                                _to_num(row["متراژ"]),
                                _to_int(row["خواب"]),
                                _to_num(row["قیمت (میلیون)"]),
                                _to_num(row["رهن (میلیون)"]),
                                _to_num(row["اجاره (میلیون)"]),
                                normalize_text(row["مالک"]),
                                normalize_text(row["شماره مالک"]),
                                normalize_text(row["توضیحات"]),
                                fc,
                            ),
                        )
                        updated += 1
                    except Exception as e:
                        st.error(f"خطا در ذخیره {fc}: {e}")
            if updated:
                clear_caches()
                st.session_state[ver_key] += 1
                st.success(f"{updated} فایل بروزرسانی شد.")
                st.rerun()

    # ---------- حذف گروهی ----------
    selected = edited[edited["انتخاب"] == True]
    n_selected = len(selected)

    pending_key = f"{prefix}_pending_del"
    if n_selected == 0 and st.session_state.get(pending_key):
        st.session_state[pending_key] = None

    if n_selected > 0:
        st.warning(f"⚠️ {n_selected} فایل انتخاب شده است.")
        pending = st.session_state.get(pending_key)

        if not pending:
            if st.button(
                f"🗑 حذف {n_selected} فایل انتخاب‌شده",
                key=f"{prefix}_del_btn_{page}",
                type="secondary",
            ):
                st.session_state[pending_key] = (
                    selected["کد فایل"].astype(str).tolist()
                )
                st.rerun()
        else:
            st.error(
                f"**آیا از حذف {len(pending)} فایل مطمئنید؟** "
                "این عملیات غیرقابل بازگشت است و تصاویر آن‌ها نیز از Supabase پاک می‌شود."
            )
            st.code("، ".join(pending))

            cc1, cc2 = st.columns(2)
            if cc1.button(
                "✅ بله، حذف شود",
                key=f"{prefix}_confirm_del_{page}",
                type="primary",
            ):
                deleted = 0
                for fc in pending:
                    try:
                        delete_property_fully(fc)
                        deleted += 1
                    except Exception as e:
                        st.error(f"خطا در حذف {fc}: {e}")
                clear_caches()
                st.session_state[pending_key] = None
                st.session_state[ver_key] += 1
                st.success(f"{deleted} فایل حذف شد.")
                st.rerun()

            if cc2.button("❌ انصراف", key=f"{prefix}_cancel_del_{page}"):
                st.session_state[pending_key] = None
                st.rerun()


def admin_files_list_tab():
    vip_title("لیست فایل‌ها")
    st.caption(
        "📝 جداول قابل ویرایش هستند — هر فیلدی را تغییر دهید و روی «ذخیره تغییرات» بزنید. "
        "برای حذف، ردیف‌ها را تیک بزنید و دکمهٔ حذف گروهی را بزنید."
    )

    tab_sale, tab_rent, tab_all = st.tabs(
        ["🏠 خرید و فروش", "🔑 رهن و اجاره", "📋 همه فایل‌ها"]
    )
    with tab_sale:
        _render_files_table(deal_filter="خرید و فروش", prefix="sale")
    with tab_rent:
        _render_files_table(deal_filter="رهن و اجاره", prefix="rent")
    with tab_all:
        _render_files_table(deal_filter=None, prefix="all")


# =========================
# Admin UI — Add/Edit property
# =========================
def admin_add_edit_property_tab():
    vip_title("ثبت / ویرایش فایل")
    code_lookup = st.text_input(
        "برای ویرایش/بررسی، کد فایل را وارد کن", key="prop_lookup"
    ).strip()

    existing = None
    if code_lookup:
        ex = pd.read_sql_query("select * from properties where file_code=%s", conn, params=(code_lookup,))
        if not ex.empty:
            existing = ex.iloc[0].to_dict()
            st.info("این کد فایل وجود دارد. با ذخیره، اطلاعات **آپدیت** می‌شود.")
        else:
            st.success("این کد فایل جدید است.")

    def exv(k, default=""):
        if not existing:
            return default
        v = existing.get(k)
        if v is None or (isinstance(v, float) and pd.isna(v)):
            return default
        return v

    with st.form("prop_form"):
        file_code = st.text_input("کد فایل *", value=str(code_lookup or ""), key="prop_code")
        deal_type = st.selectbox(
            "نوع معامله",
            ["خرید و فروش", "رهن و اجاره"],
            index=0 if normalize_deal_type(exv("deal_type", "خرید و فروش")) == "خرید و فروش" else 1,
            key="prop_deal",
        )
        property_type = st.text_input("نوع ملک", value=str(exv("property_type", "")), key="prop_ptype")
        region = st.text_input("منطقه", value=str(exv("region", "")), key="prop_region")
        address = st.text_input("آدرس (اختیاری)", value=str(exv("address", "")), key="prop_addr")

        c1, c2, c3 = st.columns(3)
        with c1:
            area_m2 = st.number_input(
                "متراژ", min_value=0.0, value=float(exv("area_m2", 0.0) or 0.0), step=1.0, key="prop_area"
            )
        with c2:
            bedrooms = st.number_input(
                "تعداد خواب (اگر ندارد 0)",
                min_value=0,
                value=int(exv("bedrooms", 0) or 0),
                step=1,
                key="prop_bed",
            )
        with c3:
            price_million = st.number_input(
                "قیمت کل (میلیون) — ۵ میلیارد = ۵۰۰۰",
                min_value=0.0,
                value=float(exv("price_million", 0.0) or 0.0),
                step=50.0,
                key="prop_price",
            )

        st.markdown("**مبالغ رهن و اجاره (فقط برای فایل‌های رهن و اجاره):**")
        c1, c2 = st.columns(2)
        with c1:
            deposit_million = st.number_input(
                "رهن / ودیعه (میلیون)",
                min_value=0.0,
                value=float(exv("deposit_million", 0.0) or 0.0),
                step=50.0,
                key="prop_deposit",
            )
        with c2:
            rent_million = st.number_input(
                "اجاره ماهانه (میلیون)",
                min_value=0.0,
                value=float(exv("rent_million", 0.0) or 0.0),
                step=1.0,
                key="prop_rent",
            )

        description = st.text_area("توضیحات", value=str(exv("description", "")), key="prop_desc")
        owner_name = st.text_input("نام مالک", value=str(exv("owner_name", "")), key="prop_owner")
        owner_phone = st.text_input("شماره مالک", value=str(exv("owner_phone", "")), key="prop_owner_phone")
        internal_notes = st.text_area(
            "یادداشت داخلی", value=str(exv("internal_notes", "")), key="prop_notes"
        )

        colA, colB, _ = st.columns([1, 1, 2])
        save_btn = colA.form_submit_button("💾 ذخیره")
        del_btn = colB.form_submit_button("🗑 حذف فایل")

    if save_btn:
        if not file_code.strip():
            st.error("کد فایل الزامی است.")
            return
        with conn.cursor() as cur:
            cur.execute(
                """
                insert into properties
                  (file_code, deal_type, region, address, area_m2,
                   price_million, deposit_million, rent_million,
                   property_type, bedrooms, description, owner_name, owner_phone,
                   internal_notes, updated_at)
                values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s, now())
                on conflict (file_code) do update set
                  deal_type=excluded.deal_type,
                  region=excluded.region,
                  address=excluded.address,
                  area_m2=excluded.area_m2,
                  price_million=excluded.price_million,
                  deposit_million=excluded.deposit_million,
                  rent_million=excluded.rent_million,
                  property_type=excluded.property_type,
                  bedrooms=excluded.bedrooms,
                  description=excluded.description,
                  owner_name=excluded.owner_name,
                  owner_phone=excluded.owner_phone,
                  internal_notes=excluded.internal_notes,
                  updated_at=excluded.updated_at
                """,
                (
                    normalize_text(file_code),
                    normalize_deal_type(deal_type),
                    normalize_text(region),
                    normalize_text(address),
                    float(area_m2) if area_m2 else None,
                    float(price_million) if price_million else None,
                    float(deposit_million) if deposit_million else None,
                    float(rent_million) if rent_million else None,
                    normalize_text(property_type),
                    int(bedrooms) if bedrooms else 0,
                    normalize_text(description),
                    normalize_text(owner_name),
                    normalize_text(owner_phone),
                    normalize_text(internal_notes),
                ),
            )
        clear_caches()
        st.success("فایل ذخیره شد.")
        st.rerun()

    if del_btn:
        if not file_code.strip():
            st.error("برای حذف، کد فایل را وارد کن.")
            return
        delete_property_fully(file_code.strip())
        clear_caches()
        st.success("فایل و تمام تصاویر آن حذف شد.")
        st.rerun()


# =========================
# Admin UI — Images
# =========================
def admin_manage_images_tab():
    vip_title("مدیریت تصاویر فایل‌ها")
    st.caption("در این بخش می‌توانید برای هر فایل، تصاویر را آپلود یا حذف کنید.")

    files_df = pd.read_sql_query(
        "select file_code, property_type, region from properties order by file_code", conn
    )
    if files_df.empty:
        st.info("هیچ فایلی در دیتابیس وجود ندارد. ابتدا فایل‌ها را وارد کنید.")
        return

    file_code = st.selectbox(
        "انتخاب کد فایل",
        options=files_df["file_code"].tolist(),
        format_func=lambda x: f"{x} — {files_df.loc[files_df['file_code']==x, 'property_type'].iloc[0] or '—'} — {files_df.loc[files_df['file_code']==x, 'region'].iloc[0] or '—'}",
        key="img_file_code",
    )

    images_df = get_property_images(file_code)
    st.subheader("تصاویر موجود")
    if not images_df.empty:
        cols = st.columns(min(3, len(images_df)))
        for idx, row in images_df.iterrows():
            with cols[idx % len(cols)]:
                st.image(row["image_url"], use_container_width=True)
                if st.button(f"🗑 حذف تصویر {idx+1}", key=f"del_img_{row['id']}"):
                    delete_property_image(int(row["id"]), row["image_url"])
                    st.rerun()
    else:
        st.info("هیچ تصویری برای این فایل ثبت نشده است.")

    st.subheader("آپلود تصاویر جدید")
    uploaded_files = st.file_uploader(
        "انتخاب تصاویر (JPEG, PNG)",
        type=["jpg", "jpeg", "png"],
        accept_multiple_files=True,
        key="img_uploader_admin",
    )
    if uploaded_files and st.button("📤 آپلود تصاویر", key="upload_images_btn_admin"):
        if supabase is None:
            st.error("سرویس Supabase در دسترس نیست.")
        else:
            start_order = int(images_df["sort_order"].max()) + 1 if not images_df.empty else 0
            count_ok = 0
            for i, uf in enumerate(uploaded_files):
                url = upload_property_image(file_code, uf)
                if url:
                    with conn.cursor() as cur:
                        cur.execute(
                            "insert into property_images (file_code, image_url, sort_order) values (%s,%s,%s)",
                            (file_code, url, start_order + i),
                        )
                    count_ok += 1
            if count_ok:
                st.success(f"{count_ok} تصویر آپلود و ثبت شد.")
                st.rerun()
            else:
                st.warning("هیچ تصویری آپلود نشد.")


# =========================
# Admin UI — Excel upload
# =========================
def admin_upload_tab():
    vip_title("آپلود / بروزرسانی اکسل")
    st.caption("قیمت‌ها بر حسب میلیون است: ۵ میلیارد = ۵۰۰۰")
    up = st.file_uploader("آپلود Excel", type=["xlsx"], key="adm_upload_excel")
    if up is None:
        return
    df = load_excel(up)
    st.write("پیش‌نمایش:", df.head(30))
    if st.button("بروزرسانی دیتابیس", key="adm_do_upsert"):
        n = upsert_properties(conn, df)
        with conn.cursor() as cur:
            cur.execute(
                "insert into uploads(uploaded_at, rows_read, rows_upserted) values (%s,%s,%s)",
                (now_utc(), int(len(df)), int(n)),
            )
        clear_caches()
        st.success(f"انجام شد. {n} ردیف درج/آپدیت شد.")
        st.rerun()


# =========================
# Admin UI — Applicants
# =========================
def applicants_match_query(app_row: dict) -> pd.DataFrame:
    where = ["1=1"]
    params = []
    deal = normalize_text(app_row.get("deal_type"))
    if deal:
        where.append("lower(trim(deal_type)) = lower(trim(%s))")
        params.append(deal)
    region = normalize_text(app_row.get("region"))
    if region:
        where.append("lower(trim(region)) = lower(trim(%s))")
        params.append(region)
    ptype = normalize_text(app_row.get("desired_property_type"))
    if ptype:
        where.append("lower(trim(property_type)) = lower(trim(%s))")
        params.append(ptype)
    bmin = app_row.get("budget_min_million")
    bmax = app_row.get("budget_max_million")
    if bmin is not None and not (isinstance(bmin, float) and pd.isna(bmin)):
        where.append("price_million is not null and price_million >= %s")
        params.append(float(bmin))
    if bmax is not None and not (isinstance(bmax, float) and pd.isna(bmax)):
        where.append("price_million is not null and price_million <= %s")
        params.append(float(bmax))
    bedmin = app_row.get("bedrooms_min")
    if bedmin is not None and not (isinstance(bedmin, float) and pd.isna(bedmin)):
        where.append("(bedrooms is null OR bedrooms >= %s)")
        params.append(int(bedmin))

    q = f"""
    select file_code, deal_type, region, property_type, bedrooms, area_m2,
           price_million, deposit_million, rent_million, description, updated_at
    from properties
    where {" and ".join(where)}
    order by updated_at desc nulls last
    limit 80
    """
    return pd.read_sql_query(q, conn, params=tuple(params))


def applicants_tab():
    vip_title("متقاضیان")
    st.caption("ثبت متقاضی + لیست + مچ کردن با فایل‌ها")

    with st.expander("➕ ثبت متقاضی جدید", expanded=False):
        with st.form("app_form"):
            full_name = st.text_input("نام و نام خانوادگی", key="app_name")
            phone = st.text_input("شماره تماس", key="app_phone")
            deal_type = st.selectbox("نوع معامله", ["خرید و فروش", "رهن و اجاره"], key="app_deal")
            desired_property_type = st.text_input("نوع ملک مدنظر (اختیاری)", key="app_ptype")
            region = st.text_input("منطقه مدنظر (اختیاری)", key="app_region")
            c1, c2, c3 = st.columns(3)
            with c1:
                budget_min = st.number_input("حداقل بودجه (میلیون)", min_value=0.0, value=0.0, step=50.0, key="app_bmin")
            with c2:
                budget_max = st.number_input("حداکثر بودجه (میلیون)", min_value=0.0, value=5000.0, step=50.0, key="app_bmax")
            with c3:
                bedrooms_min = st.number_input("حداقل خواب (اختیاری)", min_value=0, value=0, step=1, key="app_bedmin")
            notes = st.text_area("توضیحات/نیازها", key="app_notes")
            save_app = st.form_submit_button("ثبت متقاضی")
        if save_app:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    insert into applicants(full_name, phone, deal_type, desired_property_type, region,
                                           budget_min_million, budget_max_million, bedrooms_min,
                                           notes, created_at, updated_at)
                    values (%s,%s,%s,%s,%s,%s,%s,%s,%s, now(), now())
                    """,
                    (
                        normalize_text(full_name),
                        normalize_text(phone),
                        normalize_deal_type(deal_type),
                        normalize_text(desired_property_type),
                        normalize_text(region),
                        float(budget_min) if budget_min else 0.0,
                        float(budget_max) if budget_max else None,
                        int(bedrooms_min) if bedrooms_min else 0,
                        normalize_text(notes),
                    ),
                )
            st.success("متقاضی ثبت شد.")
            st.rerun()

    apps = pd.read_sql_query(
        "select id, full_name, phone, deal_type, desired_property_type, region, "
        "budget_min_million, budget_max_million, bedrooms_min, notes, created_at "
        "from applicants order by created_at desc limit 200",
        conn,
    )
    if apps.empty:
        st.info("هنوز متقاضی ثبت نشده است.")
        return

    st.dataframe(
        apps.rename(
            columns={
                "id": "ID",
                "full_name": "نام",
                "phone": "شماره",
                "deal_type": "نوع معامله",
                "desired_property_type": "نوع ملک",
                "region": "منطقه",
                "budget_min_million": "حداقل بودجه (میلیون)",
                "budget_max_million": "حداکثر بودجه (میلیون)",
                "bedrooms_min": "حداقل خواب",
                "notes": "توضیحات",
                "created_at": "تاریخ ثبت",
            }
        ),
        use_container_width=True,
        hide_index=True,
    )

    st.divider()
    vip_title("حذف متقاضی")
    delete_id = st.selectbox(
        "انتخاب متقاضی برای حذف",
        apps["id"].tolist(),
        format_func=lambda x: f"{int(x)} — {apps.loc[apps['id']==x, 'full_name'].iloc[0]}",
        key="delete_applicant_select",
    )
    if st.button("حذف متقاضی", key="delete_applicant_btn"):
        name = apps.loc[apps["id"] == delete_id, "full_name"].iloc[0]
        st.warning(f"آیا از حذف «{name}» مطمئن هستید؟")
        col1, col2 = st.columns(2)
        if col1.button("بله، حذف شود", key="confirm_delete_yes"):
            with conn.cursor() as cur:
                cur.execute("delete from applicants where id=%s", (int(delete_id),))
            st.success("متقاضی حذف شد.")
            st.rerun()
        if col2.button("انصراف", key="confirm_delete_no"):
            st.rerun()

    st.divider()
    vip_title("مچ کردن متقاضی با فایل‌ها")
    sel_id = st.selectbox(
        "انتخاب متقاضی برای مچ",
        options=apps["id"].tolist(),
        format_func=lambda x: f"{int(x)} — {apps.loc[apps['id']==x, 'full_name'].iloc[0]}",
        key="app_sel_id",
    )
    app_row = apps[apps["id"] == sel_id].iloc[0].to_dict()
    matches = applicants_match_query(app_row)
    if matches.empty:
        st.warning("فایل مطابق پیدا نشد.")
        return

    matches = matches.copy()
    matches["خواب"] = matches.apply(lambda r: bedrooms_display(r.to_dict()), axis=1)
    matches["قیمت"] = matches["price_million"].apply(billion_str_from_million)
    matches["رهن"] = matches["deposit_million"].apply(billion_str_from_million)
    matches["اجاره"] = matches["rent_million"].apply(
        lambda x: f"{float(x):.0f} میلیون"
        if x is not None and not (isinstance(x, float) and pd.isna(x))
        else ""
    )
    matches = matches.rename(
        columns={
            "file_code": "کد فایل",
            "deal_type": "نوع معامله",
            "region": "منطقه",
            "property_type": "نوع ملک",
            "area_m2": "متراژ",
            "description": "توضیحات",
            "updated_at": "آپدیت",
        }
    )
    cols = ["کد فایل", "نوع معامله", "نوع ملک", "منطقه", "متراژ", "خواب",
            "قیمت", "رهن", "اجاره", "توضیحات", "آپدیت"]
    cols = [c for c in cols if c in matches.columns]
    st.dataframe(matches[cols], use_container_width=True, hide_index=True)


# =========================
# Main Tabs
# =========================
t1, t2, t3, t4, t5, t6 = st.tabs(
    [
        "لیست فایل‌ها",
        "آپلود/آپدیت اکسل",
        "ثبت/ویرایش فایل",
        "مدیریت تصاویر",
        "متقاضیان",
        "راهنما",
    ]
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
    st.write("فیلدهای رهن و اجاره فقط برای فایل‌های نوع «رهن و اجاره» کاربرد دارند.")
    st.write("هنگام حذف فایل، تصاویر آن نیز از Supabase Storage پاک می‌شوند.")
    st.write(
        "در تب «لیست فایل‌ها»، سه زیرتب وجود دارد: **خرید و فروش**، **رهن و اجاره** و **همه فایل‌ها**. "
        "هر جدول قابل ویرایش است — سلول‌ها را مستقیم تغییر دهید و «ذخیره تغییرات» بزنید."
    )
    st.write(
        "برای حذف گروهی، ردیف‌های موردنظر را در ستون «انتخاب» تیک بزنید و دکمهٔ حذف را بزنید. "
        "برای امنیت، دو مرحله تایید می‌گیرد."
    )
    st.write(
        "در نوار کناری می‌توانید تم را بین روشن / تاریک / خودکار تغییر دهید."
    )
    st.caption(
        f"حالت خودکار: روشن از ۷ صبح تا ۷ شب به وقت {APP_TIMEZONE} — "
        "برای تغییر منطقه زمانی، متغیر APP_TIMEZONE را تنظیم کنید."
    )
