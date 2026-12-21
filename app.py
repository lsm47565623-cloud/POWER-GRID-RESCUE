import time
import requests
import pandas as pd
import streamlit as st
import folium

from folium.plugins import MarkerCluster
from geopy.geocoders import Nominatim
from streamlit_folium import st_folium


# =========================================================
# 1. 기본 설정 및 전력망 야경 테마
# =========================================================
st.set_page_config(
    page_title="POWER GRID RESCUE",
    page_icon="⚡",
    layout="wide"
)

st.markdown("""
<style>
    :root { color-scheme: dark; }
    .stApp {
        background:
            radial-gradient(circle at 18% 12%, rgba(56, 189, 248, 0.16), transparent 34%),
            radial-gradient(circle at 86% 18%, rgba(245, 158, 11, 0.16), transparent 32%),
            linear-gradient(rgba(56, 189, 248, 0.045) 1px, transparent 1px),
            linear-gradient(90deg, rgba(56, 189, 248, 0.045) 1px, transparent 1px),
            linear-gradient(155deg, #070B12 0%, #0C1422 52%, #111827 100%);
        background-size: auto, auto, 44px 44px, 44px 44px, auto;
        color: #F4EDE4;
    }
    [data-testid="stHeader"] { background: rgba(7, 11, 18, 0.86); }

    /* 입력·버튼 조작으로 Streamlit이 다시 실행될 때 화면 전체가
       일시적으로 흐려지는 현상을 최소화 */
    html, body, .stApp,
    [data-testid="stAppViewContainer"],
    [data-testid="stAppViewBlockContainer"],
    [data-testid="stMain"],
    [data-testid="stMainBlockContainer"] {
        opacity: 1 !important;
        filter: none !important;
    }
    .stApp[data-test-script-state="running"],
    .stApp[data-test-script-state="running"] [data-testid="stAppViewContainer"],
    .stApp[data-test-script-state="running"] [data-testid="stAppViewBlockContainer"],
    .stApp[data-test-script-state="running"] [data-testid="stMain"],
    .stApp[data-test-script-state="running"] [data-testid="stMainBlockContainer"] {
        opacity: 1 !important;
        filter: none !important;
    }
    [data-testid="stAppViewContainer"]::before,
    [data-testid="stAppViewContainer"]::after,
    [data-testid="stMain"]::before,
    [data-testid="stMain"]::after {
        opacity: 1 !important;
        filter: none !important;
    }

    h1, h2, h4, p, label, .stMarkdown, .stCaption { color: #F4EDE4; }
    h3, [data-testid="stHeading"] h3 {
        font-size: 21px !important;
        font-weight: 700 !important;
        color: #E2E8F0 !important;
        letter-spacing: 0.2px;
    }

    .hero-banner {
        position: relative;
        overflow: hidden;
        border-radius: 18px;
        border: 1px solid rgba(56, 189, 248, 0.34);
        background: linear-gradient(125deg, rgba(8, 15, 28, 0.96), rgba(15, 26, 46, 0.92));
        padding: 28px 32px;
        margin-bottom: 18px;
        box-shadow: 0 18px 46px rgba(0, 0, 0, 0.52), inset 0 0 36px rgba(56, 189, 248, 0.08);
    }
    .hero-grid-svg {
        position: absolute;
        inset: 0;
        width: 100%;
        height: 100%;
        opacity: 0.42;
        pointer-events: none;
    }
    .hero-content {
        position: relative;
        z-index: 1;
    }
    .hero-kicker {
        display: inline-block;
        font-size: 12px;
        font-weight: 700;
        letter-spacing: 2px;
        text-transform: uppercase;
        color: #7DD3FC;
        background: rgba(14, 165, 233, 0.14);
        border: 1px solid rgba(125, 211, 252, 0.35);
        padding: 4px 10px;
        border-radius: 999px;
        margin-bottom: 10px;
    }
    .main-title {
        font-size: 52px;
        line-height: 1.08;
        font-weight: 900;
        letter-spacing: 1.5px;
        background: linear-gradient(90deg, #FFFFFF 0%, #7DD3FC 45%, #FFB36B 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        text-shadow: 0 0 28px rgba(56, 189, 248, 0.25);
        margin: 0;
    }
    .sub-title {
        color: #CBD5E1;
        font-size: 16px;
        margin-top: 10px;
        max-width: 780px;
    }
    .section-note {
        color: #E2E8F0;
        background: rgba(15, 23, 42, 0.78);
        border-left: 3px solid #38BDF8;
        padding: 10px 14px;
        border-radius: 8px;
        margin: 8px 0 14px 0;
    }

    [data-testid="stMetric"] {
        background: linear-gradient(145deg, rgba(17, 29, 48, 0.94), rgba(11, 19, 33, 0.94));
        border: 1px solid rgba(56, 189, 248, 0.28);
        border-radius: 14px;
        padding: 16px;
    }
    [data-testid="stMetricLabel"] { color: #94A3B8 !important; }
    [data-testid="stMetricValue"] { color: #FFB36B !important; }
    [data-testid="stMetricDelta"] { color: #7DD3FC !important; }

    div.stButton > button[kind="primary"] {
        background: linear-gradient(90deg, #0284C7 0%, #38BDF8 48%, #F59E0B 100%);
        color: #070B12;
        border: none;
        font-weight: 850;
        letter-spacing: 0.3px;
    }
    div.stButton > button {
        border-radius: 10px;
        background-color: #132033;
        color: #F4EDE4;
        border: 1px solid rgba(125, 211, 252, 0.32);
    }
    div.stButton > button:hover {
        border-color: #FFB36B;
        color: #FFB36B;
    }

    /* 탭 가독성 개선 */
    button[data-baseweb="tab"] {
        color: #94A3B8 !important;
        font-weight: 700;
        padding: 10px 16px;
    }
    button[data-baseweb="tab"][aria-selected="true"] {
        color: #7DD3FC !important;
        border-bottom-color: #38BDF8 !important;
    }

    /* 입력창·셀렉트박스·드롭다운 글자 대비 확보 */
    div[data-baseweb="input"] > div,
    div[data-baseweb="select"] > div {
        background-color: #121D2E !important;
        border-color: rgba(125, 211, 252, 0.35) !important;
        color: #F4EDE4 !important;
    }
    div[data-baseweb="select"] span,
    div[data-baseweb="select"] input,
    div[data-baseweb="input"] input {
        color: #F4EDE4 !important;
        -webkit-text-fill-color: #F4EDE4 !important;
    }
    div[data-baseweb="input"] input::placeholder {
        color: #7C8FA6 !important;
        -webkit-text-fill-color: #7C8FA6 !important;
        opacity: 1 !important;
    }
    ul[data-testid="stSelectboxVirtualDropdown"],
    div[data-baseweb="popover"] li {
        background-color: #121D2E !important;
        color: #F4EDE4 !important;
    }

    /* 데이터프레임·에디터·Expander 어두운 배경 통일 */
    [data-testid="stDataFrame"],
    [data-testid="stTable"],
    [data-testid="stDataFrame"] > div,
    [data-testid="stDataFrame"] iframe {
        background: #101A2A !important;
        color: #F4EDE4 !important;
        border-radius: 10px;
    }
    [data-testid="stExpander"] {
        background-color: #101A2A !important;
        border: 1px solid rgba(125, 211, 252, 0.25) !important;
        border-radius: 10px;
    }
    [data-testid="stExpander"] summary,
    [data-testid="stExpander"] summary span,
    [data-testid="stExpander"] p,
    [data-testid="stExpander"] li {
        color: #F4EDE4 !important;
    }

    hr { border-color: rgba(125, 211, 252, 0.2); }

    /* Alert(성공/안내/경고/오류) 다크 테마 통일 */
    [data-testid="stAlert"] {
        border-radius: 10px;
        background-color: #122136 !important;
        border: 1px solid rgba(56, 189, 248, 0.35) !important;
        border-left: 4px solid #FFB36B !important;
        color: #F4EDE4 !important;
    }
    [data-testid="stAlert"] *,
    [data-testid="stAlert"] p,
    [data-testid="stAlert"] span,
    [data-testid="stAlert"] div,
    [data-testid="stAlert"] a {
        color: #F4EDE4 !important;
        -webkit-text-fill-color: #F4EDE4 !important;
        opacity: 1 !important;
    }

    [data-testid="stCode"], [data-testid="stCode"] pre,
    [data-testid="stCode"] code {
        background-color: #101A2A !important; color: #F4EDE4 !important;
    }
    .small-muted { color: #94A3B8; font-size: 13px; }
</style>
""", unsafe_allow_html=True)


