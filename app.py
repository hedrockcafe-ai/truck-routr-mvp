import streamlit as st
import streamlit.components.v1 as components
from datetime import datetime, timedelta
import urllib.parse
import uuid
import json

# ==========================================
# 初期設定・ページ構成
# ==========================================
st.set_page_config(
    page_title="大型車・トレーラー安全ルート共有（スマホ完結版）",
    page_icon="🚚",
    layout="centered"
)

REGIONS = ["すべて", "北日本", "東日本", "中日本", "西日本", "南日本"]
REGION_GUIDE = {
    "すべて": "全地域のルートを表示中",
    "北日本": "北海道・東北エリア",
    "東日本": "関東・甲信越エリア",
    "中日本": "東海・北陸エリア",
    "西日本": "近畿・中国・四国エリア",
    "南日本": "九州・沖縄エリア"
}
REGION_COLORS = {
    "北日本": "#2b6cb0",
    "東日本": "#0d9488",
    "中日本": "#d97706",
    "西日本": "#7c3aed",
    "南日本": "#e11d48",
    "すべて": "#334155"
}
SEASONS = ["すべて", "通年", "春", "夏", "秋", "冬"]

NAV_ITEMS = [
    ("search", "🔍 ルート検索"),
    ("add", "➕ ルート登録"),
    ("alert", "🚨 渋滞・規制"),
    ("guide", "📱 使い方"),
    ("mypage", "⚙️ マイページ・管理")
]

# カスタムCSS
st.markdown("""
<style>
html, body, [class*="css"], .stApp, button, input, select, textarea {
    font-family: "Hiragino Maru Gothic ProN", "Rounded Mplus 1c", "Meiryo", "Yu Gothic", sans-serif !important;
}
.safety-banner {
    background-color: #d9534f;
    color: white;
    padding: 10px 12px;
    border-radius: 10px;
    font-weight: bold;
    text-align: center;
    margin-bottom: 12px;
    font-size: 13px;
    line-height: 1.5;
}
.mobile-badge {
    background-color: #1b5e20;
    color: white;
    padding: 4px 12px;
    border-radius: 999px;
    font-size: 12px;
    font-weight: bold;
    display: inline-block;
    margin-bottom: 6px;
}
.truck-hero-card {
    background: linear-gradient(135deg, #e0f2fe 0%, #f8fafc 60%, #fef3c7 100%);
    border: 1px solid #bae6fd;
    border-radius: 16px;
    padding: 16px 16px 12px 16px;
    margin-bottom: 14px;
    text-align: center;
}
.jp-map-wrap {
    background: #eef6ff;
    border: 1px solid #bfdbfe;
    border-radius: 14px;
    padding: 14px 10px;
    margin-bottom: 10px;
}
.jp-map-title {
    font-size: 12px;
    font-weight: bold;
    color: #475569;
    margin-bottom: 8px;
    text-align: left;
}
.jp-grid {
    display: grid;
    grid-template-columns: repeat(6, 1fr);
    grid-template-rows: repeat(4, 42px);
    gap: 6px;
    max-width: 520px;
    margin: 0 auto;
}
.jp-cell {
    display: flex;
    align-items: center;
    justify-content: center;
    border-radius: 8px;
    font-size: 12px;
    font-weight: bold;
    text-align: center;
    line-height: 1.15;
    padding: 2px;
}
.region-header-box {
    background-color: #f8fafc;
    border: 1px solid #cbd5e1;
    border-left: 6px solid #0d6efd;
    border-radius: 10px;
    padding: 10px 14px;
    margin: 8px 0 12px 0;
}
.tag-badge {
    background-color: #e8eef5;
    color: #2c4c6e;
    padding: 3px 9px;
    border-radius: 999px;
    font-size: 12px;
    margin-right: 5px;
    display: inline-block;
    margin-bottom: 4px;
    font-weight: bold;
}
.status-posted {
    background-color: #1d6fa5;
    color: white;
    padding: 4px 10px;
    border-radius: 6px;
    font-size: 12px;
    font-weight: bold;
    display: inline-block;
    margin-bottom: 6px;
}
.status-wanted {
    background-color: #e67e22;
    color: white;
    padding: 4px 10px;
    border-radius: 6px;
    font-size: 12px;
    font-weight: bold;
    display: inline-block;
    margin-bottom: 6px;
}
</style>
""", unsafe_allow_html=True)

# ==========================================
# セッション状態の安全な初期化（欠損時のみ補完）
# ==========================================
if "current_user" not in st.session_state:
    st.session_state.current_user = None
if "show_admin_login" not in st.session_state:
    st.session_state.show_admin_login = False
if "consents" not in st.session_state:
    st.session_state.consents = []
if "moderation_logs" not in st.session_state:
    st.session_state.moderation_logs = []
if "selected_region" not in st.session_state:
    st.session_state.selected_region = "東日本"
if "active_menu" not in st.session_state:
    st.session_state.active_menu = "search"
if "last_added_region" not in st.session_state:
    st.session_state.last_added_region = None
if "draft_waypoints" not in st.session_state:
    st.session_state.draft_waypoints = []

