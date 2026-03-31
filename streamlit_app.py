import streamlit as st
import math

# --- 0. 翻訳対策 & ページ設定 ---
st.set_page_config(page_title="Lカバネリ 算出エンジン Pro", layout="centered")

st.components.v1.html(
    """<script>window.parent.document.documentElement.setAttribute('lang', 'ja');
    window.parent.document.documentElement.setAttribute('class', 'notranslate');</script>""",
    height=0,
)

# --- 1. パスワード認証システム ---
CORRECT_PASSWORD = "430309" 

if "authenticated" not in st.session_state:
    st.session_state.authenticated = False

if not st.session_state.authenticated:
    st.title("🔑 有料会員専用ページ")
    st.write("このページを表示するには、noteで発行されたパスワードを入力してください。")
    password_input = st.text_input("パスワードを入力", type="password")
    if st.button("認証"):
        if password_input == CORRECT_PASSWORD:
            st.session_state.authenticated = True
            st.rerun()
        else:
            st.error("パスワードが正しくありません。")
    st.stop()

# --- 2. 認証後のメインコンテンツ ---

# --- サイドバー（設定・交換率） ---
with st.sidebar:
    st.header("🎰 機種・ホール設定")
    machine_select = "L甲鉄城のカバネリ 海門決戦"
    
    st.divider()
    
    kaba_full_data = {
        "1": {"hit": "1/254.2", "st": "1/422.5", "rate": "97.5%",  "s_val": 422.5, "hit_val": 254.2},
        "2": {"hit": "1/242.3", "st": "1/405.9", "rate": "98.5%",  "s_val": 405.9, "hit_val": 242.3},
        "3": {"hit": "1/239.6", "st": "1/398.7", "rate": "100.8%", "s_val": 398.7, "hit_val": 239.6},
        "4": {"hit": "1/214.0", "st": "1/357.2", "rate": "106.0%", "s_val": 357.2, "hit_val": 214.0},
        "5": {"hit": "1/203.2", "st": "1/332.6", "rate": "111.0%", "s_val": 332.6, "hit_val": 203.2},
        "6": {"hit": "1/195.1", "st": "1/318.5", "rate": "114.9%", "s_val": 318.5, "hit_val": 195.1}
    }

    selected_setting = st.radio("設定選択", ["1", "2", "3", "4", "5", "6"], horizontal=True)
    d = kaba_full_data[selected_setting]
    
    st.markdown(f"**設定 {selected_setting}**")
    st.markdown(f"初当り {d['hit']}")
    st.markdown(f"ST確率 {d['st']}")
    st.markdown(f"機械割 {d['rate']}")
    
    st.divider()
    kashidashi_mai = st.selectbox("貸出枚数 (1kあたり)", [50, 47, 46], index=2)
    koukan_rate = st.number_input("交換率 (1kあたりの枚数)", value=5.2, step=0.1)

st.title(f"🛡️ {machine_select}")

# --- 2. 滞在モード選択 ---
st.subheader("🕵️ 滞在モード選択")
mode_option = st.selectbox("現在の滞在モード", 
    ["通常時 (非短縮)", "リセット時", "短縮 (駆け抜け後)", "短縮 (上位後・有利切断)", "短縮 (上位後・非切断)"])

if mode_option == "通常時 (非短縮)":
    d_target_g, d_target_cycle, d_ty = 996, 6, 630.7
elif mode_option == "リセット時":
    d_target_g, d_target_cycle, d_ty = 596, 4, 577.3
elif mode_option == "短縮 (駆け抜け後)":
    d_target_g, d_target_cycle, d_ty = 596, 4, 614.5
else: 
    # 上位後（切断・非切断共通）の場合も、必ず d_target_cycle を定義する
    d_target_g, d_target_cycle, d_ty = 596, 4, 686.7

is_max_point = st.checkbox("黒煙り（大）等：恩恵発動濃厚")
if is_max_point: d_ty = 1200.0

st.divider()

# --- 3. メイン入力 ---
st.subheader("📍 現在の状況入力")
col1, col2 = st.columns(2)
with col1:
    current_g = st.number_input("現在のハマりG数", value=0, min_value=0)
    current_diff_mai = st.number_input("累計差枚数（2400枚区切りバフ用）", value=0)
    target_g = st.number_input("最大天井G数", value=int(d_target_g))
with col2:
    current_mochi_mai = st.number_input("現在の持ち枚数（投資計算用）", value=0, min_value=0)
    current_cycle = st.number_input("現在の周期", value=1, min_value=1)
    # ↓ここを target_cycle = ... に修正
    target_cycle = st.number_input("最大天井周期", value=int(d_target_cycle))
    final_base = st.number_input("50枚あたりの回転数(G)", value=31.0, step=0.1)

st.divider()
col3, col4 = st.columns(2)
with col3:
    threw_count = st.number_input("スルー回数", value=0, min_value=0)
with col4:
    # ユーザーが直接TYを調整できるように final_exp_out として取得
    final_exp_out = st.number_input("期待獲得枚数(TY)", value=float(d_ty), step=0.1)

# --- 4. 計算ロジック ---
limit_rem_g = max(1, target_g - current_g)

# 【2400枚区切りバフ計算】
next_trigger = ((current_diff_mai // 2400) + 1) * 2400
dist_to_wall = next_trigger - current_diff_mai

if "上位後" in mode_option:
    if "有利切断" in mode_option or current_diff_mai > 0:
        cut_prob = final_exp_out / max(1, dist_to_wall)
        real_ty = final_exp_out + ((2400 - final_exp_out) * min(1.0, cut_prob))
    else:
        real_ty = 577.3
else:
    real_ty = final_exp_out

# 確率計算
weight = {3:1.0, 2:0.75, 1:0.65}.get(threw_count, 0.60)
base_prob = 1 / (d['hit_val'] / weight)

# ↓ここで target_cycle を使うので、上記の入力欄での定義が必要
boost = 20.0 if current_cycle >= target_cycle else (1.05 if current_g <= 150 else 1.25 if current_g <= 300 else 10.0 if current_g > (target_g - 50) else 1.0)
p = base_prob * boost

# 期待収支計算（以下、既存の収支計算へ）

# 期待収支計算
avg_rem_g = (1/p) * (1 - math.pow(1 - p, limit_rem_g)) if p > 0 else limit_rem_g
avg_inv_mai = (avg_rem_g + 25) * (50 / final_base)


# 収支算出（平均値ベース）
avg_real_inv_mai = max(0, avg_inv_mai - current_mochi_mai)
expected_profit = (real_ty * (100 / koukan_rate)) - ((avg_real_inv_mai / kashidashi_mai) * 1000)

# --- 5. 結果表示 ---
st.divider()
if expected_profit >= 0:
    st.success(f"期待収支: ＋{math.floor(expected_profit):,} 円")
else:
    st.error(f"期待収支: {math.floor(expected_profit):,} 円")

res1, res2, res3 = st.columns(3)
with res1: st.metric("天井まで残り", f"{limit_rem_g} G")
with res2: st.metric("平均投資枚数", f"{math.ceil(avg_inv_mai)} 枚")
with res3: st.metric("最大追加投資額", f"{math.ceil(max(0, (limit_rem_g+25)*(50/final_base)-current_mochi_mai)/kashidashi_mai)*1000:,} 円")