# =========================================================
# 2. 시설 종류와 교육용 기본값
#    모든 수치는 실제 실측값이 아닌 시뮬레이션용 가정값
# =========================================================
FACILITY_SETTINGS = {
    "병원": {"life": 100, "disaster": 75, "population": 500, "dependence": 100},
    "의원": {"life": 65, "disaster": 25, "population": 120, "dependence": 65},
    "학교": {"life": 25, "disaster": 15, "population": 350, "dependence": 45},
    "소방서": {"life": 80, "disaster": 100, "population": 180, "dependence": 90},
    "경찰서": {"life": 45, "disaster": 85, "population": 160, "dependence": 75},
    "대피소": {"life": 85, "disaster": 90, "population": 400, "dependence": 85},
    "상수도시설": {"life": 75, "disaster": 80, "population": 700, "dependence": 95}
}

FACILITY_TAGS = {
    "hospital": "병원",
    "clinic": "의원",
    "school": "학교",
    "fire_station": "소방서",
    "police": "경찰서",
    "shelter": "대피소"
}

DEFAULT_WEIGHTS = {
    "생명 보호": 35,
    "재난 대응": 30,
    "영향 인원": 20,
    "전력 의존도": 15
}

UNNAMED_LABELS = {"", "이름 정보 없음", "이름없음", "unnamed", "none", "null", "nan"}