if "location_master" not in st.session_state:
    st.session_state.location_master = [
        {
            "id": "loc_001",
            "region": "北日本",
            "name": "東北道 菅生PA付近（大型待機）",
            "point": "38.1740,140.7620",
            "default_radius_m": 400,
            "default_voice_memo": "菅生パーキングエリア付近です。休憩・待機ポイントに接近しています。"
        },
        {
            "id": "loc_002",
            "region": "東日本",
            "name": "首都高 大師JCT付近（車線注意）",
            "point": "35.5450,139.6850",
            "default_radius_m": 300,
            "default_voice_memo": "まもなく大師ジャンクション付近です。車線変更に注意してください。"
        },
        {
            "id": "loc_003",
            "region": "東日本",
            "name": "保土ヶ谷バイパス 合流付近",
            "point": "35.4920,139.5820",
            "default_radius_m": 300,
            "default_voice_memo": "保土ヶ谷バイパス合流地点に接近しています。"
        },
        {
            "id": "loc_004",
            "region": "東日本",
            "name": "圏央道 八王子JCT付近",
            "point": "35.6760,139.2980",
            "default_radius_m": 400,
            "default_voice_memo": "八王子ジャンクション付近です。分岐表示を確認してください。"
        },
        {
            "id": "loc_005",
            "region": "中日本",
            "name": "新東名 駿河湾沼津SA付近",
            "point": "35.1540,138.8670",
            "default_radius_m": 400,
            "default_voice_memo": "駿河湾沼津サービスエリアに接近しています。"
        },
        {
            "id": "loc_006",
            "region": "西日本",
            "name": "名神 吹田JCT付近",
            "point": "34.7970,135.5330",
            "default_radius_m": 400,
            "default_voice_memo": "吹田ジャンクション付近です。車線選択に注意してください。"
        },
        {
            "id": "loc_007",
            "region": "南日本",
            "name": "九州道 鳥栖JCT付近",
            "point": "33.3680,130.5310",
            "default_radius_m": 400,
            "default_voice_memo": "鳥栖ジャンクション付近です。方面別レーンに注意してください。"
        }
    ]

if "routes" not in st.session_state:
    st.session_state.routes = [
        {
            "id": "rt_001",
            "post_status": "posted",
            "region": "東日本",
            "season": "通年",
            "title": "大井ふ頭〜横浜町田IC（低架下回避・大型推奨）",
            "origin": "東京港 大井ふ頭",
            "destination": "東名 横浜町田IC",
            "allowed_vehicles": ["大型トラック", "トレーラー", "中型"],
            "tags": ["旋回余裕あり", "低架下なし", "全線2車線以上"],
            "time_cond": "24時間OK（ただし平日朝7-9時は混み合う）",
            "memo": "標準ナビだと環七の狭い側道に誘導されることがあるため、K7経由で保土ヶ谷バイパスへ抜けるルート。",
            "waypoints": [
                {
                    "name": "首都高 大師JCT付近（車線注意）",
                    "point": "35.5450,139.6850",
                    "memo": "大師JCT付近通過",
                    "alert_enabled": True,
                    "radius_m": 300,
                    "voice_memo": "まもなく大師ジャンクション付近です。車線変更に注意してください。"
                },
                {
                    "name": "保土ヶ谷バイパス 合流付近",
                    "point": "35.4920,139.5820",
                    "memo": "保土ヶ谷バイパス合流",
                    "alert_enabled": True,
                    "radius_m": 300,
                    "voice_memo": "保土ヶ谷バイパス合流地点に接近しています。"
                }
            ],
            "author_name": "千葉の4軸乗り",
            "is_active": True,
            "moderation_status": "approved",
            "created_at": "2026-12-10 14:00"
        },
        {
            "id": "rt_002",
            "post_status": "wanted",
            "region": "中日本",
            "season": "冬",
            "title": "【情報募集】中央道・関越〜長野方面の冬場チェーン着脱＆迂回ルート",
            "origin": "八王子IC付近",
            "destination": "長野IC付近",
            "allowed_vehicles": ["大型トラック", "トレーラー"],
            "tags": ["冬期注意", "大型待機場所あり"],
            "time_cond": "12月〜3月の降雪・凍結時",
            "memo": "まだ未登録の募集枠です。積雪時に安全な待機場所や迂回ルートをご存知の方は「➕ ルート登録」から投稿してください！",
            "waypoints": [],
            "author_name": "リクエスト枠",
            "is_active": True,
            "moderation_status": "approved",
            "created_at": "2026-12-15 09:30"
        }
    ]
if "alerts" not in st.session_state:
    st.session_state.alerts = [
        {
            "id": "al_001",
            "type": "💥 事故",
            "location": "国道357号 西行き 辰巳付近",
            "description": "大型車同士の接触事故で左2車線規制。通過に40分以上ロス。",
            "expires_at": datetime.now() + timedelta(hours=2),
            "reporter": "湾岸の海コン乗り"
        }
    ]

# ==========================================
# イラスト・日本列島マップ描画関数
# ==========================================
def render_truck_hero():
    st.markdown("""
    <div class="truck-hero-card">
        <div style="font-size:56px; line-height:1.1; margin-bottom:4px;">🚚</div>
        <div style="font-size:16px; font-weight:bold; color:#0f172a; margin-top:2px;">
            仲間とつくる大型トラック安全ルート共有
        </div>
        <div style="font-size:12px; color:#475569; margin-top:4px;">
            スマホでサッと検索・登録して、そのままGoogleマップへ
        </div>
    </div>
    """, unsafe_allow_html=True)

