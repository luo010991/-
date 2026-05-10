import streamlit as st
import math
import pandas as pd
import plotly.graph_objects as go

# ── 頁面設定 ──────────────────────────────────────────────
st.set_page_config(
    page_title="高拋低吸 解套策略試算",
    page_icon="📈",
    layout="centered"
)

st.markdown("""
<style>
    .metric-card {
        background: #f8f9fa;
        border-radius: 10px;
        padding: 16px 20px;
        text-align: left;
    }
    .metric-label { font-size: 12px; color: #888; margin-bottom: 4px; }
    .metric-value { font-size: 22px; font-weight: 600; color: #1a1a1a; }
    .metric-value.pos { color: #0f6e56; }
    .metric-value.neg { color: #c0392b; }
    .metric-value.warn { color: #b7690a; }
    .status-box {
        border-radius: 8px;
        padding: 12px 16px;
        font-size: 14px;
        margin-top: 8px;
    }
    h1 { font-size: 24px !important; }
    hr { margin: 1.2rem 0; }
</style>
""", unsafe_allow_html=True)

# ── 標題 ──────────────────────────────────────────────────
st.title("📈 高拋低吸 解套策略試算工具")
st.caption("波段操作攤平計算機 — 快速評估拋出再買回後的成本變化")
st.divider()

# ── 左右欄控制項 ──────────────────────────────────────────
col_l, col_r = st.columns(2)

with col_l:
    shares = st.number_input("持有股數", min_value=1, max_value=10000, value=10, step=1)
    cost_price = st.number_input("進場成本價（元）", min_value=1, max_value=5000, value=518, step=1)
    sell_price = st.number_input("目前市價 / 賣出價（元）", min_value=1, max_value=5000, value=441, step=1)

with col_r:
    buyback_price = st.number_input("預計低點買回價（元）", min_value=1, max_value=5000, value=400, step=1)
    ratio = st.slider("賣出比例（%）", min_value=10, max_value=90, value=50, step=10,
                      help="賣出現有持股的百分比")
    fee_rate = st.number_input("手續費率（%，單邊）", min_value=0.0, max_value=1.0,
                                value=0.1425, step=0.01, format="%.4f",
                                help="台股券商手續費，預設 0.1425%")

st.divider()

# ── 核心計算 ──────────────────────────────────────────────
sell_shares     = math.floor(shares * ratio / 100)
keep_shares     = shares - sell_shares
recovered_gross = sell_price * sell_shares
sell_fee        = math.ceil(recovered_gross * fee_rate / 100)
sell_tax        = math.ceil(recovered_gross * 0.003)        # 證交稅 0.3%
recovered_net   = recovered_gross - sell_fee - sell_tax

buy_fee         = math.ceil(buyback_price * fee_rate / 100)  # 每股手續費
rebought        = math.floor(recovered_net / (buyback_price + buy_fee)) if (buyback_price + buy_fee) > 0 else 0
total_new_shares = keep_shares + rebought

keep_cost       = cost_price * keep_shares
buy_total       = (buyback_price + buy_fee) * rebought
new_avg         = round((keep_cost + buy_total) / total_new_shares) if total_new_shares > 0 else cost_price
saving          = cost_price - new_avg
total_cost      = cost_price * shares

# ── 摘要指標卡 ────────────────────────────────────────────
st.subheader("📊 操作結果試算")
c1, c2, c3, c4 = st.columns(4)

c1.metric("原始總成本", f"{total_cost:,} 元")
c2.metric("賣出回收淨額", f"{recovered_net:,} 元",
          delta=f"-{sell_fee + sell_tax} 元（稅費）", delta_color="inverse")
c3.metric("買回股數", f"{rebought} 股")
c4.metric("新平均成本", f"{new_avg} 元",
          delta=f"{'-' if saving >= 0 else '+'}{abs(saving)} 元",
          delta_color="normal" if saving >= 0 else "inverse")