def is_unnamed_facility(name) -> bool:
    if name is None or (isinstance(name, float) and pd.isna(name)):
        return True
    cleaned = str(name).strip().lower()
    return cleaned in UNNAMED_LABELS


def sort_unnamed_last(
    df: pd.DataFrame,
    primary_cols: list[str],
    ascending: list[bool],
    name_col: str = "시설명"
) -> pd.DataFrame:
    """지정된 기준으로 정렬하되, '이름 정보 없음' 계열은 항상 가장 아래로 보냅니다."""
    if df.empty:
        return df.copy()
    work = df.copy()
    work["_is_unnamed"] = work[name_col].apply(is_unnamed_facility).astype(int)
    cols = ["_is_unnamed"] + primary_cols
    asc = [True] + ascending
    sorted_df = work.sort_values(cols, ascending=asc, kind="mergesort").drop(columns=["_is_unnamed"])
    return sorted_df.reset_index(drop=True)


def style_dark_table(df: pd.DataFrame, fmt: dict):
    """어두운 배경에서 글씨가 묻히지 않도록 스타일을 고정합니다."""
    return (
        df.style.format(fmt)
        .set_properties(**{
            "background-color": "#111C2D",
            "color": "#F4EDE4",
            "border-color": "#263852"
        })
        .set_table_styles([
            {"selector": "th", "props": [
                ("background-color", "#192A42"),
                ("color", "#7DD3FC"),
                ("border-color", "#2B405E"),
                ("font-weight", "700")
            ]}
        ])
    )


# =========================================================
# 3. 지역 검색
# =========================================================
@st.cache_data(ttl=3600, show_spinner=False)
def search_location(location_name):
    geolocator = Nominatim(user_agent="power_grid_rescue_school_project_v3")
    location = geolocator.geocode(location_name, timeout=20)
    if location is None:
        return None
    return {
        "address": location.address,
        "latitude": float(location.latitude),
        "longitude": float(location.longitude)
    }


# =========================================================
# 4. Overpass 시설 검색
# =========================================================
OVERPASS_SERVERS = [
    "https://maps.vk.com/osm/tools/overpass/api/interpreter",
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
    "https://overpass-api.de/api/interpreter"
]


def create_overpass_query(latitude, longitude, radius):
    return f"""
    [out:json][timeout:35];
    (
      nwr(around:{int(radius)},{latitude},{longitude})
        [amenity~"^(hospital|clinic|school|fire_station|police|shelter)$"];
      nwr(around:{int(radius)},{latitude},{longitude})[emergency=shelter];
      nwr(around:{int(radius)},{latitude},{longitude})[man_made=water_works];
      nwr(around:{int(radius)},{latitude},{longitude})[man_made=water_tower];
    );
    out center tags;
    """


def parse_overpass_response(response):
    if response.status_code >= 400:
        if response.status_code in (408, 429, 502, 503, 504):
            raise RuntimeError(f"HTTP {response.status_code} - 서버 과부하 또는 일시적 장애")
        raise RuntimeError(f"HTTP {response.status_code} - 서버 요청 실패")

    content_type = response.headers.get("Content-Type", "").lower()
    try:
        data = response.json()
    except ValueError as exc:
        preview = response.text[:120].replace("\n", " ").strip()
        raise RuntimeError(
            f"JSON이 아닌 응답(Content-Type: {content_type or '확인 불가'}): {preview}"
        ) from exc

    if not isinstance(data, dict) or not isinstance(data.get("elements"), list):
        raise RuntimeError("서버 응답에 시설 목록이 포함되어 있지 않음")
    if data.get("remark") and not data["elements"]:
        raise RuntimeError(f"서버 검색 오류: {data['remark']}")
    return data


def request_overpass(query):
    headers = {
        "User-Agent": "POWER_GRID_RESCUE/3.1 (educational school project)",
        "Accept": "application/json",
        "Accept-Encoding": "gzip, deflate",
        "Content-Type": "application/x-www-form-urlencoded"
    }
    errors = []

    for round_number in range(2):
        with requests.Session() as session:
            for index, server in enumerate(OVERPASS_SERVERS):
                try:
                    response = session.post(
                        server,
                        data={"data": query},
                        headers=headers,
                        timeout=(15, 60)
                    )
                    return parse_overpass_response(response)
                except requests.exceptions.Timeout:
                    errors.append(f"{server}: 응답 시간 초과")
                except requests.exceptions.ConnectionError:
                    errors.append(f"{server}: 연결 실패")
                except requests.exceptions.RequestException as exc:
                    errors.append(f"{server}: 네트워크 요청 오류({type(exc).__name__})")
                except RuntimeError as exc:
                    errors.append(f"{server}: {exc}")

                if index < len(OVERPASS_SERVERS) - 1:
                    time.sleep(1.5)

        if round_number == 0:
            time.sleep(3)

    detail = "\n".join(f"• {item}" for item in dict.fromkeys(errors))
    raise RuntimeError(
        "현재 연결 가능한 Overpass 시설 검색 서버를 찾지 못했습니다.\n\n"
        "공개 지도 서버의 일시적인 장애일 수 있습니다. 이 경우 지역이나 반경을 바꿔도 해결되지 않을 수 있습니다.\n"
        "잠시 후 다시 시도해 주세요.\n\n" + detail
    )


