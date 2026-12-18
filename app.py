# -*- coding: utf-8 -*-
"""
外卖骑手权益保障预警系统
页面：总览大屏 / 画像下钻 / 筛选查询 / 预警列表 / 数据导出
数据：data/ 下四份 CSV，系统只读，不改写原始文件。
运行：streamlit run app.py
"""

import os
import html
import math
import re
import inspect
from collections import Counter

import pandas as pd
import streamlit as st
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from wordcloud import WordCloud

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
CN_FONT = os.path.join(BASE_DIR, "fonts", "simhei.ttf")
if not os.path.exists(CN_FONT):
    CN_FONT = r"C:\Windows\Fonts\msyh.ttc"
if os.path.exists(CN_FONT):
    font_manager.fontManager.addfont(CN_FONT)
    plt.rcParams["font.sans-serif"] = ["SimHei", "Microsoft YaHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

st.set_page_config(
    page_title="外卖骑手权益保障预警系统",
    page_icon="🛵",
    layout="wide",
    initial_sidebar_state="collapsed",
)


def width_kw():
    """兼容新旧 Streamlit：新版用 width='stretch'，旧版用 use_container_width。"""
    if "width" in inspect.signature(st.pyplot).parameters:
        return {"width": "stretch"}
    return {"use_container_width": True}

st.markdown(
    """
    <style>
        .stApp { background: linear-gradient(180deg, #020A18 0%, #081A38 55%, #04101F 100%); }
        .block-container { padding-top: 1.2rem; padding-bottom: 2rem; }
        .dash-title { text-align: center; padding: 0.5rem 0 0.2rem 0; }
        .dash-title h1 {
            font-size: 2.3rem; font-weight: 700; letter-spacing: 2px; margin: 0;
            color: #7DD8FF; text-shadow: 0 0 24px rgba(0, 229, 255, 0.25);
        }
        @supports (-webkit-background-clip: text) {
            .dash-title h1 {
                background: linear-gradient(90deg, #38BDF8, #00E5FF, #7FA8D9);
                -webkit-background-clip: text; -webkit-text-fill-color: transparent;
            }
        }
        .dash-subtitle { text-align: center; color: #7FA8D9; font-size: 0.92rem; letter-spacing: 1px; margin-top: 0.3rem; }
        .dash-divider { height: 1px; margin: 0.8rem auto 0.6rem auto; width: 88%;
            background: linear-gradient(90deg, transparent, #14335F, transparent); }
        .nav-bar { display: flex; gap: 0.45rem; justify-content: center; flex-wrap: wrap; margin: 0 auto 1.2rem auto; }
        .nav-item {
            color: #9FC4EC; text-decoration: none; font-size: 0.9rem; padding: 0.42rem 1.1rem;
            border: 1px solid #14335F; border-radius: 20px;
            background: rgba(10, 28, 56, 0.6);
        }
        .nav-item:hover { color: #E8F4FF; border-color: #00E5FF; }
        .nav-item.active { color: #02101F; background: #00E5FF; border-color: #00E5FF; font-weight: 600; }
        .metric-row { display: flex; gap: 1rem; justify-content: center; margin-bottom: 1rem; }
        .metric-card { flex: 1; max-width: 240px;
            background: linear-gradient(160deg, rgba(10,28,56,0.72), rgba(5,16,36,0.78));
            border: 1px solid #14335F; border-radius: 12px; padding: 0.85rem 1rem; text-align: center; }
        .metric-value { color: #00E5FF; font-size: 1.8rem; font-weight: 700; line-height: 1.1; }
        .metric-label { color: #7FA8D9; font-size: 0.84rem; margin-top: 0.3rem; }
        .chart-card, .panel-card {
            background: linear-gradient(160deg, rgba(10,28,56,0.72), rgba(5,16,36,0.78));
            border: 1px solid #14335F; border-radius: 12px; padding: 1rem 1.1rem; }
        .card-head { display: flex; align-items: center; gap: 0.6rem; margin-bottom: 0.6rem; }
        .card-dot { width: 9px; height: 9px; border-radius: 50%; background: #00E5FF; box-shadow: 0 0 10px #00E5FF; }
        .card-title { color: #E8F4FF; font-size: 1.08rem; font-weight: 600; letter-spacing: 0.5px; }
        .card-tag { margin-left: auto; color: #00FFA8; font-size: 0.76rem;
            border: 1px solid rgba(0, 255, 168, 0.35); border-radius: 20px; padding: 0.12rem 0.6rem; }
        .section-title { color: #E8F4FF; font-size: 1.18rem; font-weight: 600; margin: 0.2rem 0 0.7rem 0; }
        .hint { color: #7FA8D9; font-size: 0.82rem; line-height: 1.6; }
        .profile-card { background: rgba(6, 20, 42, 0.75); border: 1px solid #14335F;
            border-radius: 12px; padding: 1rem 1.15rem; height: 100%; }
        .kv-row { display: flex; border-bottom: 1px solid rgba(20, 51, 95, 0.7); padding: 0.45rem 0; font-size: 0.9rem; }
        .kv-row:last-child { border-bottom: none; }
        .kv-key { color: #7FA8D9; width: 122px; flex-shrink: 0; }
        .kv-val { color: #E8F4FF; word-break: break-all; }
        .badge { display: inline-block; font-size: 0.78rem; padding: 0.15rem 0.55rem;
            border-radius: 20px; margin: 0.15rem 0.3rem 0.15rem 0; border: 1px solid; }
        .badge-red { color: #FF9DB0; border-color: rgba(255,107,139,0.6); background: rgba(255,107,139,0.1); }
        .badge-cyan { color: #7FE9FF; border-color: rgba(0,229,255,0.5); background: rgba(0,229,255,0.08); }
        .badge-green { color: #8CFFCC; border-color: rgba(0,255,168,0.45); background: rgba(0,255,168,0.08); }
        .badge-yellow { color: #FFD97A; border-color: rgba(255,201,64,0.5); background: rgba(255,201,64,0.08); }
        .footer-note { text-align: center; color: #4E6E96; font-size: 0.78rem; margin-top: 1.3rem; }
        .compare-row { display: flex; gap: 0.7rem; margin: 0.65rem 0 0.2rem 0; }
        .compare-card { flex: 1; background: rgba(6,20,42,0.8); border: 1px solid #14335F;
            border-top-width: 2px; border-radius: 9px; padding: 0.6rem 0.75rem; }
        .compare-name { color: #E8F4FF; font-size: 0.95rem; font-weight: 600; }
        .compare-num { color: #7FA8D9; font-size: 0.78rem; margin: 0.15rem 0 0.4rem 0; }
        .compare-line { color: #9FC4EC; font-size: 0.82rem; line-height: 1.65; }
        .compare-tip { color: #6D92BE; font-size: 0.78rem; margin-top: 0.35rem; line-height: 1.5; }
        div[data-testid="stRadio"] label { color: #9FC4EC !important; }
        div[data-testid="stDataFrame"] { border: 1px solid #14335F; border-radius: 10px; }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------- 数据 ----------

FLAG_NAMES = {
    "is_penalty": "扣款罚款争议",
    "is_timeout": "超时时效争议",
    "is_dispatch": "调度派单争议",
    "is_insurance": "社保保险争议",
    "is_appeal": "申诉维权争议",
}
TEXT_RULES = {
    "账号处置争议": ["封号", "恢复账号", "申诉", "账号"],
    "收入结算争议": ["扣款", "罚款", "罚单", "退款", "退费", "工资", "结算"],
}
STATUS_OPTIONS = ["待核实", "已联系", "处置中", "已办结", "无需处置"]


@st.cache_data
def load_data():
    scatter = pd.read_csv(os.path.join(DATA_DIR, "聚类散点表.csv"), encoding="utf-8-sig")
    jobs = pd.read_csv(os.path.join(DATA_DIR, "岗位聚类结果.csv"), encoding="utf-8-sig")
    detail = pd.read_csv(os.path.join(DATA_DIR, "骑手诉求明细.csv"), encoding="utf-8-sig")

    detail = detail.fillna("")
    n = len(detail)
    detail.insert(0, "编号", range(1, n + 1))
    detail.insert(1, "样本编号", [f"R{i:04d}" for i in range(1, n + 1)])
    detail["日期"] = pd.to_datetime(detail["date"], format="%Y/%m/%d", errors="coerce")
    detail["PCA_X"] = pd.to_numeric(detail["PCA_X"], errors="coerce")
    detail["PCA_Y"] = pd.to_numeric(detail["PCA_Y"], errors="coerce")
    for c in FLAG_NAMES:
        detail[c] = pd.to_numeric(detail[c], errors="coerce").fillna(0).astype(int)
    return scatter, jobs, detail


scatter, jobs, detail = load_data()
N = len(detail)

# 词云口径：把骑手诉求类型标签按 / 拆成诉求词，剔除兜底类「其他骑手吐槽」后统计。
# 岗位数据不参与词云。原始 CSV 只读，统计只在内存里做。
MIN_DEMAND_COUNT = 5
EXCLUDE_DEMAND = {"其他骑手吐槽"}


def demand_freq_table(df):
    counter = Counter()
    total = 0
    for raw in df["demands"].astype(str):
        for tag in re.split(r"[/、,，]", raw):
            tag = tag.strip().strip("。；; ")
            if tag and tag not in EXCLUDE_DEMAND:
                counter[tag] += 1
                total += 1
    rows = [(w, n) for w, n in counter.most_common() if n >= MIN_DEMAND_COUNT]
    out = pd.DataFrame(rows, columns=["关键词", "词频"])
    coverage = sum(n for _, n in rows) / total if total else 0
    return out, len(counter), total, coverage


demand_freq, DEMAND_ALL, DEMAND_TOTAL, DEMAND_COVERAGE = demand_freq_table(detail)
DEMAND_SKIPPED = int(detail["demands"].astype(str).isin(EXCLUDE_DEMAND).sum())


def rule_hits(row):
    """按公开字段生成可解释的命中规则，不产生任何新的预测值。"""
    hits = []
    for col, name in FLAG_NAMES.items():
        if int(row[col]) == 1:
            hits.append(name)
    text = f'{row["title"]} {row["demands"]}'
    for name, words in TEXT_RULES.items():
        if any(w in text for w in words):
            hits.append(name)
    return hits


@st.cache_data
def build_alerts(df):
    hits = df.apply(rule_hits, axis=1)
    tmp = df[["编号", "样本编号", "date", "object", "title", "demands", "风险等级", "聚类簇", "PCA_X", "PCA_Y"]].copy()
    tmp["命中规则"] = hits.apply(lambda x: "、".join(x))
    tmp["命中数"] = hits.apply(len)
    tmp = tmp[tmp["命中数"] > 0].copy()
    tmp["预警级别"] = tmp["命中数"].apply(lambda k: "紧急" if k >= 4 else ("关注" if k == 3 else "提示"))
    tmp["风险排序"] = (tmp["风险等级"] == "高风险").astype(int)
    tmp = tmp.sort_values(["命中数", "风险排序"], ascending=[False, False]).reset_index(drop=True)
    tmp = tmp.drop(columns=["风险排序"])
    tmp["处置状态"] = "待核实"
    return tmp


alerts = build_alerts(detail)
if "alert_status" not in st.session_state:
    st.session_state["alert_status"] = {}


def alerts_with_status():
    out = alerts.copy()
    out["处置状态"] = out["编号"].map(lambda i: st.session_state["alert_status"].get(int(i), "待核实"))
    return out


def csv_bytes(df):
    return df.to_csv(index=False).encode("utf-8-sig")


def download(label, df, filename):
    st.download_button(label, data=csv_bytes(df), file_name=filename, mime="text/csv", **width_kw())


def badge(text, level="cyan"):
    return f'<span class="badge badge-{level}">{html.escape(str(text))}</span>'


def kv(key, value):
    return f'<div class="kv-row"><div class="kv-key">{html.escape(str(key))}</div><div class="kv-val">{value}</div></div>'


# ---------- 导航 ----------

PAGES = [
    ("overview", "总览大屏"),
    ("profile", "画像下钻"),
    ("query", "筛选查询"),
    ("alerts", "预警列表"),
    ("export", "数据导出"),
]
PAGE_KEYS = [p[0] for p in PAGES]

try:
    qp = dict(st.query_params)
except Exception:
    qp = {}
page = qp.get("page", "overview")
if page not in PAGE_KEYS:
    page = "overview"

qp_rid = qp.get("rid")
if qp_rid and str(qp_rid).isdigit() and st.session_state.get("last_qp_rid") != str(qp_rid):
    st.session_state["sel_no"] = max(1, min(N, int(qp_rid)))
    st.session_state["last_qp_rid"] = str(qp_rid)
if "sel_no" not in st.session_state:
    st.session_state["sel_no"] = 1

nav = "".join(
    f'<a class="nav-item {"active" if k == page else ""}" href="?page={k}" target="_self">{v}</a>'
    for k, v in PAGES
)
st.markdown(
    f"""
    <div class="dash-title"><h1>外卖骑手权益保障预警系统</h1></div>
    <div class="dash-subtitle">收入波动监测 · 就业稳定性分析 · 离职风险预警</div>
    <div class="dash-divider"></div>
    <div class="nav-bar">{nav}</div>
    """,
    unsafe_allow_html=True,
)


# ---------- 通用图：可点选散点 SVG ----------

def scatter_svg(df, color_col, color_map, label_col, title, clickable=True, selected_no=None, w=760, h=460):
    d = df.dropna(subset=["PCA_X", "PCA_Y"])
    xmin, xmax = float(d["PCA_X"].min()), float(d["PCA_X"].max())
    ymin, ymax = float(d["PCA_Y"].min()), float(d["PCA_Y"].max())
    xpad = (xmax - xmin) * 0.06 or 1
    ypad = (ymax - ymin) * 0.06 or 1
    xmin, xmax, ymin, ymax = xmin - xpad, xmax + xpad, ymin - ypad, ymax + ypad
    left, right, top, bottom = 58, w - 22, 22, h - 42

    def sx(v):
        return left + (v - xmin) / (xmax - xmin) * (right - left)

    def sy(v):
        return bottom - (v - ymin) / (ymax - ymin) * (bottom - top)

    parts = [
        f'<svg viewBox="0 0 {w} {h}" width="100%" style="display:block;border-radius:10px;" '
        f'xmlns="http://www.w3.org/2000/svg">',
        f'<rect x="0" y="0" width="{w}" height="{h}" fill="#081A38"/>',
        f'<text x="{w/2}" y="17" fill="#E8F4FF" font-size="13" text-anchor="middle" '
        f'font-family="Microsoft YaHei, sans-serif">{html.escape(title)}</text>',
    ]
    for i in range(6):
        gx = left + i * (right - left) / 5
        gy = top + i * (bottom - top) / 5
        parts.append(f'<line x1="{gx:.1f}" y1="{top}" x2="{gx:.1f}" y2="{bottom}" stroke="#14335F" stroke-width="0.6" opacity="0.7"/>')
        parts.append(f'<line x1="{left}" y1="{gy:.1f}" x2="{right}" y2="{gy:.1f}" stroke="#14335F" stroke-width="0.6" opacity="0.7"/>')
        xv = xmin + i * (xmax - xmin) / 5
        yv = ymax - i * (ymax - ymin) / 5
        parts.append(f'<text x="{gx:.1f}" y="{bottom+18}" fill="#7FA8D9" font-size="10" text-anchor="middle">{xv:.1f}</text>')
        parts.append(f'<text x="{left-8}" y="{gy+3:.1f}" fill="#7FA8D9" font-size="10" text-anchor="end">{yv:.1f}</text>')
    parts.append(f'<text x="{(left+right)/2:.1f}" y="{h-5}" fill="#7FA8D9" font-size="10" text-anchor="middle">诉求相似度坐标 1（左右位置）</text>')
    parts.append(f'<text x="13" y="{(top+bottom)/2:.1f}" fill="#7FA8D9" font-size="10" text-anchor="middle" transform="rotate(-90 13 {(top+bottom)/2:.1f})">诉求相似度坐标 2（上下位置）</text>')

    groups = sorted(d[color_col].unique(), key=str)
    lx, ly = right - 8, top + 8
    for g in groups:
        c = color_map.get(g, "#00E5FF")
        parts.append(f'<circle cx="{lx-72}" cy="{ly-4}" r="4.5" fill="{c}"/>')
        parts.append(f'<text x="{lx-62}" y="{ly}" fill="#E8F4FF" font-size="10">{html.escape(str(g))}</text>')
        ly += 18

    highlight = []
    for _, row in d.iterrows():
        c = color_map.get(row[color_col], "#00E5FF")
        cx, cy = sx(float(row["PCA_X"])), sy(float(row["PCA_Y"]))
        tip = html.escape(f'{row.get("样本编号", "")} {str(row[label_col])[:40]} · {row[color_col]}', quote=True)
        circle = f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="3.1" fill="{c}" opacity="0.68"><title>{tip}</title></circle>'
        if clickable:
            no = int(row["编号"])
            parts.append(f'<a href="?page=profile&amp;rid={no}" target="_self" style="cursor:pointer;">{circle}</a>')
        else:
            parts.append(circle)
        if selected_no is not None and int(row.get("编号", -1)) == int(selected_no):
            highlight.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="10" fill="none" stroke="#FFC940" stroke-width="2.5"/>')
            highlight.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="15" fill="none" stroke="#FFC940" stroke-width="1" opacity="0.75"/>')
            highlight.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="2.5" fill="#FFC940"/>')
    parts.extend(highlight)
    parts.append("</svg>")
    return "".join(parts)


# ---------- 岗位分群图：把聚类编号翻译成待遇差异 ----------

JOB_TIPS = {
    "高薪配套型": "标题里常写「配车」「可预支」「日结」",
    "基础招聘型": "标题多是岗位名或公司直招，很少提福利",
}


def job_cluster_stats():
    raw = {}
    for g, d in jobs.groupby("聚类簇"):
        g = int(g)
        raw[g] = {
            "n": len(d),
            "salary": float(d["avg_salary"].mean()),
            "vehicle": float(d["has_vehicle"].mean() * 100),
            "housing": float(d["has_housing"].mean() * 100),
            "x_min": float(d["PCA_X"].min()),
            "x_max": float(d["PCA_X"].max()),
        }
    high = max(raw, key=lambda k: raw[k]["salary"])
    for g, s in raw.items():
        s["name"] = "高薪配套型" if g == high else "基础招聘型"
        s["color"] = "#00E5FF" if g == high else "#FF6B8B"
        s["high"] = g == high
    return raw


JOB_STATS = job_cluster_stats()
JOB_HIGH = next(g for g, s in JOB_STATS.items() if s["high"])
JOB_BASE = next(g for g, s in JOB_STATS.items() if not s["high"])
# 两簇在横轴上几乎不重叠，取交界位置画一条可读的分界线。
JOB_CUT = (JOB_STATS[JOB_BASE]["x_max"] + JOB_STATS[JOB_HIGH]["x_min"]) / 2


def job_scatter_svg(df, w=760, h=470):
    d = df.dropna(subset=["PCA_X", "PCA_Y"])
    xmin, xmax = float(d["PCA_X"].min()), float(d["PCA_X"].max())
    ymin, ymax = float(d["PCA_Y"].min()), float(d["PCA_Y"].max())
    xpad = (xmax - xmin) * 0.06 or 1
    ypad = (ymax - ymin) * 0.08 or 1
    xmin, xmax, ymin, ymax = xmin - xpad, xmax + xpad, ymin - ypad, ymax + ypad
    left, right, top, bottom = 30, w - 18, 60, h - 56

    def sx(v):
        return left + (v - xmin) / (xmax - xmin) * (right - left)

    def sy(v):
        return bottom - (v - ymin) / (ymax - ymin) * (bottom - top)

    cut = sx(JOB_CUT)
    parts = [
        f'<svg viewBox="0 0 {w} {h}" width="100%" style="display:block;border-radius:10px;" '
        f'xmlns="http://www.w3.org/2000/svg">',
        f'<rect x="0" y="0" width="{w}" height="{h}" fill="#081A38"/>',
        f'<text x="{w/2}" y="20" fill="#E8F4FF" font-size="13" text-anchor="middle" '
        f'font-family="Microsoft YaHei, sans-serif">岗位待遇分群 · 每个点是一条招聘记录（共 {len(d)} 条）</text>',
        # 左右两个区域用淡色底分开，颜色与点的颜色一致
        f'<rect x="{left}" y="{top}" width="{cut-left:.1f}" height="{bottom-top}" fill="#FF6B8B" opacity="0.055"/>',
        f'<rect x="{cut:.1f}" y="{top}" width="{right-cut:.1f}" height="{bottom-top}" fill="#00E5FF" opacity="0.055"/>',
    ]
    for i in range(1, 5):
        gx = left + i * (right - left) / 5
        gy = top + i * (bottom - top) / 5
        parts.append(f'<line x1="{gx:.1f}" y1="{top}" x2="{gx:.1f}" y2="{bottom}" stroke="#14335F" stroke-width="0.6" opacity="0.55"/>')
        parts.append(f'<line x1="{left}" y1="{gy:.1f}" x2="{right}" y2="{gy:.1f}" stroke="#14335F" stroke-width="0.6" opacity="0.55"/>')
    parts.append(f'<line x1="{cut:.1f}" y1="{top}" x2="{cut:.1f}" y2="{bottom}" stroke="#FFC940" stroke-width="1.2" stroke-dasharray="5 5" opacity="0.85"/>')

    # 区域标签做成顶部小色条，取代原来的 0 / 1 图例
    for g, x0, x1 in ((JOB_BASE, left, cut), (JOB_HIGH, cut, right)):
        s = JOB_STATS[g]
        cx = (x0 + x1) / 2
        parts.append(f'<rect x="{x0+6:.1f}" y="{top-30}" width="{x1-x0-12:.1f}" height="22" rx="6" '
                     f'fill="{s["color"]}" opacity="0.13"/>')
        parts.append(f'<circle cx="{cx-64:.1f}" cy="{top-19}" r="5" fill="{s["color"]}"/>')
        parts.append(f'<text x="{cx-52:.1f}" y="{top-14}" fill="#E8F4FF" font-size="12.5" '
                     f'text-anchor="start" font-weight="600">{s["name"]} · {s["n"]} 条</text>')

    for _, row in d.iterrows():
        g = int(row["聚类簇"])
        s = JOB_STATS[g]
        cx, cy = sx(float(row["PCA_X"])), sy(float(row["PCA_Y"]))
        tip = html.escape(
            f'{row["job_title"]} · 月薪 {row["avg_salary"]:.0f} 元 · '
            f'供车 {"是" if int(row["has_vehicle"]) else "否"} · '
            f'供住 {"是" if int(row["has_housing"]) else "否"} · {s["name"]}', quote=True)
        parts.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="3.4" fill="{s["color"]}" opacity="0.75">'
                     f'<title>{tip}</title></circle>')

    parts.append(f'<text x="{left+4}" y="{bottom+22}" fill="#FF9DB0" font-size="11" text-anchor="start">← 薪资低、基本不提供车住</text>')
    parts.append(f'<text x="{right-4}" y="{bottom+22}" fill="#7FE9FF" font-size="11" text-anchor="end">薪资高、常配车供住 →</text>')
    parts.append(f'<text x="{(left+right)/2:.1f}" y="{h-8}" fill="#7FA8D9" font-size="10.5" text-anchor="middle">横轴：岗位待遇强度（薪资 + 供车 + 供住）</text>')
    parts.append(f'<text x="13" y="{(top+bottom)/2:.1f}" fill="#7FA8D9" font-size="10" text-anchor="middle" '
                 f'transform="rotate(-90 13 {(top+bottom)/2:.1f})">纵轴：文案写法差异，不分高低</text>')
    parts.append("</svg>")
    return "".join(parts)


def job_compare_html():
    total = sum(s["n"] for s in JOB_STATS.values())
    cards = []
    for g in (JOB_BASE, JOB_HIGH):
        s = JOB_STATS[g]
        cards.append(
            f'<div class="compare-card" style="border-top-color:{s["color"]};">'
            f'<div class="compare-name" style="color:{s["color"]};">{s["name"]}</div>'
            f'<div class="compare-num">原始聚类编号 {g} · {s["n"]} 条 · 占 {s["n"]/total*100:.1f}%</div>'
            f'<div class="compare-line">平均月薪 {s["salary"]:,.0f} 元</div>'
            f'<div class="compare-line">提供车辆 {s["vehicle"]:.1f}% · 提供住宿 {s["housing"]:.1f}%</div>'
            f'<div class="compare-tip">{JOB_TIPS.get(s["name"], "")}</div></div>'
        )
    return '<div class="compare-row">' + "".join(cards) + "</div>"


def wordcloud_png(freq_df):
    # 头部标签频次远高于长尾，字号用开方压缩差距并设上限，避免两个词占满整张图。
    freq_dict = {str(w): math.sqrt(int(n)) for w, n in
                 zip(freq_df["关键词"], freq_df["词频"])}
    kw = dict(width=760, height=460, background_color="rgba(0,0,0,0)", mode="RGBA",
              colormap="Blues", max_words=len(freq_dict), prefer_horizontal=1.0,
              min_font_size=12, max_font_size=110, relative_scaling=0.3,
              margin=4, random_state=42)
    if os.path.exists(CN_FONT):
        kw["font_path"] = CN_FONT
    wc = WordCloud(**kw).generate_from_frequencies(freq_dict)
    fig, ax = plt.subplots(figsize=(9.5, 5.75))
    fig.patch.set_alpha(0)
    ax.imshow(wc, interpolation="bilinear")
    ax.axis("off")
    plt.tight_layout(pad=0)
    return fig


def cluster_bar_png(counts, title):
    fig, ax = plt.subplots(figsize=(6.2, 3.1))
    fig.patch.set_facecolor("#081A38")
    ax.set_facecolor("#081A38")
    names = [str(k) for k in counts.index]
    vals = list(counts.values)
    bars = ax.barh(names[::-1], vals[::-1], color="#00E5FF", alpha=0.85, height=0.62)
    ax.set_title(title, color="#E8F4FF", fontsize=12, pad=10)
    ax.tick_params(colors="#9FC4EC", labelsize=10)
    for spine in ax.spines.values():
        spine.set_color("#14335F")
    ax.grid(axis="x", color="#14335F", alpha=0.6, linewidth=0.6)
    ax.set_axisbelow(True)
    for b in bars:
        ax.text(b.get_width(), b.get_y() + b.get_height() / 2, f" {int(b.get_width())}",
                color="#9FC4EC", va="center", fontsize=10)
    plt.tight_layout()
    return fig


# ---------- 页面一：总览大屏 ----------

def render_overview():
    n_demands, n_jobs = N, len(jobs)
    high_risk = int((detail["风险等级"] == "高风险").sum())
    high_pct = high_risk / n_demands * 100 if n_demands else 0
    n_alert = len(alerts)
    st.markdown(
        f"""
        <div class="metric-row">
            <div class="metric-card"><div class="metric-value">{n_demands:,}</div><div class="metric-label">骑手诉求样本量</div></div>
            <div class="metric-card"><div class="metric-value">{high_pct:.1f}%</div><div class="metric-label">高风险占比</div></div>
            <div class="metric-card"><div class="metric-value">{n_alert:,}</div><div class="metric-label">命中预警规则</div></div>
            <div class="metric-card"><div class="metric-value">{n_jobs:,}</div><div class="metric-label">招聘岗位数</div></div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    line = st.radio("散点图数据线", ["骑手诉求分群", "岗位类型分群"], horizontal=True,
                    label_visibility="collapsed")

    left, right = st.columns(2, gap="large")
    with left:
        st.markdown(
            """<div class="chart-card"><div class="card-head"><span class="card-dot"></span>
            <span class="card-title">词云图 · 高频诉求关键词</span><span class="card-tag">实时生成</span>
            </div></div>""",
            unsafe_allow_html=True,
        )
        st.pyplot(wordcloud_png(demand_freq), **width_kw())
        st.caption(
            f"来源：骑手诉求类型标签按斜杠拆词，共 {DEMAND_ALL} 个诉求词；"
            f"另有 {DEMAND_SKIPPED:,} 条整体归为「其他骑手吐槽」，未计入词云。"
            f"字号按词频开方缩放。"
        )

    with right:
        if line == "骑手诉求分群":
            st.markdown(
                """<div class="chart-card"><div class="card-head"><span class="card-dot"></span>
                <span class="card-title">聚类散点图 · 骑手诉求分群</span><span class="card-tag">点选下钻</span>
                </div></div>""",
                unsafe_allow_html=True,
            )
            svg = scatter_svg(detail, "风险等级", {"高风险": "#FF6B8B", "低风险": "#4ECDE6"},
                              "title", "骑手诉求分群 · 红点为高风险", clickable=True)
            st.markdown(svg, unsafe_allow_html=True)
            st.caption("每个点是一条骑手诉求。两点靠得越近，说明诉求内容越像；红点带至少一项权益受损标记，记为高风险。点任意一个点，看这条诉求的完整画像。")
        else:
            st.markdown(
                """<div class="chart-card"><div class="card-head"><span class="card-dot"></span>
                <span class="card-title">岗位分群 · 待遇与配套差异</span><span class="card-tag">两类岗位对比</span>
                </div></div>""",
                unsafe_allow_html=True,
            )
            st.markdown(job_scatter_svg(jobs), unsafe_allow_html=True)
            st.markdown(job_compare_html(), unsafe_allow_html=True)
            st.caption("名称按薪资和供车、供住比例归纳，原始数据记作聚类 0 和 1。金色虚线是两类分界，横轴越靠右待遇越好；点挨得越近，招聘文案的写法越像。切回骑手诉求分群可以点选样本。")

    st.markdown(
        """<div class="panel-card" style="margin-top:1.2rem;">
        <div class="section-title" style="text-align:center;">骑手流失风险评估</div>
        <div class="hint" style="text-align:center;">拖动滑块录入该骑手的实际情况，点击按钮生成风险提示</div>
        </div>""",
        unsafe_allow_html=True,
    )
    r1, r2, r3 = st.columns(3)
    with r1:
        online_hours = st.slider("骑手日均在线时长（小时）", 0.0, 16.0, 8.0, 0.5)
    with r2:
        fine_count = st.slider("近一个月被罚款/扣款次数", 0, 15, 2, 1)
    with r3:
        social_freq = st.slider("诉求文本含「社保」相关词的频次", 0, 50, 5, 1)
    if st.button("点击生成风险评估", **width_kw()):
        if online_hours > 12 or fine_count > 3:
            st.error("红色预警：该骑手属于高风险流失群体，建议工会电话干预与心理疏导。")
        else:
            st.success("绿色安全：该骑手当前状态稳定。")
    st.caption("阈值取日均在线 12 小时、月罚款 3 次，来自演示规则，接入正式模型后需要替换。")


# ---------- 页面二：画像下钻 ----------

def render_profile():
    st.markdown('<div class="section-title">单样本画像下钻</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="hint">公开诉求数据不含骑手姓名、工号、手机号等身份字段，这里的画像以一条骑手诉求为单位，'
        '所有字段都来自原始记录或原始字段的直接统计，没有补写个人信息。</div>',
        unsafe_allow_html=True,
    )

    c1, c2, c3 = st.columns([1, 1.4, 1])
    with c1:
        st.number_input("样本编号（1 到 %d）" % N, 1, N, key="sel_no")
    with c2:
        titles = ["按诉求摘要定位"] + [f'R{i:04d} · {t[:28]}' for i, t in zip(detail["编号"], detail["title"])]
        pick = st.selectbox("按摘要定位样本", titles)
        if pick != "按诉求摘要定位":
            no = int(pick.split(" · ")[0][1:])
            if no != st.session_state["sel_no"]:
                st.session_state["sel_no"] = no
                st.rerun()
    with c3:
        st.markdown('<div style="height:28px"></div>', unsafe_allow_html=True)
        st.markdown('<a class="nav-item" href="?page=overview" target="_self">返回散点图</a>', unsafe_allow_html=True)

    no = int(st.session_state["sel_no"])
    row = detail[detail["编号"] == no].iloc[0]
    hits = rule_hits(row)
    tags = "".join(badge(t, "yellow") for t in hits) or badge("未命中预警规则", "green")

    a, b = st.columns(2, gap="large")
    with a:
        level = "red" if row["风险等级"] == "高风险" else "cyan"
        date_txt = row["日期"].strftime("%Y/%m/%d") if pd.notna(row["日期"]) else str(row["date"])
        full_txt = str(row.get("full_text", ""))
        short_txt = full_txt if len(full_txt) <= 120 else full_txt[:120] + "…"
        body = "".join([
            kv("样本编号", html.escape(str(row["样本编号"]))),
            kv("诉求日期", html.escape(date_txt)),
            kv("涉及平台", html.escape(str(row["object"]))),
            kv("诉求摘要", html.escape(str(row["title"]))),
            kv("诉求类型", html.escape(str(row["demands"]))),
            kv("诉求原文", html.escape(short_txt)),
            kv("风险等级", badge(row["风险等级"], level)),
            kv("聚类簇", badge(f'第 {row["聚类簇"]} 簇', "cyan")),
            kv("PCA 坐标", html.escape(f'X {row["PCA_X"]:.4f} / Y {row["PCA_Y"]:.4f}')),
            kv("权益标记", "".join(badge(nm, "yellow") for c, nm in FLAG_NAMES.items() if int(row[c]) == 1) or '<span class="hint">无</span>'),
            kv("命中规则", tags),
        ])
        st.markdown(f'<div class="profile-card">{body}</div>', unsafe_allow_html=True)

    with b:
        same = detail[detail["聚类簇"] == row["聚类簇"]]
        share = (same["风险等级"] == "高风险").mean() * 100 if len(same) else 0
        flags = {nm: int(same[c].mean() * 100) for c, nm in FLAG_NAMES.items()}
        lines = [
            kv("同簇样本数", f'{len(same):,} 条'),
            kv("同簇高风险占比", f'{share:.1f}%'),
            kv("同簇常见平台", html.escape("、".join(same["object"].value_counts().head(3).index.astype(str)))),
        ]
        for nm, pct in flags.items():
            lines.append(kv(nm, f'同簇 {pct}% 样本带此标记'))
        lines.append(kv("PCA 位置", f'X {row["PCA_X"]:.4f} / Y {row["PCA_Y"]:.4f}'))
        st.markdown(f'<div class="profile-card">{"".join(lines)}</div>', unsafe_allow_html=True)

    st.markdown('<div style="height:0.6rem"></div>', unsafe_allow_html=True)
    p1, p2 = st.columns(2, gap="large")
    with p1:
        st.markdown('<div class="chart-card"><div class="card-head"><span class="card-dot"></span>'
                    '<span class="card-title">该样本在分群中的位置</span></div></div>', unsafe_allow_html=True)
        svg = scatter_svg(detail, "风险等级", {"高风险": "#FF6B8B", "低风险": "#4ECDE6"},
                          "title", "当前样本位置（黄圈标记）", clickable=True, selected_no=no)
        st.markdown(svg, unsafe_allow_html=True)
    with p2:
        st.markdown('<div class="chart-card"><div class="card-head"><span class="card-dot"></span>'
                    '<span class="card-title">同簇权益标记分布</span></div></div>', unsafe_allow_html=True)
        same = detail[detail["聚类簇"] == row["聚类簇"]]
        counts = pd.Series({nm: int(same[c].sum()) for c, nm in FLAG_NAMES.items()})
        st.pyplot(cluster_bar_png(counts, f'第 {row["聚类簇"]} 簇 · 标记命中条数'), **width_kw())

    st.markdown('<div class="section-title" style="margin-top:1rem;">处置提示</div>', unsafe_allow_html=True)
    if hits:
        st.markdown(
            f'<div class="hint">这条样本命中 {len(hits)} 条规则：{html.escape("、".join(hits))}。'
            '建议先核对诉求原文，再决定是否联系平台或工会跟进。规则由字段直接生成，只是排序依据，不是模型判定。</div>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown('<div class="hint">这条样本没有命中预警规则，可留作常规记录。</div>', unsafe_allow_html=True)
    download("导出该样本明细 CSV", detail[detail["编号"] == no], f'骑手样本_{row["样本编号"]}.csv')


# ---------- 页面三：筛选查询 ----------

def render_query():
    st.markdown('<div class="section-title">筛选查询</div>', unsafe_allow_html=True)
    st.markdown('<div class="hint">按等级、簇、平台、日期、关键词和权益标记组合筛选，点结果表格的任意一行可以看该样本的摘要。</div>',
                unsafe_allow_html=True)

    valid_dates = detail["日期"].dropna()
    dmin = valid_dates.min().date() if len(valid_dates) else None
    dmax = valid_dates.max().date() if len(valid_dates) else None

    f1, f2, f3 = st.columns(3)
    with f1:
        lv = st.multiselect("风险等级", ["高风险", "低风险"], default=[], placeholder="全部等级")
    with f2:
        cl = st.multiselect("聚类簇", sorted(detail["聚类簇"].unique().tolist()), default=[], placeholder="全部簇")
    with f3:
        plat = st.selectbox("涉及平台", ["全部"] + sorted(detail["object"].astype(str).unique().tolist()))

    f4, f5, f6 = st.columns(3)
    with f4:
        kw = st.text_input("标题或诉求包含", placeholder="例如 罚单、社保、封号")
    with f5:
        flag = st.multiselect("权益标记", list(FLAG_NAMES.values()), default=[], placeholder="全部标记")
    with f6:
        date_range = st.date_input("诉求日期范围", value=(dmin, dmax), min_value=dmin, max_value=dmax) if dmin else []

    mask = pd.Series(True, index=detail.index)
    if lv:
        mask &= detail["风险等级"].isin(lv)
    if cl:
        mask &= detail["聚类簇"].isin(cl)
    if plat != "全部":
        mask &= detail["object"] == plat
    if kw:
        mask &= (detail["title"].astype(str) + detail["demands"].astype(str)).str.contains(kw, case=False, na=False)
    for c, nm in FLAG_NAMES.items():
        if nm in flag:
            mask &= detail[c] == 1
    if isinstance(date_range, (list, tuple)) and len(date_range) == 2:
        start, end = pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1])
        mask &= (detail["日期"] >= start) & (detail["日期"] <= end)

    result = detail[mask].copy()
    st.markdown(f'<div class="hint" style="margin:0.5rem 0;">命中 <b style="color:#00E5FF">{len(result):,}</b> 条，'
                f'占全部样本 {len(result)/N*100:.1f}%。</div>', unsafe_allow_html=True)

    show = result[["样本编号", "date", "object", "title", "demands", "风险等级", "聚类簇", "PCA_X", "PCA_Y"]].rename(
        columns={"date": "日期", "object": "平台", "title": "诉求摘要", "demands": "诉求类型"})
    ev = st.dataframe(show, on_select="rerun", selection_mode="single-row", height=400,
                      **width_kw(), hide_index=True)
    rows = ev.selection.rows if ev and ev.selection else []
    if rows:
        picked = result.iloc[int(rows[0])]
        st.markdown(
            f'<div class="profile-card" style="margin-top:0.8rem;">'
            + kv("样本编号", html.escape(str(picked["样本编号"])))
            + kv("诉求摘要", html.escape(str(picked["title"])))
            + kv("命中规则", "".join(badge(t, "yellow") for t in rule_hits(picked)) or badge("无", "green"))
            + f'<div style="margin-top:0.6rem;"><a class="nav-item" href="?page=profile&amp;rid={int(picked["编号"])}" target="_self">查看完整画像</a></div>'
            + '</div>',
            unsafe_allow_html=True,
        )

    st.markdown('<div style="height:0.5rem"></div>', unsafe_allow_html=True)
    download("导出当前筛选结果 CSV", result, "筛选查询结果.csv")
    st.session_state["last_query_result"] = result


# ---------- 页面四：预警列表 ----------

def render_alerts():
    st.markdown('<div class="section-title">预警列表</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="hint">清单由原始字段直接生成：命中一项权益受损标记各算一条，'
        '摘要或诉求里出现账号处置、收入结算相关词各算一条。命中四条及以上列为紧急，三条为关注，一到两条为提示。'
        '这里做的是排序和登记，没有训练新模型。</div>',
        unsafe_allow_html=True,
    )

    full = alerts_with_status()
    counts = full["预警级别"].value_counts()
    pending = int((full["处置状态"] == "待核实").sum())
    st.markdown(
        f"""
        <div class="metric-row">
            <div class="metric-card"><div class="metric-value" style="color:#FF6B8B">{int(counts.get("紧急", 0)):,}</div><div class="metric-label">紧急</div></div>
            <div class="metric-card"><div class="metric-value" style="color:#FFC940">{int(counts.get("关注", 0)):,}</div><div class="metric-label">关注</div></div>
            <div class="metric-card"><div class="metric-value">{int(counts.get("提示", 0)):,}</div><div class="metric-label">提示</div></div>
            <div class="metric-card"><div class="metric-value">{pending:,}</div><div class="metric-label">待核实</div></div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    s1, s2, s3 = st.columns(3)
    with s1:
        level = st.multiselect("预警级别", ["紧急", "关注", "提示"], default=[], placeholder="全部级别")
    with s2:
        status = st.multiselect("处置状态", STATUS_OPTIONS, default=[], placeholder="全部状态")
    with s3:
        plat = st.selectbox("涉及平台", ["全部"] + sorted(full["object"].astype(str).unique().tolist()))

    view = full.copy()
    if level:
        view = view[view["预警级别"].isin(level)]
    if status:
        view = view[view["处置状态"].isin(status)]
    if plat != "全部":
        view = view[view["object"] == plat]
    view = view.reset_index(drop=True)

    per_page = 25
    max_page = max(1, (len(view) + per_page - 1) // per_page)
    pcol, ecol = st.columns([1, 1])
    with pcol:
        pg = st.number_input("页码", 1, max_page, 1)
    with ecol:
        st.markdown(f'<div class="hint" style="padding-top:1.6rem;">共 {len(view):,} 条，每页 {per_page} 条，'
                    f'第 {int(pg)} / {max_page} 页</div>', unsafe_allow_html=True)
    shown = view.iloc[(int(pg) - 1) * per_page: int(pg) * per_page]

    table = shown[["样本编号", "预警级别", "命中数", "date", "object", "title", "命中规则", "处置状态"]].rename(
        columns={"date": "日期", "object": "平台", "title": "诉求摘要"})
    st.dataframe(table, height=430, **width_kw(), hide_index=True)

    st.markdown('<div class="section-title" style="margin-top:1rem;">处置登记</div>', unsafe_allow_html=True)
    d1, d2, d3 = st.columns([2, 1, 1])
    with d1:
        options = [f'{r["样本编号"]} · {str(r["title"])[:26]}' for _, r in shown.iterrows()]
        choice = st.selectbox("选择本页的一条预警", options if options else ["本页无记录"])
    with d2:
        new_status = st.selectbox("登记为", STATUS_OPTIONS)
    with d3:
        st.markdown('<div style="height:28px"></div>', unsafe_allow_html=True)
        if st.button("保存登记", **width_kw()) and options:
            no = int(choice.split(" · ")[0][1:])
            st.session_state["alert_status"][no] = new_status
            st.success(f"R{no:04d} 已登记为「{new_status}」")
    st.caption(f'会话内已登记 {len(st.session_state["alert_status"])} 条。登记结果只保存在当前浏览器会话，刷新页面会清空，导出时会合并进 CSV。')

    download("导出预警清单 CSV（含处置状态）", alerts_with_status(), "预警清单.csv")


# ---------- 页面五：数据导出 ----------

def render_export():
    st.markdown('<div class="section-title">数据导出</div>', unsafe_allow_html=True)

    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown('<div class="chart-card"><div class="card-title">原始明细</div>'
                    f'<div class="hint" style="margin:0.5rem 0 0.8rem 0;">骑手诉求 {N:,} 条，岗位记录 {len(jobs):,} 条</div></div>',
                    unsafe_allow_html=True)
        download("骑手诉求明细.csv", detail, "骑手诉求明细.csv")
        download("岗位聚类结果.csv", jobs, "岗位聚类结果.csv")
    with c2:
        st.markdown('<div class="chart-card"><div class="card-title">图表数据源</div>'
                    f'<div class="hint" style="margin:0.5rem 0 0.8rem 0;">诉求词 {len(demand_freq)} 个，'
                    f'散点 {len(scatter):,} 个点</div></div>',
                    unsafe_allow_html=True)
        download("诉求词频表.csv", demand_freq, "诉求词频表.csv")
        download("聚类散点表.csv", scatter, "聚类散点表.csv")
    with c3:
        st.markdown('<div class="chart-card"><div class="card-title">业务结果</div>'
                    f'<div class="hint" style="margin:0.5rem 0 0.8rem 0;">预警 {len(alerts):,} 条，已登记 {len(st.session_state["alert_status"])} 条</div></div>',
                    unsafe_allow_html=True)
        download("预警清单.csv", alerts_with_status(), "预警清单.csv")
        if "last_query_result" in st.session_state:
            download("最近一次筛选结果.csv", st.session_state["last_query_result"], "筛选查询结果.csv")



# ---------- 分发 ----------

if page == "overview":
    render_overview()
elif page == "profile":
    render_profile()
elif page == "query":
    render_query()
elif page == "alerts":
    render_alerts()
else:
    render_export()

st.markdown(
    '<div class="footer-note">数据来源：骑手诉求样本 / 招聘平台公开岗位数据</div>',
    unsafe_allow_html=True,
)
