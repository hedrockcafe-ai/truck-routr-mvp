import streamlit as st
from datetime import datetime, timedelta
import urllib.parse
import uuid

# ==========================================
# 初期設定・ページ構成
# ==========================================
st.set_page_config(
    page_title="大型車・トレーラー安全ルート共有（スマホ完結版）",
    page_icon="🚛",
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

# カスタムCSS
st.markdown("""
<style>
.safety-banner {
    background-color: #d9534f;
    color: white;
    padding: 10px;
    border-radius: 6px;
    font-weight: bold;
    text-align: center;
    margin-bottom: 12px;
    font-size: 13px;
    line-height: 1.5;
}
.mobile-badge {
    background-color: #1b5e20;
    color: white;
    padding: 4px 10px;
    border-radius: 999px;
    font-size: 12px;
    font-weight: bold;
    display: inline-block;
    margin-bottom: 6px;
}
.pc-top-right-box {
    background-color: #f4f6f9;
    border: 1px solid #cbd5e1;
    border-left: 4px solid #475569;
    border-radius: 6px;
    padding: 8px 10px;
    font-size: 11px;
    color: #334155;
    line-height: 1.45;
}
.pc-top-right-title {
    font-weight: bold;
    color: #0f172a;
    margin-bottom: 3px;
    font-size: 12px;
}
.truck-hero-card {
    background: linear-gradient(135deg, #e0f2fe 0%, #f8fafc 60%, #fef3c7 100%);
    border: 1px solid #bae6fd;
    border-radius: 14px;
    padding: 14px 16px 8px 16px;
    margin-bottom: 14px;
    text-align: center;
}
.region-header-box {
    background-color: #f8fafc;
    border: 1px solid #cbd5e1;
    border-left: 6px solid #0d6efd;
    border-radius: 6px;
    padding: 10px 14px;
    margin: 8px 0 12px 0;
}
.tag-badge {
    background-color: #e8eef5;
    color: #2c4c6e;
    padding: 3px 8px;
    border-radius: 4px;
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
    border-radius: 4px;
    font-size: 12px;
    font-weight: bold;
    display: inline-block;
    margin-bottom: 6px;
}
.status-wanted {
    background-color: #e67e22;
    color: white;
    padding: 4px 10px;
    border-radius: 4px;
    font-size: 12px;
    font-weight: bold;
    display: inline-block;
    margin-bottom: 6px;
}
</style>
""", unsafe_allow_html=True)

# ==========================================
# イラスト・地図 SVG 描画関数
# ==========================================
def render_truck_hero():
    """最初の画面用のトラックイラストバナー"""
    st.markdown("""
    <div class="truck-hero-card">
        <svg viewBox="0 0 640 165" width="100%" style="max-width:560px; height:auto;" xmlns="http://www.w3.org/2000/svg">
            <!-- 道路 -->
            <rect x="0" y="132" width="640" height="33" rx="6" fill="#334155"/>
            <line x1="20" y1="148" x2="620" y2="148" stroke="#f8fafc" stroke-width="4" stroke-dasharray="24 18"/>
            <!-- 雲 -->
            <ellipse cx="110" cy="34" rx="34" ry="12" fill="#ffffff" opacity="0.9"/>
            <ellipse cx="515" cy="28" rx="40" ry="13" fill="#ffffff" opacity="0.9"/>
            <!-- トレーラー荷台 -->
            <rect x="65" y="42" width="335" height="74" rx="10" fill="#1d6fa5" stroke="#0f172a" stroke-width="3"/>
            <rect x="82" y="58" width="230" height="14" rx="4" fill="#e0f2fe" opacity="0.35"/>
            <text x="232" y="96" text-anchor="middle" fill="#ffffff" font-size="18" font-weight="bold" font-family="sans-serif">SAFE ROUTE</text>
            <!-- 連結部 -->
            <rect x="400" y="96" width="24" height="14" fill="#475569"/>
            <!-- トラクターヘッド（キャブ） -->
            <path d="M424 58 L518 58 Q534 58 542 74 L564 96 Q570 103 570 116 L424 116 Z" fill="#f97316" stroke="#0f172a" stroke-width="3"/>
            <!-- 窓 -->
            <path d="M492 67 L515 67 Q525 67 531 78 L543 90 L492 90 Z" fill="#e0f2fe" stroke="#0f172a" stroke-width="2.5"/>
            <!-- ヘッドライト -->
            <rect x="556" y="101" width="12" height="10" rx="2" fill="#fde047" stroke="#0f172a" stroke-width="2"/>
            <!-- タイヤ -->
            <circle cx="135" cy="126" r="21" fill="#0f172a"/>
            <circle cx="135" cy="126" r="9" fill="#cbd5e1"/>
            <circle cx="205" cy="126" r="21" fill="#0f172a"/>
            <circle cx="205" cy="126" r="9" fill="#cbd5e1"/>
            <circle cx="355" cy="126" r="21" fill="#0f172a"/>
            <circle cx="355" cy="126" r="9" fill="#cbd5e1"/>
            <circle cx="515" cy="126" r="21" fill="#0f172a"/>
            <circle cx="515" cy="126" r="9" fill="#cbd5e1"/>
        </svg>
        <div style="font-size:15px; font-weight:bold; color:#0f172a; margin-top:2px;">
            仲間とつくる大型車・トレーラー安全ルート共有
        </div>
        <div style="font-size:12px; color:#475569;">
            スマホでサッと検索・登録して、そのままGoogleマップへ
        </div>
    </div>
    """, unsafe_allow_html=True)

def render_japan_map_svg(selected_region, counts_map):
    """日本列島のエリア分け地図SVG（文字表示＋選択状態ハイライト）"""
    def fill_color(reg):
        return REGION_COLORS[reg] if selected_region == reg else "#cbd5e1"

    def stroke_width(reg):
        return "3.5" if selected_region == reg else "1.5"

    def text_color(reg):
        return "#ffffff" if selected_region == reg else "#0f172a"

    st.markdown(f"""
    <div style="background:#f8fafc; border:1px solid #cbd5e1; border-radius:12px; padding:10px; margin-bottom:8px;">
        <svg viewBox="0 0 620 220" width="100%" style="height:auto;" xmlns="http://www.w3.org/2000/svg">
            <rect x="0" y="0" width="620" height="220" rx="10" fill="#eef6ff"/>
            <text x="16" y="24" font-size="12" font-weight="bold" fill="#475569" font-family="sans-serif">日本列島エリアマップ（下のボタンで地域を選択）</text>

            <!-- 北日本（北海道・東北） -->
            <path d="M435 22 L530 16 L565 44 L525 78 L462 72 L435 48 Z"
                  fill="{fill_color('北日本')}" stroke="#0f172a" stroke-width="{stroke_width('北日本')}" rx="6"/>
            <path d="M448 82 L505 84 L495 148 L442 142 Z"
                  fill="{fill_color('北日本')}" stroke="#0f172a" stroke-width="{stroke_width('北日本')}" rx="6"/>
            <text x="498" y="54" text-anchor="middle" font-size="13" font-weight="bold" fill="{text_color('北日本')}">北日本 ({counts_map['北日本']})</text>

            <!-- 東日本（関東・甲信越） -->
            <path d="M402 142 L456 144 L468 188 L398 194 Z"
                  fill="{fill_color('東日本')}" stroke="#0f172a" stroke-width="{stroke_width('東日本')}" rx="6"/>
            <text x="433" y="173" text-anchor="middle" font-size="13" font-weight="bold" fill="{text_color('東日本')}">東日本 ({counts_map['東日本']})</text>

            <!-- 中日本（東海・北陸） -->
            <path d="M332 132 L400 138 L396 196 L326 186 Z"
                  fill="{fill_color('中日本')}" stroke="#0f172a" stroke-width="{stroke_width('中日本')}" rx="6"/>
            <text x="362" y="168" text-anchor="middle" font-size="13" font-weight="bold" fill="{text_color('中日本')}">中日本 ({counts_map['中日本']})</text>

            <!-- 西日本（近畿・中国・四国） -->
            <path d="M218 134 L328 132 L324 185 L214 176 Z"
                  fill="{fill_color('西日本')}" stroke="#0f172a" stroke-width="{stroke_width('西日本')}" rx="6"/>
            <path d="M245 184 L305 186 L296 208 L242 204 Z"
                  fill="{fill_color('西日本')}" stroke="#0f172a" stroke-width="{stroke_width('西日本')}" rx="5"/>
            <text x="272" y="162" text-anchor="middle" font-size="13" font-weight="bold" fill="{text_color('西日本')}">西日本 ({counts_map['西日本']})</text>

            <!-- 南日本（九州・沖縄） -->
            <path d="M126 146 L196 144 L184 202 L120 192 Z"
                  fill="{fill_color('南日本')}" stroke="#0f172a" stroke-width="{stroke_width('南日本')}" rx="6"/>
            <rect x="44" y="176" width="56" height="28" rx="5"
                  fill="{fill_color('南日本')}" stroke="#0f172a" stroke-width="{stroke_width('南日本')}"/>
            <text x="156" y="176" text-anchor="middle" font-size="13" font-weight="bold" fill="{text_color('南日本')}">南日本 ({counts_map['南日本']})</text>
            <text x="72" y="194" text-anchor="middle" font-size="10" font-weight="bold" fill="{text_color('南日本')}">沖縄</text>
        </svg>
    </div>
    """, unsafe_allow_html=True)

# ==========================================
# 擬似データベース初期化
# ==========================================
if "db_initialized" not in st.session_state:
    st.session_state.db_initialized = True
    st.session_state.current_user = None
    st.session_state.consents = []
    st.session_state.moderation_logs = []
    st.session_state.selected_region = "東日本"
    
    st.session_state.routes = [
        {
            "id": "rt_001",
            "post_status": "posted",
            "region": "東日本",
            "season": "通年",
            "title": "大井ふ頭〜横浜町田IC（低架下回避・トレーラー推奨）",
            "origin": "東京港 大井ふ頭",
            "destination": "東名 横浜町田IC",
            "allowed_vehicles": ["大型トラック", "トレーラー", "中型"],
            "tags": ["トレーラー旋回余裕あり", "低架下なし", "全線2車線以上"],
            "time_cond": "24時間OK（ただし平日朝7-9時は混み合う）",
            "memo": "標準ナビだと環七の狭い側道に誘導されることがあるため、K7経由で保土ヶ谷バイパスへ抜けるルート。",
            "waypoints": [
                {"point": "35.5450,139.6850", "memo": "大師JCT付近通過"},
                {"point": "35.4920,139.5820", "memo": "保土ヶ谷バイパス合流"}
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
        wp_str = "|".join([wp["point"].strip() for wp in waypoints if wp["point"].strip()])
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
# ヘッダー（左：スマホ完結／右上：PC操作案内）
# ==========================================
col_left, col_right = st.columns([3, 2])

with col_left:
    st.markdown('<span class="mobile-badge">📱 すべてスマホ1台で完結</span>', unsafe_allow_html=True)
    st.markdown("### 🚛 大型車・トレーラー安全ルート共有")

with col_right:
    st.markdown("""
    <div class="pc-top-right-box">
        <div class="pc-top-right-title">💻 PCでの操作（右上配置）</div>
        ・Googleマップ右クリック（Mac2本指）で座標コピー<br>
        ・登録/検索はスマホと同じ画面で操作可能<br>
        ・実走行のナビ案内はスマホ推奨
    </div>
    """, unsafe_allow_html=True)

# ==========================================
# 常時表示：安全運転警告バナー
# ==========================================
st.markdown(
    '<div class="safety-banner">⚠️ 運転中の画面操作・注視は法律で禁止されています。<br>必ず安全な場所に停車してから操作してください。</div>',
    unsafe_allow_html=True
)

# ==========================================
# 画面1：ログイン・新規登録・規約同意画面
# ==========================================
if st.session_state.current_user is None:
    render_truck_hero()
    
    with st.form("login_form"):
        st.markdown("**1. ドライバー情報入力**")
        email = st.text_input("メールアドレス", placeholder="driver@example.com")
        invite_code = st.text_input("招待コード（仲間内パス）", type="password", placeholder="例: TRUCK2026")
        display_name = st.text_input("ニックネーム（画面表示名）", placeholder="例: 千葉の4軸乗り")
        vehicle_type = st.selectbox("主な乗務車種", ["トレーラー", "大型トラック", "中型"])
        
        st.markdown("**2. 利用規約・安全免責への同意（必須）**")
        with st.expander("📄 利用規約・プライバシーポリシー・安全運転免責事項を読む", expanded=False):
            st.markdown("""
            - **運転中の操作厳禁**: 走行中の操作・注視は絶対に行わないでください。
            - **最終確認責任**: 高さ・幅・重量制限および最新の通行止め規制は、現地の標識・誘導員に従い運転者自身の責任で確認してください。
            - **免責事項**: 本アプリのルート情報利用による接触・立ち往生・遅延等の損害について、運営者および投稿者は責任を負いません。
            """)
        
        agreed = st.checkbox("上記の利用規約・プライバシーポリシー・安全運転免責事項（v1.0）に同意します")
        submitted = st.form_submit_button("同意してスマホで開始する", use_container_width=True)
        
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

    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "🔍 ルート検索",
        "➕ ルート登録",
        "🚨 渋滞・規制報告",
        "📱 使い方",
        "⚙️ マイページ・管理"
    ])

    # ------------------------------------------
    # 画面2：ルート検索（地図表示＋地域選択ボタン）
    # ------------------------------------------
    with tab1:
        st.subheader("安全推奨ルートの検索（地域マップ選択）")
        
        counts_map = {r: count_routes_by_region(r) for r in REGIONS}
        render_japan_map_svg(st.session_state.selected_region, counts_map)
        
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
            '<span class="status-wanted">🟠 投稿したいルート</span> ：未登録・情報募集枠',
            unsafe_allow_html=True
        )
        
        with st.expander("🔎 季節・キーワード・車種でさらに絞り込む", expanded=False):
            filter_season = st.selectbox("季節別", SEASONS, index=0)
            origin_query = st.text_input("出発地（自由入力・空欄可）", placeholder="例: 大井ふ頭、八王子IC")
            dest_query = st.text_input("目的地（自由入力・空欄可）", placeholder="例: 横浜町田IC、長野IC")
            filter_status = st.radio(
                "投稿ステータス",
                ["すべて", "投稿済み", "投稿したい"],
                horizontal=True
            )
            filter_vehicle = st.selectbox(
                "車種絞り込み",
                ["すべて", "トレーラー", "大型トラック", "中型"],
                index=0
            )
        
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
            st.info(f"「{region_choice}」にはまだ該当するルートがありません。「➕ ルート登録」タブを開くと、最初から「{region_choice}」が選ばれた状態で投稿できます。")
        
        for r in matched_routes:
            is_posted = r.get("post_status", "posted") == "posted"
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
                
                if is_posted and (r["origin"].strip() and r["destination"].strip()):
                    gmap_url = generate_google_maps_url(r["origin"], r["destination"], r["waypoints"])
                    st.link_button(
                        f"🗺️ Googleマップで案内開始（経由地 {len(r['waypoints'])}箇所セット済）",
                        url=gmap_url,
                        type="primary",
                        use_container_width=True
                    )
                else:
                    st.warning("このルートはまだ登録前（「投稿したい」枠）です。知見がある場合は「➕ ルート登録」タブから本登録してください。")
                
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
                        st.success("通報を受け付けました。管理者が確認し必要に応じて非公開化します。")

    # ------------------------------------------
    # 画面3：推奨ルート登録
    # ------------------------------------------
    with tab2:
        st.subheader("ルートを登録・リクエスト（スマホ完結）")
        default_reg_idx = 1
        if st.session_state.selected_region in REGIONS[1:]:
            default_reg_idx = REGIONS[1:].index(st.session_state.selected_region)
            
        with st.form("add_route_form"):
            post_mode = st.radio(
                "登録区分（検索画面での色分けに反映）",
                ["投稿済み（青：推奨ルートとして公開）", "投稿したい（オレンジ：未登録・情報募集枠）"],
                horizontal=True
            )
            r_region = st.selectbox(
                "投稿先の地域",
                REGIONS[1:],
                index=default_reg_idx,
                format_func=lambda r: f"{r}（{REGION_GUIDE[r]}）"
            )
            r_season = st.selectbox("季節別", SEASONS[1:], index=0)
            r_title = st.text_input("ルート名", placeholder="例：〇〇IC〜△△物流センター（住宅街回避ルート）")
            r_orig = st.text_input("出発地（住所・施設名・IC名）", placeholder="例: 千葉県千葉市 千葉ベース")
            r_dest = st.text_input("目的地（住所・施設名・IC名）", placeholder="例: 東京都八王子市 八王子IC")
            r_vehicles = st.multiselect("通行可能な適合車種", ["トレーラー", "大型トラック", "中型"], default=["大型トラック", "トレーラー"])
            r_tags = st.multiselect("道路特徴タグ", ["トレーラー旋回余裕あり", "低架下なし", "全線2車線以上", "夜間推奨", "大型待機場所あり", "狭隘路回避", "冬期注意"])
            r_time = st.text_input("有効時間帯・天候条件", value="24時間OK（積雪時は注意）")
            st.markdown("**経由地（スマホのGoogleマップでPINを立ててコピーした緯度,経度を貼り付け）**")
            wp1 = st.text_input("経由地1（通過順1番目・緯度,経度）", placeholder="例: 35.5450,139.6850")
            wp2 = st.text_input("経由地2（通過順2番目・必要な場合のみ）", placeholder="例: 35.4920,139.5820")
            r_memo = st.text_area("現場メモ・募集内容（必須）", placeholder="例：〇〇交差点の左折は縁石に乗り上げやすいので大回り推奨。")
            
            if st.form_submit_button("検索一覧に反映する", use_container_width=True):
                if not r_title or not r_memo or not r_vehicles:
                    st.error("ルート名、適合車種、現場メモは必須です。")
                else:
                    status_code = "posted" if post_mode.startswith("投稿済み") else "wanted"
                    waypoints_list = []
                    if wp1.strip():
                        waypoints_list.append({"point": wp1.strip(), "memo": "指定経由地1"})
                    if wp2.strip():
                        waypoints_list.append({"point": wp2.strip(), "memo": "指定経由地2"})
                        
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
                    st.session_state.selected_region = r_region
                    st.success(f"「{r_region}」の画面に登録しました！「🔍 ルート検索」タブで確認できます。")

    # ------------------------------------------
    # 画面4：渋滞・通行止め報告
    # ------------------------------------------
    with tab3:
        st.subheader("現場の渋滞・通行止めを報告（スマホ完結）")
        with st.form("alert_form"):
            a_type = st.radio("種別", ["🚗 渋滞", "⛔ 通行止め", "💥 事故", "🚧 車線規制", "❄️ 路面・天候注意"], horizontal=True)
            a_loc = st.text_input("発生場所", placeholder="例：東名下り 厚木IC手前 2km付近")
            a_desc = st.text_area("状況メモ", placeholder="例：大型車の故障で左車線規制中。通過に20分程度かかります。")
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
    with tab4:
        st.subheader("📱 スマホだけで完結する使い方")
        st.markdown("""
        ### 1. 地図から地域を選ぶ方法
        * 「🔍 ルート検索」の日本列島マップの下にあるボタン（北日本／東日本／中日本／西日本／南日本／すべて）を押すと、その地域に切り替わります。

        ### 2. Googleマップから「経由地（緯度,経度）」を取る手順
        1. Googleマップで通らせたい道路や交差点を**長押し**して赤いピンを立てます。
        2. 下のメニューを引き上げ、`35.5450..., 139.6850...` の数字をコピーします。
        3. 「➕ ルート登録」の経由地欄に貼り付けて公開します。
        """)

    # ------------------------------------------
    # 画面5：マイページ・管理画面
    # ------------------------------------------
    with tab5:
        st.subheader("マイページ・アカウント管理")
        st.write(f"**ドライバー名:** {user['display_name']} （主乗務: {user['vehicle_type']} / 権限: `{user['role']}`）")
        if st.button("ログアウト"):
            st.session_state.current_user = None
            st.rerun()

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