# =========================================================
# 5. 검색 결과를 시설 데이터로 변환
# =========================================================
def convert_facility_data(elements):
    rows = []
    for element in elements:
        tags = element.get("tags", {})
        amenity = tags.get("amenity")
        facility_type = FACILITY_TAGS.get(amenity)
        if facility_type is None and tags.get("emergency") == "shelter":
            facility_type = "대피소"
        if facility_type is None and tags.get("man_made") in ("water_works", "water_tower"):
            facility_type = "상수도시설"
        if facility_type is None:
            continue

        if "lat" in element and "lon" in element:
            lat, lon = element["lat"], element["lon"]
        elif "center" in element:
            lat, lon = element["center"]["lat"], element["center"]["lon"]
        else:
            continue

        raw_name = tags.get("name")
        facility_name = raw_name.strip() if isinstance(raw_name, str) and raw_name.strip() else "이름 정보 없음"

        setting = FACILITY_SETTINGS[facility_type]
        rows.append({
            "시설ID": f"{element.get('type', 'osm')}-{element.get('id', len(rows))}",
            "시설명": facility_name,
            "시설종류": facility_type,
            "위도": float(lat),
            "경도": float(lon),
            "생명 보호": setting["life"],
            "재난 대응": setting["disaster"],
            "영향 인원(가정)": setting["population"],
            "전력 의존도": setting["dependence"],
            "정전 여부": True
        })

    df = pd.DataFrame(rows)
    if not df.empty:
        df = df.drop_duplicates(subset=["시설ID"]).reset_index(drop=True)
        df = sort_unnamed_last(df, ["시설종류", "시설명"], [True, True])
    return df


@st.cache_data(ttl=300, show_spinner=False)
def search_facilities(latitude, longitude, radius):
    query = create_overpass_query(latitude, longitude, radius)
    result = request_overpass(query)
    return convert_facility_data(result["elements"])


# =========================================================
# 6. 평가 점수 계산 (내부용 · 사용자에게 비공개)
# =========================================================
def normalize_weights(weights):
    total = sum(weights.values())
    if total <= 0:
        return {key: 1 / len(weights) for key in weights}
    return {key: value / total for key, value in weights.items()}


def calculate_facility_contribution(df, weights):
    """시설별 기여도 지수(내부 계산용). 영향 인원은 검색 결과 내 최댓값을 100으로 정규화."""
    if df.empty:
        return df.copy()
    result = df.copy()
    max_people = max(float(result["영향 인원(가정)"].max()), 1.0)
    result["영향 인원 점수"] = result["영향 인원(가정)"].astype(float) / max_people * 100
    normalized = normalize_weights(weights)
    result["시설 기여도"] = (
        result["생명 보호"] * normalized["생명 보호"]
        + result["재난 대응"] * normalized["재난 대응"]
        + result["영향 인원 점수"] * normalized["영향 인원"]
        + result["전력 의존도"] * normalized["전력 의존도"]
    )
    return result


def rank_weighted_score(contribution_df, ranks):
    """순위가 높을수록 더 큰 순위 가중치를 부여. 동순위는 해당 자리 가중치 평균."""
    if contribution_df.empty:
        return 0.0, 0.0, pd.DataFrame()
    n = len(contribution_df)
    detail = contribution_df.copy()
    detail["순위"] = ranks
    detail["순위 가중치"] = 0.0

    for rank_value in sorted(set(ranks)):
        positions = [i for i, value in enumerate(sorted(ranks)) if value == rank_value]
        avg_weight = sum(n - pos for pos in positions) / len(positions)
        detail.loc[detail["순위"] == rank_value, "순위 가중치"] = avg_weight

    raw = float((detail["시설 기여도"] * detail["순위 가중치"]).sum())
    best_order = detail.sort_values("시설 기여도", ascending=False)["시설 기여도"].tolist()
    max_raw = float(sum(value * (n - index) for index, value in enumerate(best_order)))
    percentage = (raw / max_raw * 100) if max_raw > 0 else 0.0
    return raw, percentage, detail


def build_category_summary(contribution_df):
    """카테고리별 내부 평가 지표 및 컴퓨터 추천 순위(화면에는 미노출)."""
    summary = (
        contribution_df.groupby("시설종류", as_index=False)
        .agg(
            시설수=("시설ID", "count"),
            _mean_score=("시설 기여도", "mean"),
            _sum_score=("시설 기여도", "sum"),
        )
        .sort_values(["_mean_score", "_sum_score"], ascending=[False, False])
        .reset_index(drop=True)
    )
    summary["컴퓨터 카테고리 순위"] = range(1, len(summary) + 1)
    return summary