def render_japan_map_grid(selected_region, counts_map):
    def style_for(reg):
        if selected_region == reg:
            return f"background:{REGION_COLORS[reg]}; color:#ffffff; border:2.5px solid #0f172a;"
        return "background:#dbeafe; color:#1e293b; border:1.5px solid #93c5fd;"

    html = f"""
    <div class="jp-map-wrap">
        <div class="jp-map-title">🗾 日本列島エリアマップ（下のボタンで地域を選択）</div>
        <div class="jp-grid">
            <div class="jp-cell" style="grid-column: 5 / 7; grid-row: 1 / 2; {style_for('北日本')}">
                北海道<br>({counts_map['北日本']}件)
            </div>
            <div class="jp-cell" style="grid-column: 5 / 6; grid-row: 2 / 3; {style_for('北日本')}">
                北日本<br>東北
            </div>
            <div class="jp-cell" style="grid-column: 4 / 6; grid-row: 3 / 4; {style_for('東日本')}">
                東日本 ({counts_map['東日本']}件)<br>関東・甲信越
            </div>
            <div class="jp-cell" style="grid-column: 3 / 4; grid-row: 2 / 4; {style_for('中日本')}">
                中日本<br>({counts_map['中日本']}件)<br>東海・北陸
            </div>
            <div class="jp-cell" style="grid-column: 2 / 3; grid-row: 2 / 4; {style_for('西日本')}">
                西日本<br>({counts_map['西日本']}件)<br>近畿・中四国
            </div>
            <div class="jp-cell" style="grid-column: 1 / 2; grid-row: 3 / 4; {style_for('南日本')}">
                南日本<br>({counts_map['南日本']}件)<br>九州
            </div>
            <div class="jp-cell" style="grid-column: 1 / 2; grid-row: 4 / 5; {style_for('南日本')}">
                沖縄
            </div>
        </div>
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)

# ==========================================
# ジオフェンス音声案内コンポーネント
# ==========================================
def parse_lat_lng(point_text):
    try:
        parts = [p.strip() for p in str(point_text).split(",")]
        if len(parts) != 2:
            return None
        lat = float(parts[0])
        lng = float(parts[1])
        if -90 <= lat <= 90 and -180 <= lng <= 180:
            return lat, lng
    except Exception:
        return None
    return None

def render_geofence_runner(route_id, route_title, waypoints):
    pins = []
    for idx, wp in enumerate(waypoints):
        coords = parse_lat_lng(wp.get("point", ""))
        if not coords:
            continue
        pins.append({
            "id": f"{route_id}_wp_{idx}",
            "label": wp.get("name") or f"経由地{idx + 1}",
            "lat": coords[0],
            "lng": coords[1],
            "alert_enabled": bool(wp.get("alert_enabled", True)),
            "radius_m": int(wp.get("radius_m", 300) or 300),
            "voice_memo": wp.get("voice_memo") or wp.get("memo") or f"経由地{idx + 1}に接近しました。"
        })

    if not pins:
        st.caption("※有効な緯度,経度ピンがないため、音声ジオフェンスは待機中です。")
        return

    pins_json = json.dumps(pins, ensure_ascii=False)
    safe_title = json.dumps(route_title, ensure_ascii=False)

    html = f"""
    <div style="background:#f1f5f9; border:1px solid #cbd5e1; border-radius:12px; padding:12px; font-family:'Hiragino Maru Gothic ProN','Meiryo',sans-serif;">
        <div style="font-weight:bold; font-size:13px; color:#0f172a; margin-bottom:6px;">
            🔊 接近音声案内（ジオフェンス）：{safe_title[1:-1]}
        </div>
        <div style="display:flex; gap:8px; flex-wrap:wrap; margin-bottom:8px;">
            <button id="startDriveBtn" onclick="startDriveMode()"
                style="flex:1; min-width:140px; padding:10px 12px; border:none; border-radius:8px; background:#1b5e20; color:#fff; font-weight:bold; cursor:pointer;">
                🚦 走行モード開始
            </button>
            <button id="stopDriveBtn" onclick="stopDriveMode()"
                style="padding:10px 12px; border:1px solid #94a3b8; border-radius:8px; background:#fff; color:#334155; font-weight:bold; cursor:pointer;">
                ⏹ 停止
            </button>
        </div>
        <div id="gfStatus" style="font-size:12px; color:#334155; line-height:1.5;">
            待機中（「走行モード開始」で音声有効化・GPS監視・画面スリープ防止を開始）
        </div>
        <div id="gfDistances" style="font-size:11px; color:#475569; margin-top:6px;"></div>
    </div>

    <script>
    const GF_PINS = {pins_json};
    const RESET_MARGIN_M = 100;
    let watchId = null;
    let wakeLock = null;
    let notifiedMap = {{}};

    function calcDistanceMeters(lat1, lon1, lat2, lon2) {{
        const R = 6371000;
        const toRad = (d) => d * Math.PI / 180;
        const dLat = toRad(lat2 - lat1);
        const dLon = toRad(lon2 - lon1);
        const a =
            Math.sin(dLat / 2) * Math.sin(dLat / 2) +
            Math.cos(toRad(lat1)) * Math.cos(toRad(lat2)) *
            Math.sin(dLon / 2) * Math.sin(dLon / 2);
        return R * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
    }}

    function unlockSpeech() {{
        if (!('speechSynthesis' in window)) return;
        window.speechSynthesis.cancel();
        const silent = new SpeechSynthesisUtterance(' ');
        silent.lang = 'ja-JP';
        silent.volume = 0.0;
        window.speechSynthesis.speak(silent);
    }}

    function speakJapanese(text) {{
        if (!('speechSynthesis' in window)) return;
        window.speechSynthesis.cancel();
        const utt = new SpeechSynthesisUtterance(text);
        utt.lang = 'ja-JP';
        utt.rate = 1.0;
        utt.volume = 1.0;
        window.speechSynthesis.speak(utt);
    }}

    async function requestWakeLock() {{
        try {{
            if ('wakeLock' in navigator) {{
                wakeLock = await navigator.wakeLock.request('screen');
            }}
        }} catch (e) {{
            console.log('WakeLock:', e);
        }}
    }}

    function releaseWakeLock() {{
        if (wakeLock) {{
            wakeLock.release().catch(() => {{}});
            wakeLock = null;
        }}
    }}

    async function startDriveMode() {{
        if (!('geolocation' in navigator)) {{
            document.getElementById('gfStatus').innerText = 'この端末はGPSに対応していません。';
            return;
        }}
        unlockSpeech();
        await requestWakeLock();
        notifiedMap = {{}};

        if (watchId !== null) {{
            navigator.geolocation.clearWatch(watchId);
        }}

        document.getElementById('gfStatus').innerText = '📡 GPS監視中（高精度・画面スリープ防止試行中）...';

        watchId = navigator.geolocation.watchPosition(
            (pos) => {{
                const lat = pos.coords.latitude;
                const lng = pos.coords.longitude;
                const acc = Math.round(pos.coords.accuracy || 0);
                const lines = [];

                GF_PINS.forEach((pin) => {{
                    const dist = Math.round(calcDistanceMeters(lat, lng, pin.lat, pin.lng));
                    const statusText = pin.alert_enabled ? `ON(${{pin.radius_m}}m)` : 'OFF';

                    if (pin.alert_enabled) {{
                        if (dist <= pin.radius_m && !notifiedMap[pin.id]) {{
                            notifiedMap[pin.id] = true;
                            speakJapanese(`${{pin.label}}に接近しました。${{pin.voice_memo}}`);
                            lines.push(`🔊 ${{pin.label}}: 約${{dist}}m（読み上げ済）`);
                        }} else if (dist > pin.radius_m + RESET_MARGIN_M && notifiedMap[pin.id]) {{
                            notifiedMap[pin.id] = false;
                            lines.push(`📍 ${{pin.label}}: 約${{dist}}m（再待機）`);
                        }} else {{
                            lines.push(`📍 ${{pin.label}}: 約${{dist}}m [${{statusText}}]`);
                        }}
                    }} else {{
                        lines.push(`⚪ ${{pin.label}}: 約${{dist}}m [OFF]`);
                    }}
                }});

                document.getElementById('gfStatus').innerText =
                    `📡 監視中（誤差約${{acc}}m / WakeLock: ${{wakeLock ? '有効' : '非対応または制限中'}})`;
                document.getElementById('gfDistances').innerHTML = lines.join('<br>');
            }},
            (err) => {{
                document.getElementById('gfStatus').innerText = `⚠️ GPS取得エラー: ${{err.message}}`;
            }},
            {{
                enableHighAccuracy: true,
                maximumAge: 1000,
                timeout: 15000
            }}
        );
    }}

    function stopDriveMode() {{
        if (watchId !== null) {{
            navigator.geolocation.clearWatch(watchId);
            watchId = null;
        }}
        if ('speechSynthesis' in window) {{
            window.speechSynthesis.cancel();
        }}
        releaseWakeLock();
        document.getElementById('gfStatus').innerText = '⏹ 走行モードを停止しました。';
    }}

    document.addEventListener('visibilitychange', async () => {{
        if (document.visibilityState === 'visible' && watchId !== null) {{
            await requestWakeLock();
        }}
    }});
    </script>
    """
    components.html(html, height=195)

# ==========================================
# コアロジック関数
# ==========================================
def generate_google_maps_url(origin_text, dest_text, waypoints):
    base_url = "https://www.google.com/maps/dir/?api=1"
    params = {
        "origin": origin_text.strip(),
        "destination": dest_text.strip(),
        "travelmode": "driving"
    }
    if waypoints:
        wp_str = "|".join([wp["point"].strip() for wp in waypoints if wp.get("point", "").strip()])
        if wp_str:
            params["waypoints"] = wp_str
    return f"{base_url}&{urllib.parse.urlencode(params)}"

def get_active_alerts():
    now = datetime.now()
    return [a for a in st.session_state.alerts if a["expires_at"] > now]

def count_routes_by_region(region_name):
    active = [r for r in st.session_state.routes if r["is_active"]]
    if region_name == "すべて":
        return len(active)
    return len([r for r in active if r.get("region") == region_name])

# ==========================================
# ヘッダー（左：タイトル／右上：小さな「管理者」ボタン）
# ==========================================
col_left, col_right = st.columns([4, 1])

with col_left:
    st.markdown('<span class="mobile-badge">📱 すべてスマホ1台で完結</span>', unsafe_allow_html=True)
    st.markdown("### 🚚 大型車・安全ルート共有")

with col_right:
    st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
    if st.session_state.current_user is None:
        if st.button("🔧 管理者", key="top_admin_btn", use_container_width=True):
            st.session_state.show_admin_login = not st.session_state.show_admin_login
            st.rerun()
    else:
        if st.button("🔧 管理", key="top_admin_btn_in", use_container_width=True):
            st.session_state.active_menu = "mypage"
            st.rerun()

if st.session_state.current_user is None and st.session_state.show_admin_login:
    with st.container(border=True):
        st.markdown("**🔧 管理者ログイン**")
        admin_pass = st.text_input("管理者コード", type="password", placeholder="デモ用: ADMIN2026", key="admin_pass_input")
        c_adm1, c_adm2 = st.columns(2)
        with c_adm1:
            if st.button("管理者として入る", type="primary", use_container_width=True):
                if admin_pass == "ADMIN2026":
                    st.session_state.current_user = {
                        "id": "admin_001",
                        "email": "admin@local",
                        "display_name": "管理者",
                        "vehicle_type": "大型トラック",
                        "role": "admin"
                    }
                    st.session_state.show_admin_login = False
                    st.session_state.active_menu = "mypage"
                    st.rerun()
                else:
                    st.error("管理者コードが違います。（デモ用: ADMIN2026）")
        with c_adm2:
            if st.button("閉じる", use_container_width=True):
                st.session_state.show_admin_login = False
                st.rerun()

st.markdown(
    '<div class="safety-banner">⚠️ 運転中の画面操作・注視は法律で禁止されています。<br>必ず安全な場所に停車してから操作してください。</div>',
    unsafe_allow_html=True
)

# ==========================================
# 画面1：ログイン・新規登録・規約同意画面
# ==========================================
if st.session_state.current_user is None:
    render_truck_hero()
    
    st.markdown("**1. ドライバー情報入力**")
    email = st.text_input("メールアドレス", placeholder="driver@example.com")
    invite_code = st.text_input("招待コード（仲間内パス）", type="password", placeholder="例: TRUCK2026")
    display_name = st.text_input("ニックネーム（画面表示名）", placeholder="例: 千葉の4軸乗り")
    vehicle_type = st.selectbox("主な乗務車種", ["大型トラック", "トレーラー", "中型"])
    
    st.markdown("**2. 利用規約・安全免責への同意（必須）**")
    with st.expander("📄 利用規約・プライバシーポリシー・安全運転免責事項を読む", expanded=False):
        st.markdown("""
        - **運転中の操作厳禁**: 走行中の操作・注視は絶対に行わないでください。
        - **最終確認責任**: 高さ・幅・重量制限および最新の通行止め規制は、現地の標識・誘導員に従い運転者自身の責任で確認してください。
        - **免責事項**: 本アプリのルート情報利用による接触・立ち往生・遅延等の損害について、運営者および投稿者は責任を負いません。
        """)
    
    agreed = st.checkbox("上記の利用規約・プライバシーポリシー・安全運転免責事項（v1.0）に同意します")
    
    if agreed:
        st.markdown("""
        <style>
        div.stButton > button[kind="primary"] {
            background-color: #d9534f !important;
            color: #ffffff !important;
            border: 1.5px solid #b52b27 !important;
            font-weight: bold !important;
        }
        </style>
        """, unsafe_allow_html=True)
        btn_type = "primary"
    else:
        st.markdown("""
        <style>
        div.stButton > button[kind="secondary"] {
            background-color: #ffffff !important;
            color: #334155 !important;
            border: 1.5px solid #cbd5e1 !important;
            font-weight: bold !important;
        }
        </style>
        """, unsafe_allow_html=True)
        btn_type = "secondary"
    
    submitted = st.button("ログイン", type=btn_type, use_container_width=True)
    
    if submitted:
        if not email or not display_name:
            st.error("メールアドレスとニックネームを入力してください。")
        elif invite_code != "TRUCK2026":
            st.error("招待コードが正しくありません。（デモ用コード: TRUCK2026）")
        elif not agreed:
            st.error("利用には規約および安全免責事項への同意が必須です。")
        else:
            user_id = str(uuid.uuid4())
            role = "admin" if "管理" in display_name else "trusted"
            st.session_state.current_user = {
                "id": user_id,
                "email": email,
                "display_name": display_name,
                "vehicle_type": vehicle_type,
                "role": role
            }
            st.session_state.consents.append({
                "user_id": user_id,
                "version": "v1.0",
                "consented_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            })
            st.session_state.active_menu = "search"
            st.rerun()

# ==========================================
# ログイン後のメイン画面
# ==========================================
else:
    user = st.session_state.current_user
    
    active_alerts = get_active_alerts()
    if active_alerts:
        latest = active_alerts[-1]
        rem_mins = int((latest["expires_at"] - datetime.now()).total_seconds() / 60)
        st.warning(f"**【最新規制速報】{latest['type']} {latest['location']}** ：{latest['description']}（あと約{rem_mins}分有効）")

    row1 = st.columns(3)
    for idx, (key, label) in enumerate(NAV_ITEMS[:3]):
        with row1[idx]:
            is_active = (st.session_state.active_menu == key)
            if st.button(label, key=f"nav_{key}", type="primary" if is_active else "secondary", use_container_width=True):
                st.session_state.active_menu = key
                st.rerun()

    row2 = st.columns(2)
    for idx, (key, label) in enumerate(NAV_ITEMS[3:]):
        with row2[idx]:
            is_active = (st.session_state.active_menu == key)
            if st.button(label, key=f"nav_{key}", type="primary" if is_active else "secondary", use_container_width=True):
                st.session_state.active_menu = key
                st.rerun()

    st.divider()
    current_menu = st.session_state.active_menu

    # ------------------------------------------
    # 画面2：ルート検索
    # ------------------------------------------
    if current_menu == "search":
        st.subheader("安全推奨ルートの検索（地域マップ選択）")
        
        counts_map = {r: count_routes_by_region(r) for r in REGIONS}
        render_japan_map_grid(st.session_state.selected_region, counts_map)
        
        btn_cols = st.columns(3)
        for idx, reg in enumerate(["北日本", "東日本", "中日本", "西日本", "南日本", "すべて"]):
            with btn_cols[idx % 3]:
                label = f"{'✅ ' if st.session_state.selected_region == reg else ''}{reg}"
                if st.button(label, key=f"reg_btn_{reg}", use_container_width=True):
                    st.session_state.selected_region = reg
                    st.rerun()
        
        region_choice = st.session_state.selected_region
        active_color = REGION_COLORS.get(region_choice, "#0d6efd")
        
        st.markdown(f"""
        <div class="region-header-box" style="border-left-color:{active_color};">
            <strong>📍 {region_choice} の安全ルート画面</strong><br>
            <span style="font-size:12px; color:#475569;">対象：{REGION_GUIDE[region_choice]}</span>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown(
            '<span class="status-posted">🔵 投稿済みルート</span> ：Googleマップ案内可能　'
            '<span class="status-wanted">🟠 投稿したいルート</span> ：仮ルート確認・情報募集枠',
            unsafe_allow_html=True
        )
        
        with st.expander("🔎 季節・キーワード・車種でさらに絞り込む", expanded=False):
            filter_season = st.selectbox("季節別", SEASONS, index=0)
            origin_query = st.text_input("出発地（自由入力・空欄可）", placeholder="例: 大井ふ頭、八王子IC")
            dest_query = st.text_input("目的地（自由入力・空欄可）", placeholder="例: 横浜町田IC、長野IC")
            filter_status = st.radio("投稿ステータス", ["すべて", "投稿済み", "投稿したい"], horizontal=True)
            filter_vehicle = st.selectbox("車種絞り込み", ["すべて", "大型トラック", "トレーラー", "中型"], index=0)
        
        matched_routes = []
        for r in st.session_state.routes:
            if not r["is_active"]:
                continue
            reg_match = (region_choice == "すべて" or r.get("region") == region_choice)
            sea_match = (filter_season == "すべて" or r.get("season") == filter_season)
            orig_match = (origin_query.strip() in r["origin"]) if origin_query.strip() else True
            dest_match = (dest_query.strip() in r["destination"]) if dest_query.strip() else True
            vehicle_match = (filter_vehicle == "すべて" or filter_vehicle in r["allowed_vehicles"])
            current_st_label = "投稿済み" if r.get("post_status", "posted") == "posted" else "投稿したい"
            st_match = (filter_status == "すべて" or filter_status == current_st_label)
            if reg_match and sea_match and orig_match and dest_match and vehicle_match and st_match:
                matched_routes.append(r)
                    
        st.markdown(f"**表示中：{len(matched_routes)}件**")
        
        if not matched_routes:
            st.info(f"「{region_choice}」にはまだ該当するルートがありません。「➕ ルート登録」から投稿できます。")
        
        for r in matched_routes:
            is_posted = r.get("post_status", "posted") == "posted"
            has_route_endpoints = (
                r["origin"].strip() not in ("", "未指定")
                and r["destination"].strip() not in ("", "未指定")
            )
            with st.container(border=True):
                if is_posted:
                    st.markdown('<span class="status-posted">🔵 投稿済みルート</span>', unsafe_allow_html=True)
                else:
                    st.markdown('<span class="status-wanted">🟠 投稿したいルート（情報募集中）</span>', unsafe_allow_html=True)
                    
                st.markdown(f"#### 🛣️ {r['title']}")
                st.markdown(f"**地域:** `{r.get('region', '未設定')}` ｜ **季節:** `{r.get('season', '通年')}`")
                st.markdown(f"**区間:** `{r['origin']}` → `{r['destination']}`")
                
                tags_html = "".join([f'<span class="tag-badge">{t}</span>' for t in r["tags"]])
                st.markdown(tags_html, unsafe_allow_html=True)
                
                st.caption(f"適合車種: {', '.join(r['allowed_vehicles'])} ｜ 投稿/作成: {r['author_name']} ({r['created_at']})")
                st.markdown(f"**⏰ 時間・天候条件:** {r['time_cond']}")
                st.info(f"**📝 現場メモ:**\n{r['memo']}")

                if r.get("waypoints"):
                    with st.expander(f"📍 経由地ジオフェンス設定（{len(r['waypoints'])}箇所）"):
                        for i, wp in enumerate(r["waypoints"]):
                            wp_label = wp.get("name") or f"経由地{i+1}"
                            st.write(
                                f"- **{wp_label}**: `{wp.get('point','')}` ｜ "
                                f"アラート: **{'ON' if wp.get('alert_enabled', True) else 'OFF'}** ｜ "
                                f"距離: **{wp.get('radius_m', 300)}m**"
                            )
                            if wp.get("voice_memo"):
                                st.caption(f"  読み上げ: {wp['voice_memo']}")
                
                if is_posted and has_route_endpoints:
                    gmap_url = generate_google_maps_url(r["origin"], r["destination"], r["waypoints"])
                    st.link_button(
                        f"🗺️ Googleマップで案内開始（経由地 {len(r['waypoints'])}箇所セット済）",
                        url=gmap_url,
                        type="primary",
                        use_container_width=True
                    )
                    render_geofence_runner(r["id"], r["title"], r.get("waypoints", []))
                elif not is_posted:
                    st.warning("このルートは「投稿したい（情報募集・下書き）」枠です。")
                    if has_route_endpoints:
                        gmap_url = generate_google_maps_url(r["origin"], r["destination"], r["waypoints"])
                        st.link_button(
                            f"🗺️ 仮ルートをGoogleマップで確認（経由地 {len(r['waypoints'])}箇所）",
                            url=gmap_url,
                            use_container_width=True
                        )
                    if r.get("waypoints"):
                        render_geofence_runner(r["id"], r["title"], r.get("waypoints", []))
                else:
                    st.info("出発地・目的地が未入力のため、Googleマップ案内は待機中です。")
                
                with st.expander("🚨 このルートの誤情報・通行不可を通報する"):
                    report_reason = st.text_input("理由（例：工事で高さ制限ができた、大型進入禁止になった）", key=f"rep_{r['id']}")
                    if st.button("運営に報告する", key=f"btn_rep_{r['id']}"):
                        st.session_state.moderation_logs.append({
                            "target_id": r["id"],
                            "target_title": r["title"],
                            "actor": user["display_name"],
                            "action": "通報(report)",
                            "reason": report_reason,
                            "time": datetime.now().strftime("%Y-%m-%d %H:%M")
                        })
                        st.success("通報を受け付けました。")

    # ------------------------------------------
    # 画面3：推奨ルート登録（地点マスタから複数選択可能）
    # ------------------------------------------
    elif current_menu == "add":
        st.subheader("ルートを登録・リクエスト（スマホ完結）")
        default_reg_idx = 1
        if st.session_state.selected_region in REGIONS[1:]:
            default_reg_idx = REGIONS[1:].index(st.session_state.selected_region)

        # フォーム外：経由地をプルダウン選択して何箇所でも追加・削除
        with st.container(border=True):
            st.markdown("**📍 経由地の選択・追加（何箇所でも追加可能）**")
            master_options = [
                f"[{m['region']}] {m['name']} ({m['point']})"
                for m in st.session_state.location_master
            ]
            selected_master_idx = st.selectbox(
                "事前登録済みの地点から選ぶ",
                options=list(range(len(master_options))),
                format_func=lambda i: master_options[i],
                key="master_wp_select"
            )
            if st.button("＋ 選択した地点を経由地に追加", use_container_width=True):
                loc = st.session_state.location_master[selected_master_idx]
                st.session_state.draft_waypoints.append({
                    "name": loc["name"],
                    "point": loc["point"],
                    "memo": loc["name"],
                    "alert_enabled": True,
                    "radius_m": int(loc.get("default_radius_m", 300)),
                    "voice_memo": loc.get("default_voice_memo", f"{loc['name']}に接近しました。")
                })
                st.rerun()

            with st.expander("✏️ 地点マスタにない緯度・経度を手入力で追加"):
                custom_name = st.text_input("地点名", placeholder="例: 〇〇IC出口手前", key="custom_wp_name")
                custom_point = st.text_input("緯度,経度", placeholder="例: 35.6812,139.7671", key="custom_wp_point")
                custom_voice = st.text_input("読み上げメモ", placeholder="例: 出口レーンに注意してください。", key="custom_wp_voice")
                if st.button("手入力地点を追加", key="btn_add_custom_wp"):
                    if parse_lat_lng(custom_point):
                        label = custom_name.strip() or f"経由地{len(st.session_state.draft_waypoints)+1}"
                        st.session_state.draft_waypoints.append({
                            "name": label,
                            "point": custom_point.strip(),
                            "memo": label,
                            "alert_enabled": True,
                            "radius_m": 300,
                            "voice_memo": custom_voice.strip() or f"{label}に接近しました。"
                        })
                        st.rerun()
                    else:
                        st.error("緯度,経度は `35.5450,139.6850` の形式で入力してください。")

            if st.session_state.draft_waypoints:
                st.markdown(f"**追加済みの経由地（{len(st.session_state.draft_waypoints)}箇所・通過順）**")
                remove_idx = None
                for i, wp in enumerate(st.session_state.draft_waypoints):
                    c_info, c_del = st.columns([5, 1])
                    with c_info:
                        st.write(f"{i+1}. **{wp['name']}** (`{wp['point']}`)")
                        wp["alert_enabled"] = st.checkbox(
                            "アラートON",
                            value=bool(wp.get("alert_enabled", True)),
                            key=f"draft_alert_{i}"
                        )
                        wp["radius_m"] = int(st.number_input(
                            "通知距離 (m)",
                            min_value=50,
                            max_value=3000,
                            value=int(wp.get("radius_m", 300)),
                            step=50,
                            key=f"draft_rad_{i}"
                        ))
                        wp["voice_memo"] = st.text_input(
                            "読み上げメモ",
                            value=wp.get("voice_memo", ""),
                            key=f"draft_voice_{i}"
                        )
                    with c_del:
                        if st.button("🗑", key=f"del_wp_{i}"):
                            remove_idx = i
                if remove_idx is not None:
                    st.session_state.draft_waypoints.pop(remove_idx)
                    st.rerun()
            else:
                st.caption("まだ経由地は追加されていません。上のプルダウンから追加してください。")

        with st.form("add_route_form"):
            post_mode = st.radio(
                "登録区分（検索画面での色分けに反映）",
                ["投稿済み（青：推奨ルートとして公開）", "投稿したい（オレンジ：未登録・情報募集枠）"],
                horizontal=True
            )
            r_region = st.selectbox("投稿先の地域", REGIONS[1:], index=default_reg_idx, format_func=lambda r: f"{r}（{REGION_GUIDE[r]}）")
            r_season = st.selectbox("季節別", SEASONS[1:], index=0)
            r_title = st.text_input("ルート名", placeholder="例：〇〇IC〜△△物流センター（住宅街回避ルート）")
            r_orig = st.text_input("出発地（住所・施設名・IC名）", placeholder="例: 千葉県千葉市 千葉ベース")
            r_dest = st.text_input("目的地（住所・施設名・IC名）", placeholder="例: 東京都八王子市 八王子IC")
            r_vehicles = st.multiselect("通行可能な適合車種", ["大型トラック", "トレーラー", "中型"], default=["大型トラック"])
            r_tags = st.multiselect("道路特徴タグ", ["旋回余裕あり", "低架下なし", "全線2車線以上", "夜間推奨", "大型待機場所あり", "狭隘路回避", "冬期注意"])
            r_time = st.text_input("有効時間帯・天候条件", value="24時間OK（積雪時は注意）")
            r_memo = st.text_area("現場メモ・募集内容（必須）", placeholder="例：〇〇交差点の左折は縁石に乗り上げやすいので大回り推奨。")
            
            if st.form_submit_button("検索一覧に反映する", use_container_width=True):
                if not r_title or not r_memo or not r_vehicles:
                    st.error("ルート名、適合車種、現場メモは必須です。")
                else:
                    status_code = "posted" if post_mode.startswith("投稿済み") else "wanted"
                    waypoints_list = [dict(wp) for wp in st.session_state.draft_waypoints]
                        
                    st.session_state.routes.append({
                        "id": f"rt_{str(uuid.uuid4())[:6]}",
                        "post_status": status_code,
                        "region": r_region,
                        "season": r_season,
                        "title": r_title,
                        "origin": r_orig.strip() if r_orig.strip() else "未指定",
                        "destination": r_dest.strip() if r_dest.strip() else "未指定",
                        "allowed_vehicles": r_vehicles,
                        "tags": r_tags,
                        "time_cond": r_time,
                        "memo": r_memo,
                        "waypoints": waypoints_list,
                        "author_name": user["display_name"],
                        "is_active": True,
                        "moderation_status": "approved",
                        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M")
                    })
                    st.session_state.draft_waypoints = []
                    st.session_state.selected_region = r_region
                    st.session_state.last_added_region = r_region
                    st.success(f"「{r_region}」に登録しました！")

        if st.session_state.last_added_region:
            if st.button(f"🔍 「{st.session_state.last_added_region}」の検索一覧で確認する", type="primary", use_container_width=True):
                st.session_state.selected_region = st.session_state.last_added_region
                st.session_state.active_menu = "search"
                st.rerun()

    # ------------------------------------------
    # 画面4：渋滞・通行止め報告
    # ------------------------------------------
    elif current_menu == "alert":
        st.subheader("現場の渋滞・通行止めを報告（スマホ完結）")
        with st.form("alert_form"):
            a_type = st.radio("種別", ["🚗 渋滞", "⛔ 通行止め", "💥 事故", "🚧 車線規制", "❄️ 路面・天候注意"], horizontal=True)
            a_loc = st.text_input("発生場所", placeholder="例：東名下り 厚木IC手前 2km付近")
            a_desc = st.text_area("状況メモ", placeholder="例：大型車の故障で左車線規制中。")
            expire_hours = st.selectbox("自動消去までの有効期限", [1, 2, 3, 6, 12], index=2, format_func=lambda x: f"{x}時間後に自動で非表示にする")
            
            if st.form_submit_button("🚨 仲間にアラートを共有する", use_container_width=True):
                if not a_loc or not a_desc:
                    st.error("発生場所と状況メモを入力してください。")
                else:
                    st.session_state.alerts.append({
                        "id": f"al_{str(uuid.uuid4())[:6]}",
                        "type": a_type,
                        "location": a_loc,
                        "description": a_desc,
                        "expires_at": datetime.now() + timedelta(hours=expire_hours),
                        "reporter": user["display_name"]
                    })
                    st.success("アラートを投稿しました！")
                    st.rerun()
                    
        st.divider()
        st.subheader("現在有効なアラート一覧")
        for a in reversed(get_active_alerts()):
            rem_mins = int((a["expires_at"] - datetime.now()).total_seconds() / 60)
            with st.container(border=True):
                st.markdown(f"**{a['type']} ｜ {a['location']}** （残り約 {rem_mins} 分で自動消去）")
                st.write(a["description"])
                st.caption(f"報告者: {a['reporter']}")

    # ------------------------------------------
    # 画面4.5：使い方
    # ------------------------------------------
    elif current_menu == "guide":
        st.subheader("📱 スマホだけで完結する使い方")
        st.markdown("""
        ### 1. 経由地を選んで登録する方法
        * 「➕ ルート登録」のプルダウンから事前登録済みの地点を選び、**「＋ 選択した地点を経由地に追加」** を押すと何箇所でも追加できます。
        * 追加した地点ごとに、アラートON/OFF・通知距離・読み上げメモを調整できます。

        ### 2. 接近音声案内（ジオフェンス）の使い方
        * 「🔍 ルート検索」のルートカード内にある **「🚦 走行モード開始」** を押すと、音声再生の許可と画面スリープ防止（対応ブラウザ）を試行し、GPS連続監視が始まります。
        """)

    # ------------------------------------------
    # 画面5：マイページ・管理画面
    # ------------------------------------------
    elif current_menu == "mypage":
        st.subheader("マイページ・アカウント管理")
        st.write(f"**ドライバー名:** {user['display_name']} （主乗務: {user['vehicle_type']} / 権限: `{user['role']}`）")
        if st.button("ログアウト"):
            st.session_state.current_user = None
            st.rerun()

        st.divider()
        st.subheader("📍 地点マスタ（経由地プリセット）の追加")
        with st.form("add_master_loc_form"):
            m_region = st.selectbox("地域", REGIONS[1:], index=1)
            m_name = st.text_input("地点名", placeholder="例: 千葉北IC 入口付近")
            m_point = st.text_input("緯度,経度", placeholder="例: 35.6750,140.1320")
            m_radius = st.number_input("既定の通知距離 (m)", min_value=50, max_value=3000, value=300, step=50)
            m_voice = st.text_input("既定の読み上げメモ", placeholder="例: 千葉北IC入口に接近しています。")
            if st.form_submit_button("地点マスタに追加", use_container_width=True):
                if m_name.strip() and parse_lat_lng(m_point):
                    st.session_state.location_master.append({
                        "id": f"loc_{str(uuid.uuid4())[:6]}",
                        "region": m_region,
                        "name": m_name.strip(),
                        "point": m_point.strip(),
                        "default_radius_m": int(m_radius),
                        "default_voice_memo": m_voice.strip() or f"{m_name.strip()}に接近しました。"
                    })
                    st.success("地点マスタに追加しました！")
                    st.rerun()
                else:
                    st.error("地点名と正しい緯度,経度（例: 35.6750,140.1320）を入力してください。")

        st.divider()
        st.subheader("🛡️ 管理者メニュー（UGC・安全管理）")
        for r in st.session_state.routes:
            col_a, col_b = st.columns([3, 1])
            with col_a:
                status_label = "🟢 公開中" if r["is_active"] else "🔴 非公開(停止中)"
                st.write(f"{status_label} [{r.get('region', '-')}] ： {r['title']}")
            with col_b:
                if r["is_active"]:
                    if st.button("非公開化", key=f"ban_{r['id']}"):
                        r["is_active"] = False
                        st.rerun()
                else:
                    if st.button("再公開", key=f"unban_{r['id']}"):
                        r["is_active"] = True
                        st.rerun()
