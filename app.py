# -*- coding: utf-8 -*-
"""
外卖骑手权益保障预警系统 —— 成品大屏
用途：读取 2 号位数学同学产出的词频表与聚类表，渲染真实词云图和聚类散点图。
数据：data/词云词频表.csv、data/聚类散点表.csv、data/岗位聚类结果.csv、data/投诉聚类结果.csv
配色：深色科技蓝大屏风格（背景 #020A18 → #081A38，主色 #00E5FF）
运行：streamlit run app.py
"""

import os
import pandas as pd
import streamlit as st
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from wordcloud import WordCloud

# 中文字体：避免散点图标题/坐标轴/图例显示成方块
# 部署版字体随项目打包，走相对路径，云端沙箱同样能加载
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CN_FONT = os.path.join(BASE_DIR, "fonts", "simhei.ttf")
if not os.path.exists(CN_FONT):
    CN_FONT = r"C:\Windows\Fonts\msyh.ttc"  # 本机兜底
if os.path.exists(CN_FONT):
    font_manager.fontManager.addfont(CN_FONT)
    plt.rcParams["font.sans-serif"] = ["SimHei", "Microsoft YaHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

# ---------- 页面基础配置 ----------
st.set_page_config(
    page_title="外卖骑手权益保障预警系统",
    page_icon="🛵",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ---------- 全局样式：科技蓝大屏 ----------
st.markdown(
    """
    <style>
        .stApp {
            background: linear-gradient(180deg, #020A18 0%, #081A38 55%, #04101F 100%);
        }
        .block-container {
            padding-top: 1.6rem;
            padding-bottom: 2rem;
        }
        .dash-title { text-align: center; padding: 0.6rem 0 0.2rem 0; }
        .dash-title h1 {
            font-size: 2.35rem;
            font-weight: 700;
            letter-spacing: 2px;
            margin: 0;
            color: #7DD8FF;
            text-shadow: 0 0 24px rgba(0, 229, 255, 0.25);
        }
        @supports (-webkit-background-clip: text) {
            .dash-title h1 {
                background: linear-gradient(90deg, #38BDF8, #00E5FF, #7FA8D9);
                -webkit-background-clip: text;
                -webkit-text-fill-color: transparent;
            }
        }
        .dash-subtitle {
            text-align: center;
            color: #7FA8D9;
            font-size: 0.95rem;
            letter-spacing: 1px;
            margin-top: 0.3rem;
        }
        .dash-divider {
            height: 1px;
            margin: 0.9rem auto 1.1rem auto;
            width: 88%;
            background: linear-gradient(90deg, transparent, #14335F, transparent);
        }
        .metric-row {
            display: flex;
            gap: 1rem;
            justify-content: center;
            margin-bottom: 1.2rem;
        }
        .metric-card {
            flex: 1;
            max-width: 240px;
            background: linear-gradient(160deg, rgba(10,28,56,0.72), rgba(5,16,36,0.78));
            border: 1px solid #14335F;
            border-radius: 12px;
            padding: 0.9rem 1rem;
            text-align: center;
        }
        .metric-value {
            color: #00E5FF;
            font-size: 1.9rem;
            font-weight: 700;
            line-height: 1.1;
        }
        .metric-label {
            color: #7FA8D9;
            font-size: 0.85rem;
            margin-top: 0.3rem;
        }
        .chart-card {
            background: linear-gradient(160deg, rgba(10,28,56,0.72), rgba(5,16,36,0.78));
            border: 1px solid #14335F;
            border-radius: 12px;
            padding: 1rem 1.1rem 1.1rem 1.1rem;
            height: 100%;
        }
        .card-head {
            display: flex;
            align-items: center;
            gap: 0.6rem;
            margin-bottom: 0.6rem;
        }
        .card-dot {
            width: 9px;
            height: 9px;
            border-radius: 50%;
            background: #00E5FF;
            box-shadow: 0 0 10px #00E5FF;
        }
        .card-title {
            color: #E8F4FF;
            font-size: 1.1rem;
            font-weight: 600;
            letter-spacing: 0.5px;
        }
        .card-tag {
            margin-left: auto;
            color: #00FFA8;
            font-size: 0.78rem;
            border: 1px solid rgba(0, 255, 168, 0.35);
            border-radius: 20px;
            padding: 0.12rem 0.6rem;
        }
        .footer-note {
            text-align: center;
            color: #4E6E96;
            font-size: 0.78rem;
            margin-top: 1.4rem;
        }
        .risk-panel {
            background: linear-gradient(160deg, rgba(10,28,56,0.72), rgba(5,16,36,0.78));
            border: 1px solid #14335F;
            border-radius: 12px;
            padding: 1rem 1.2rem 1.2rem 1.2rem;
            margin-top: 1.4rem;
        }
        .risk-title {
            color: #E8F4FF;
            font-size: 1.1rem;
            font-weight: 600;
            letter-spacing: 0.5px;
            text-align: center;
            margin-bottom: 0.8rem;
        }
        .risk-hint {
            color: #7FA8D9;
            font-size: 0.82rem;
            text-align: center;
            margin-bottom: 0.6rem;
        }
        div[data-testid="stRadio"] label {
            color: #9FC4EC !important;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------- 数据加载 ----------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")


@st.cache_data
def load_data():
    freq = pd.read_csv(os.path.join(DATA_DIR, "词云词频表.csv"), encoding="utf-8-sig")
    scatter = pd.read_csv(os.path.join(DATA_DIR, "聚类散点表.csv"), encoding="utf-8-sig")
    jobs = pd.read_csv(os.path.join(DATA_DIR, "岗位聚类结果.csv"), encoding="utf-8-sig")
    complaints = pd.read_csv(os.path.join(DATA_DIR, "投诉聚类结果.csv"), encoding="utf-8-sig")
    return freq, scatter, jobs, complaints


freq, scatter, jobs, complaints = load_data()

# ---------- 标题区 ----------
st.markdown(
    """
    <div class="dash-title">
        <h1>外卖骑手权益保障预警系统</h1>
    </div>
    <div class="dash-subtitle">收入波动监测 · 就业稳定性分析 · 离职风险预警</div>
    <div class="dash-divider"></div>
    """,
    unsafe_allow_html=True,
)

# ---------- 顶部指标卡 ----------
n_complaints = len(complaints)
n_jobs = len(jobs)
high_risk = int((complaints["风险等级"] == "高风险").sum())
high_pct = high_risk / n_complaints * 100 if n_complaints else 0
n_keywords = len(freq)

st.markdown(
    f"""
    <div class="metric-row">
        <div class="metric-card"><div class="metric-value">{n_complaints:,}</div><div class="metric-label">投诉样本量</div></div>
        <div class="metric-card"><div class="metric-value">{high_pct:.1f}%</div><div class="metric-label">高风险占比</div></div>
        <div class="metric-card"><div class="metric-value">{n_jobs:,}</div><div class="metric-label">招聘岗位数</div></div>
        <div class="metric-card"><div class="metric-value">{n_keywords}</div><div class="metric-label">高频关键词</div></div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ---------- 散点数据类型切换 ----------
line = st.radio(
    "散点图数据线",
    ["投诉风险分群", "岗位类型分群"],
    horizontal=True,
    label_visibility="collapsed",
)

# ---------- 两个图表 ----------
left, right = st.columns(2, gap="large")

with left:
    st.markdown(
        """
        <div class="chart-card">
            <div class="card-head">
                <span class="card-dot"></span>
                <span class="card-title">词云图 · 高频诉求关键词</span>
                <span class="card-tag">实时生成</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    # 词频字典
    freq_dict = dict(zip(freq["关键词"].astype(str), freq["词频"].astype(int)))
    font_path = CN_FONT  # 用上面已确定的中文字体路径
    wc_kwargs = dict(
        width=760,
        height=460,
        background_color="rgba(0,0,0,0)",
        mode="RGBA",
        colormap="Blues",
        max_words=80,
        prefer_horizontal=0.9,
        min_font_size=10,
    )
    if os.path.exists(font_path):
        wc_kwargs["font_path"] = font_path
    wc = WordCloud(**wc_kwargs).generate_from_frequencies(freq_dict)
    fig_wc, ax = plt.subplots(figsize=(9.5, 5.75))
    fig_wc.patch.set_alpha(0)
    ax.imshow(wc, interpolation="bilinear")
    ax.axis("off")
    plt.tight_layout(pad=0)
    st.pyplot(fig_wc, use_container_width=True)

with right:
    if line == "投诉风险分群":
        st.markdown(
            """
            <div class="chart-card">
                <div class="card-head">
                    <span class="card-dot"></span>
                    <span class="card-title">聚类散点图 · 投诉风险分群</span>
                    <span class="card-tag">风险分层</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        plot_df = scatter
        color_col = "风险等级"
        color_map = {"高风险": "#FF6B8B", "低风险": "#4ECDE6"}
        title_text = "投诉聚类散点图 · 风险分群"
    else:
        st.markdown(
            """
            <div class="chart-card">
                <div class="card-head">
                    <span class="card-dot"></span>
                    <span class="card-title">聚类散点图 · 岗位类型分群</span>
                    <span class="card-tag">岗位聚类</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        plot_df = jobs
        color_col = "聚类簇"
        palette = ["#00E5FF", "#FF6B8B", "#00FFA8", "#FFC940", "#7F77DD", "#D4537E"]
        color_map = {c: palette[i % len(palette)] for i, c in enumerate(sorted(plot_df[color_col].unique()))}
        title_text = "岗位聚类散点图 · 岗位类型分群"

    fig_sc, ax_sc = plt.subplots(figsize=(9.5, 6.6))
    fig_sc.patch.set_facecolor("#081A38")
    ax_sc.set_facecolor("#081A38")
    groups = sorted(plot_df[color_col].unique())
    for g in groups:
        sub = plot_df[plot_df[color_col] == g]
        ax_sc.scatter(
            sub["PCA_X"], sub["PCA_Y"],
            c=color_map.get(g, "#00E5FF"),
            s=22, alpha=0.72,
            edgecolors="none",
            label=str(g),
        )
    ax_sc.set_title(title_text, color="#E8F4FF", fontsize=14, pad=12)
    ax_sc.set_xlabel("PCA 成分1", color="#7FA8D9", fontsize=11)
    ax_sc.set_ylabel("PCA 成分2", color="#7FA8D9", fontsize=11)
    ax_sc.tick_params(colors="#7FA8D9", labelsize=10)
    for spine in ax_sc.spines.values():
        spine.set_color("#14335F")
    ax_sc.grid(True, color="#14335F", alpha=0.5, linewidth=0.5)
    leg = ax_sc.legend(
        loc="upper right",
        facecolor="#0A1C38",
        edgecolor="#14335F",
        labelcolor="#E8F4FF",
        fontsize=10,
        framealpha=0.85,
    )
    plt.tight_layout()
    st.pyplot(fig_sc, use_container_width=True)

# ---------- 骑手流失风险评估交互区 ----------
st.markdown(
    """
    <div class="risk-panel">
        <div class="risk-title">🩺 骑手流失风险评估</div>
        <div class="risk-hint">拖动下方滑块录入该骑手的实际情况，点击按钮生成风险提示</div>
    </div>
    """,
    unsafe_allow_html=True,
)

r1, r2, r3 = st.columns(3)
with r1:
    online_hours = st.slider("骑手日均在线时长（小时）", 0.0, 16.0, 8.0, 0.5)
with r2:
    fine_count = st.slider("近一个月被罚款/扣款次数", 0, 15, 2, 1)
with r3:
    social_freq = st.slider("投诉文本含「社保」相关词的频次", 0, 50, 5, 1)

if st.button("🚨 点击生成风险评估", use_container_width=True):
    if online_hours > 12 or fine_count > 3:
        st.error("🚨 红色预警：该骑手属于高风险流失群体！建议工会立刻进行电话干预与心理疏导。")
    else:
        st.success("✅ 绿色安全：该骑手当前状态稳定。")

st.markdown(
    """
    <div class="footer-note">数据来源：黑猫投诉 / 招聘平台公开数据 </div>
    """,
    unsafe_allow_html=True,
)