# =========================================================
# 7. 지도 생성 - 야경 전력망 톤(CartoDB Dark Matter) + OSM 전환
# =========================================================
def create_map(latitude, longitude, df, outage_radius):
    map_object = folium.Map(
        location=[latitude, longitude],
        zoom_start=15,
        control_scale=True,
        tiles="CartoDB dark_matter"
    )
    folium.TileLayer("OpenStreetMap", name="기본 지도 (OSM)").add_to(map_object)

    folium.Circle(
        location=[latitude, longitude], radius=int(outage_radius),
        color="#38BDF8", weight=3, fill=True,
        fill_color="#0284C7", fill_opacity=0.16,
        tooltip=f"가상 정전 범위: 반경 {outage_radius}m"
    ).add_to(map_object)

    folium.Marker(
        [latitude, longitude], popup="가상 정전 기준 중심 위치",
        tooltip="정전 기준 중심",
        icon=folium.Icon(color="orange", icon="flash", prefix="fa")
    ).add_to(map_object)

    cluster = MarkerCluster(name="가상 정전 시설").add_to(map_object)
    if not df.empty:
        for _, row in df.iterrows():
            popup_text = f"""
            <div style="font-family:Arial;color:#222;min-width:190px;">
              <b>{row['시설명']}</b><br>
              시설 종류: {row['시설종류']}<br>
              상태: <b style="color:#C0392B;">가상 정전</b><br>
              생명 보호(가정): {row['생명 보호']}<br>
              재난 대응(가정): {row['재난 대응']}<br>
              영향 인원(가정): {row['영향 인원(가정)']}명
            </div>
            """
            folium.Marker(
                [row["위도"], row["경도"]],
                popup=folium.Popup(popup_text, max_width=280),
                tooltip=f"{row['시설명']} · 가상 정전",
                icon=folium.Icon(color="red", icon="bolt", prefix="fa")
            ).add_to(cluster)

    folium.LayerControl(collapsed=True).add_to(map_object)
    return map_object


# =========================================================
# 8. 상단 히어로 배너 (전력망 야경 그래픽)
# =========================================================
st.markdown("""
<div class="hero-banner">
  <svg class="hero-grid-svg" viewBox="0 0 1200 220" preserveAspectRatio="none" aria-hidden="true">
    <defs>
      <linearGradient id="gridGlow" x1="0%" y1="0%" x2="100%" y2="0%">
        <stop offset="0%" stop-color="#38BDF8" stop-opacity="0.1"/>
        <stop offset="50%" stop-color="#7DD3FC" stop-opacity="0.9"/>
        <stop offset="100%" stop-color="#FFB36B" stop-opacity="0.7"/>
      </linearGradient>
    </defs>
    <path d="M0 190 Q 260 95, 540 155 T 1200 70" fill="none" stroke="url(#gridGlow)" stroke-width="2.5"/>
    <path d="M0 212 Q 340 135, 680 182 T 1200 128" fill="none" stroke="#38BDF8" stroke-opacity="0.45" stroke-width="1.5"/>
    <path d="M180 220 L 215 90 L 250 220 M192 145 L 238 145" fill="none" stroke="#7DD3FC" stroke-width="2"/>
    <path d="M960 220 L 998 72 L 1036 220 M974 134 L 1022 134" fill="none" stroke="#FFB36B" stroke-width="2"/>
    <circle cx="540" cy="155" r="5" fill="#FFB36B"/>
    <circle cx="820" cy="118" r="4" fill="#7DD3FC"/>
  </svg>
  <div class="hero-content">
    <div class="hero-kicker">GRID COMMAND · DECISION SIMULATOR</div>
    <div class="main-title">⚡ POWER GRID RESCUE</div>
    <div class="sub-title">공공시설 데이터를 활용한 전력 복구 우선순위 의사결정 시뮬레이터 · 컴퓨터 추천과 사용자 전략을 비교합니다.</div>
  </div>
</div>
""", unsafe_allow_html=True)


# =========================================================
# 9. 지역 검색 및 가상 정전 반경
# =========================================================
st.subheader("📍 지역 및 정전 범위 설정")
col1, col2 = st.columns([3, 1])
with col1:
    location_input = st.text_input("검색할 지역", value="", placeholder="예시: 구산동")
with col2:
    outage_radius = st.selectbox(
        "가상 정전 반경", [500, 1000, 1500, 2000, 3000, 5000], index=2,
        format_func=lambda x: f"{x:,}m"
    )
st.caption("검색한 위치를 중심으로 선택한 반경 안의 시설을 모두 가상 정전 상태로 설정합니다.")
search_button = st.button("⚡ 지역 검색 및 정전 시뮬레이션 실행", type="primary", use_container_width=True)