c5, c6, c7, c8 = st.columns(4)
c5.metric("持股數變化", f"{shares} → {total_new_shares} 股")
c6.metric("解套門檻降低", f"{saving} 元" if saving >= 0 else f"↑ {abs(saving)} 元（成本上升）")
c7.metric("賣出手續費＋稅", f"{sell_fee + sell_tax:,} 元")
c8.metric("賣出股數", f"{sell_shares} 股（{ratio}%）")

# ── 狀態提示 ──────────────────────────────────────────────
if buyback_price >= sell_price:
    st.error("⚠️ 買回價 ≥ 賣出價，策略無效，請調低買回價。")
elif saving <= 0:
    st.warning("⚠️ 目前設定未能降低平均成本，建議調整賣出比例或買回價格。")
else:
    st.success(
        f"✅ 策略有效：平均成本從 **{cost_price} 元** 降至 **{new_avg} 元**，"
        f"解套門檻降低 **{saving} 元**。記得設好停損！"
    )

st.divider()

# ── 情境分析表格 ──────────────────────────────────────────
st.subheader("🎯 不同目標賣出價獲利試算")

targets = sorted(set(round(v) for v in [
    new_avg + 20, new_avg + 40, new_avg + 60,
    cost_price, cost_price + 30, cost_price + 60
]))

rows = []
for t in targets:
    diff   = t - new_avg
    profit = diff * total_new_shares
    rate   = diff / new_avg * 100
    if diff < 0:
        tag = "🔴 虧損"
    elif t < cost_price:
        tag = "🟡 接近解套"
    else:
        tag = "🟢 解套獲利"
    rows.append({
        "目標賣出價（元）": t,
        "距新成本（元）": f"{'+' if diff >= 0 else ''}{diff}",
        "預估獲利（元）": f"{'+' if profit >= 0 else ''}{profit:,}",
        "報酬率（%）": f"{rate:+.1f}%",
        "評估": tag
    })

df = pd.DataFrame(rows)
st.dataframe(df, use_container_width=True, hide_index=True)

st.divider()

# ── 成本比較圖 ────────────────────────────────────────────
st.subheader("📉 成本與目標價視覺化")

fig = go.Figure()

# 原始成本線
fig.add_hline(y=cost_price, line_dash="dash", line_color="#E24B4A",
              annotation_text=f"原始成本 {cost_price} 元",
              annotation_position="right")

# 新平均成本線
fig.add_hline(y=new_avg, line_dash="dash", line_color="#1D9E75",
              annotation_text=f"新平均成本 {new_avg} 元",
              annotation_position="right")

# 目標賣出價散點
colors = ["#E24B4A" if t < new_avg else "#BA7517" if t < cost_price else "#1D9E75"
          for t in targets]
profits = [(t - new_avg) * total_new_shares for t in targets]

fig.add_trace(go.Bar(
    x=[f"{t} 元" for t in targets],
    y=profits,
    marker_color=colors,
    text=[f"{p:+,} 元" for p in profits],
    textposition="outside",
    name="預估獲利"
))

fig.update_layout(
    title="各目標賣出價預估獲利",
    xaxis_title="目標賣出價",
    yaxis_title="預估獲利（元）",
    plot_bgcolor="white",
    paper_bgcolor="white",
    font=dict(size=13),
    height=380,
    showlegend=False,
    margin=dict(t=50, b=60, l=60, r=120)
)
fig.update_xaxes(showgrid=False)
fig.update_yaxes(showgrid=True, gridcolor="#f0f0f0", zeroline=True, zerolinecolor="#ccc")

st.plotly_chart(fig, use_container_width=True)

# ── 免責聲明 ──────────────────────────────────────────────
st.divider()
st.caption(
    "⚠️ 本工具僅供技術面試算參考，不構成任何投資建議。"
    "股市有風險，投資需謹慎，請依個人風險承受度自行判斷。"
)