if search_button:
    if not location_input.strip():
        st.warning("검색할 지역을 입력해 주세요. (예시: 구산동)")
    else:
        try:
            with st.spinner("지역 정보를 검색하고 있습니다..."):
                location_data = search_location(location_input)
            if location_data is None:
                st.error("입력한 지역을 찾을 수 없습니다. 지역명을 다시 확인해 주세요.")
            else:
                with st.spinner(f"반경 {outage_radius:,}m 안의 공공시설을 검색하고 있습니다..."):
                    facility_df = search_facilities(
                        location_data["latitude"], location_data["longitude"], outage_radius
                    )
                st.session_state["location_data"] = location_data
                st.session_state["facility_data"] = facility_df
                st.session_state["outage_radius"] = outage_radius
                st.session_state["facility_editor"] = facility_df.copy()
                st.session_state.pop("category_priority_df", None)
                st.session_state.pop("category_priority_editor", None)
                if facility_df.empty:
                    st.warning("선택한 반경에서 시설을 찾지 못했습니다. 공개 지도에 등록되지 않은 시설일 수도 있으니 반경을 넓혀 보세요.")
                else:
                    st.success(f"검색이 완료되었습니다. 총 {len(facility_df)}개 시설을 가상 정전 상태로 설정했습니다.")
        except Exception as exc:
            st.error("검색 중 오류가 발생했습니다.")
            st.code(str(exc))
            st.markdown("""
            <div style="background:#122136;color:#F4EDE4;border:1px solid rgba(56,189,248,0.35);
                        border-left:5px solid #FFB36B;border-radius:10px;padding:14px 16px;
                        margin-top:10px;line-height:1.65;">
              <strong>오류 안내</strong><br>
              이 오류는 해당 지역에 시설이 없다는 뜻이 아닙니다. 공개 지도 서버의 과부하,
              일시적인 점검 또는 네트워크 문제일 수 있습니다. 잠시 후 다시 검색해 주세요.
            </div>
            """, unsafe_allow_html=True)


# =========================================================
# 10. 검색 결과, 지도, 분석 (탭 구조로 가독성 개선)
# =========================================================
if "location_data" in st.session_state:
    location_data = st.session_state["location_data"]
    facility_df = st.session_state.get("facility_data", pd.DataFrame()).copy()
    radius_value = st.session_state.get("outage_radius", 1500)

    if facility_df.empty:
        st.info("선택한 반경 안에서 검색된 시설이 없습니다. 반경을 넓혀 다시 검색해 보세요.")
    else:
        tab_map, tab_setting, tab_compare, tab_detail = st.tabs([
            "🗺️ 지도 및 현황",
            "⚙️ 평가 기준 설정",
            "⚖️ 전략 비교",
            "📋 시설 상세 표"
        ])

        with tab_setting:
            st.subheader("🧮 복구 기여도 평가 기준")
            st.write("컴퓨터가 시설별 기여도를 계산할 때 사용하는 기준입니다. 가중치 합계가 100이 아니어도 자동으로 비율화됩니다.")
            wcols = st.columns(4)
            weights = {}
            for col, key, default in zip(
                wcols, ["생명 보호", "재난 대응", "영향 인원", "전력 의존도"],
                [35, 30, 20, 15]
            ):
                with col:
                    weights[key] = st.slider(key, 0, 100, default, 1, key=f"weight_{key}")
            normalized_weights = normalize_weights(weights)
            st.caption("현재 적용 비율: " + " · ".join(f"{key} {value*100:.1f}%" for key, value in normalized_weights.items()))

            shelter_school_mode = st.checkbox(
                "학교를 재난 상황의 임시 대피 거점으로 가정하기",
                value=False,
                help="선택하면 학교의 생명 보호·재난 대응·전력 의존도 평가값을 대피 거점 상황에 맞춘 교육용 가정값으로 바꿔 계산합니다."
            )
            if shelter_school_mode:
                st.info("학교를 일반 교육시설이 아닌 임시 대피 거점으로 가정하여 평가하고 있습니다.")

            with st.expander("⚙️ 시설별 평가값 직접 수정하기 (정전 여부·위치 제외)"):
                st.markdown(
                    '<div class="section-note">시설별 기여도를 계산하는 평가값을 조정할 수 있습니다. '
                    "'이름 정보 없음' 시설은 표 맨 아래로 정렬됩니다.</div>",
                    unsafe_allow_html=True
                )
                editable_base = sort_unnamed_last(
                    st.session_state.get("facility_editor", facility_df.copy()),
                    ["시설종류", "시설명"], [True, True]
                )
                edited_df = st.data_editor(
                    editable_base,
                    use_container_width=True,
                    hide_index=True,
                    num_rows="fixed",
                    disabled=["시설ID", "시설명", "시설종류", "위도", "경도", "정전 여부"],
                    column_config={
                        "생명 보호": st.column_config.NumberColumn("생명 보호(가정)", min_value=0, max_value=100, step=1),
                        "재난 대응": st.column_config.NumberColumn("재난 대응(가정)", min_value=0, max_value=100, step=1),
                        "영향 인원(가정)": st.column_config.NumberColumn("영향 인원(가정)", min_value=0, step=10),
                        "전력 의존도": st.column_config.NumberColumn("전력 의존도(가정)", min_value=0, max_value=100, step=1)
                    },
                    column_order=["시설명", "시설종류", "생명 보호", "재난 대응", "영향 인원(가정)", "전력 의존도", "정전 여부"],
                    key="facility_data_editor"
                )
                edited_df["정전 여부"] = True
                edited_df = sort_unnamed_last(edited_df, ["시설종류", "시설명"], [True, True])
                st.session_state["facility_editor"] = edited_df.copy()

        edited_df = st.session_state.get("facility_editor", facility_df.copy()).copy()
        edited_df = sort_unnamed_last(edited_df, ["시설종류", "시설명"], [True, True])

        analysis_df = edited_df.copy()
        if shelter_school_mode:
            school_mask = analysis_df["시설종류"] == "학교"
            analysis_df.loc[school_mask, "생명 보호"] = 75
            analysis_df.loc[school_mask, "재난 대응"] = 80
            analysis_df.loc[school_mask, "전력 의존도"] = 70

        categories_present = sorted(edited_df["시설종류"].unique().tolist())
        contribution_df = calculate_facility_contribution(analysis_df, weights)
        category_summary = build_category_summary(contribution_df)

        cat_auto_rank_map = dict(
            zip(category_summary["시설종류"], category_summary["컴퓨터 카테고리 순위"])
        )
        computer_ranks_series = contribution_df["시설종류"].map(cat_auto_rank_map).astype(int)
        computer_df = contribution_df.copy()
        computer_df["카테고리 순위"] = computer_ranks_series
        computer_df = sort_unnamed_last(
            computer_df, ["카테고리 순위", "시설 기여도"], [True, False]
        )
        computer_rank_list = [
            int(cat_auto_rank_map[ftype]) for ftype in contribution_df["시설종류"]
        ]
        _, auto_percent, _ = rank_weighted_score(contribution_df, computer_rank_list)

        with tab_map:
            m1, m2, m3 = st.columns(3)
            m1.metric("검색된 시설", f"{len(edited_df)}개")
            m2.metric("시설 카테고리", f"{len(categories_present)}종")
            m3.metric("가상 정전 반경", f"{radius_value:,}m")

            st.subheader("🗺️ 가상 정전 상황 지도")
            st.caption("하늘색 원: 가상 정전 범위 / 빨간색 마커: 가상 정전 시설 / 주황색 마커: 정전 기준 중심 (우측 상단에서 OSM 전환 가능)")
            st.markdown(f"**검색 위치:** {location_data['address']}")
            st_folium(
                create_map(location_data["latitude"], location_data["longitude"], edited_df, radius_value),
                width=None, height=520, key=f"power_grid_map_{radius_value}"
            )

            st.subheader("🏢 정전된 시설 종류별 분포")
            st.bar_chart(edited_df["시설종류"].value_counts(), use_container_width=True, color="#38BDF8")

        with tab_compare:
            st.subheader("🧑‍💻 카테고리별 복구 우선순위 정하기")
            st.write("검색된 시설 종류별로 1순위, 2순위, 3순위…를 지정해 보세요. 같은 종류의 시설은 같은 우선순위로 함께 복구됩니다.")

            button_a, button_b = st.columns(2)
            with button_a:
                if st.button("🤖 컴퓨터 추천 순서 불러오기", use_container_width=True):
                    st.session_state["category_priority_df"] = pd.DataFrame({
                        "시설종류": category_summary["시설종류"].tolist(),
                        "시설수": category_summary["시설수"].tolist(),
                        "사용자 순위": category_summary["컴퓨터 카테고리 순위"].tolist()
                    })
                    st.session_state.pop("category_priority_editor", None)
                    st.rerun()
            with button_b:
                if st.button("↩ 1~N 순차 번호로 초기화", use_container_width=True):
                    st.session_state["category_priority_df"] = pd.DataFrame({
                        "시설종류": categories_present,
                        "시설수": [int((edited_df["시설종류"] == c).sum()) for c in categories_present],
                        "사용자 순위": list(range(1, len(categories_present) + 1))
                    })
                    st.session_state.pop("category_priority_editor", None)
                    st.rerun()

            cat_base = st.session_state.get("category_priority_df")
            if (
                cat_base is None
                or set(cat_base["시설종류"].tolist()) != set(categories_present)
                or len(cat_base) != len(categories_present)
                or "평균 기여도" in cat_base.columns
            ):
                cat_base = pd.DataFrame({
                    "시설종류": category_summary["시설종류"].tolist(),
                    "시설수": category_summary["시설수"].tolist(),
                    "사용자 순위": category_summary["컴퓨터 카테고리 순위"].tolist()
                })
                st.session_state["category_priority_df"] = cat_base

            max_cat_rank = max(1, len(categories_present))
            cat_edited = st.data_editor(
                cat_base,
                use_container_width=True,
                hide_index=True,
                num_rows="fixed",
                disabled=["시설종류", "시설수"],
                column_config={
                    "사용자 순위": st.column_config.NumberColumn(
                        "사용자 순위", min_value=1, max_value=max_cat_rank, step=1,
                        help="숫자가 작을수록 먼저 복구합니다. 같은 숫자는 공동 우선순위입니다."
                    )
                },
                key="category_priority_editor"
            )
            cat_edited["사용자 순위"] = pd.to_numeric(
                cat_edited["사용자 순위"], errors="coerce"
            ).fillna(max_cat_rank).clip(1, max_cat_rank).astype(int)
            st.session_state["category_priority_df"] = cat_edited.copy()

            user_cat_rank_map = dict(zip(cat_edited["시설종류"], cat_edited["사용자 순위"]))
            manual_ranks = [int(user_cat_rank_map[ftype]) for ftype in contribution_df["시설종류"]]
            _, manual_percent, manual_detail = rank_weighted_score(contribution_df, manual_ranks)

            st.divider()
            st.subheader("⚖️ 컴퓨터와 사용자 전략 비교")
            c1, c2, c3 = st.columns(3)
            c1.metric("컴퓨터 전략 점수", f"{auto_percent:.1f}점", "카테고리 기준")
            c2.metric("내 전략 점수", f"{manual_percent:.1f}점")
            gap = manual_percent - auto_percent
            c3.metric("점수 차이", f"{gap:+.1f}%p", "내 전략 - 컴퓨터 전략")

            if manual_percent > auto_percent + 0.05:
                st.info("사용자 전략의 점수가 더 높게 계산되었습니다. 카테고리별 순위 입력값을 다시 확인해 보세요.")
            elif abs(manual_percent - auto_percent) <= 0.05:
                st.success("두 전략의 점수가 같거나 거의 같습니다. 현재 평가 기준에서는 비슷한 복구 효과를 내는 순서입니다.")
            else:
                st.info("현재 평가 기준에서는 컴퓨터 추천 순서가 더 높은 점수를 얻었습니다. 카테고리 순위를 바꾸어 보면서 차이를 확인해 보세요.")

            comparison = pd.DataFrame({
                "전략": ["컴퓨터 추천", "사용자 설정"],
                "상대 점수(100점 만점)": [auto_percent, manual_percent]
            }).set_index("전략")
            st.bar_chart(comparison, use_container_width=True, color="#FFB36B")

        with tab_detail:
            st.subheader("📋 내가 정한 카테고리 순위 기준 시설 목록")
            st.caption("'이름 정보 없음' 시설은 항상 표 맨 아래에 표시됩니다.")
            manual_sorted = sort_unnamed_last(
                manual_detail, ["순위"], [True]
            )
            manual_show = manual_sorted[["순위", "시설명", "시설종류", "순위 가중치"]].rename(
                columns={"순위": "사용자 카테고리 순위"}
            )
            st.dataframe(
                style_dark_table(manual_show, {"순위 가중치": "{:.2f}"}),
                use_container_width=True, hide_index=True
            )

            st.subheader("🤖 컴퓨터 추천 기준 시설 목록")
            detail_show = computer_df[[
                "카테고리 순위", "시설명", "시설종류",
                "생명 보호", "재난 대응", "영향 인원(가정)", "전력 의존도"
            ]]
            st.dataframe(
                style_dark_table(detail_show, {}),
                use_container_width=True, hide_index=True
            )


# =========================================================
# 11. 프로그램 및 데이터 안내
# =========================================================
st.divider()
with st.expander("ℹ️ 프로그램 및 점수 산정 방식 안내"):
    st.markdown("""
    **POWER GRID RESCUE**는 OpenStreetMap의 공개 시설 위치 데이터를 활용해 가상의 정전 상황을 만들고,
    컴퓨터가 제안한 복구 순서와 사용자가 직접 정한 복구 순서를 같은 평가 기준으로 비교하는 교육용 시뮬레이터입니다.

    **평가 기준**
    - 생명 보호: 정전 시 생명 보호 기능과 관련된 정도
    - 재난 대응: 재난·긴급 상황 대응 기능과 관련된 정도
    - 영향 인원: 가정한 영향 인원을 검색 결과 내 최댓값 기준으로 정규화한 값
    - 전력 의존도: 시설의 핵심 기능이 전력에 의존한다고 가정한 정도

    **카테고리 순위 점수**
    - 사용자가 병원·소방서·경찰서·학교 등 시설 종류별로 우선순위를 정하면, 같은 종류의 시설은 같은 순위를 공유합니다.
    - 시설 기여도와 순위 가중치를 곱해 전략 점수를 계산하며, 컴퓨터 추천 순서의 점수를 100점으로 환산해 비교합니다.
    - 공동 순위는 해당 순위들이 차지하는 가중치의 평균을 적용합니다.

    **데이터의 한계**
    - 시설 위치는 OpenStreetMap 공개 데이터에 등록된 정보에 한정됩니다.
    - 시설별 생명 보호·재난 대응·영향 인원·전력 의존도는 실제 실측값이 아닌 교육용 가정값입니다.
    - 상수도시설은 공개 지도에서 `water_works` 또는 `water_tower`로 표시된 경우에만 검색됩니다.
    - 실제 전력망의 연결 구조, 전력 흐름, 정전 피해 규모 또는 실제 생존 인원을 계산하지 않습니다.
    """)