"""코로나 이후 문화생활은 어디까지 회복했을까?
출처: 국가데이터처 사회조사 · 영화진흥위원회 · 한국문화예술위원회 · 궁능원 관람통계 (e-나라지표 통계표).
data/culture_recovery.csv는 build_data.py가 data/raw의 원본 표에서 만든 파일입니다."""
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

HERE = Path(__file__).parent
BASE = 2019                                   # 코로나 직전 해
BLUE, ORANGE, GRAY = "#0072B2", "#D55E00", "#6B7280"

st.set_page_config(page_title="코로나 이후 문화생활 회복", layout="wide")
st.title("코로나 이후 문화생활은 어디까지 회복했을까?")
st.caption("출처: 국가데이터처 사회조사 · 영화진흥위원회 · 한국문화예술위원회 · 궁능원 관람통계(e-나라지표) · "
           "2019년(코로나 직전)을 100으로 둔 지수 · 회복률은 선택한 연도 범위에서 지표마다 마지막으로 조사된 값")


@st.cache_data
def load_data():
    return pd.read_csv(HERE / "data" / "culture_recovery.csv")


try:
    data = load_data()
except FileNotFoundError:
    st.error("data/culture_recovery.csv가 없습니다. build_data.py를 먼저 실행해 주세요.")
    st.stop()

total = data[data["group_type"] == "전체"]
series = {k: g.set_index("year")["value"].sort_index() for k, g in total.groupby("indicator")}
domain = total.drop_duplicates("indicator").set_index("indicator")["domain"].to_dict()


def baseline(s: pd.Series, year: int, mode: str):
    """회복의 기준값. 2019년 수준, 또는 코로나 전 마지막 5개 관측치의 직선 추세를 연장한 값."""
    if mode == "2019년 수준":
        return s.get(BASE, np.nan)
    pre = s[s.index <= BASE].tail(5)
    if len(pre) < 4:
        return np.nan
    slope, intercept = np.polyfit(pre.index, pre.values, 1)
    return slope * year + intercept


# ---------- 위젯 ----------
ALL = [i for i in series if i != "궁·능원 유료 관람객"]
DEFAULT = ["관람률(공연·전시·스포츠 전체)", "영화 관람률", "음악·연주회 관람률", "박물관 관람률",
           "1인당 영화관람 횟수", "독서인구 비율", "궁·능원 관람객 합계", "예술행사 수(10만명당) 전체"]
st.sidebar.header("조회 조건")
picked = st.sidebar.multiselect("지표", ALL, default=DEFAULT)
mode = st.sidebar.radio("회복의 기준", ["2019년 수준", "코로나 전 추세"],
                        help="'코로나 전 추세'는 2019년까지 마지막 5개 관측치의 직선을 연장한 값입니다.")
yr0, yr1 = st.sidebar.select_slider("연도 범위", options=list(range(2011, 2026)), value=(2015, 2025))
st.sidebar.subheader("집단별 비교")
genres = ["관람률(공연·전시·스포츠 전체)", "영화 관람률", "음악·연주회 관람률", "연극·마당극·뮤지컬 관람률",
          "무용 관람률", "박물관 관람률", "미술관 관람률", "스포츠 관람률"]
g_ind = st.sidebar.selectbox("장르", genres)
g_type = st.sidebar.selectbox("집단 구분", ["연령", "소득", "성별"])
g_year = st.sidebar.selectbox("비교 연도", [2021, 2023, 2025], index=2)

if not picked:
    st.warning("표시할 지표가 없습니다. 지표를 하나 이상 선택하세요.")
    st.stop()

# ---------- 지수 계산 ----------
rows = []
for ind in picked:
    s = series[ind]
    for y, v in s.items():
        b = baseline(s, y, mode)
        if pd.notna(b) and b != 0:
            rows.append(dict(indicator=ind, domain=domain[ind], year=y, value=v, index=v / b * 100))
idx = pd.DataFrame(rows)
view = idx[idx["year"].between(yr0, yr1)]
if view.empty:
    st.warning("선택한 연도 범위에 조사된 값이 없습니다. 범위를 넓혀 주세요.")
    st.stop()
latest = view.sort_values("year").groupby("indicator").tail(1).set_index("indicator")
latest = latest.loc[[i for i in picked if i in latest.index]]
done = int((latest["index"] >= 100).sum())
hi, lo = latest["index"].idxmax(), latest["index"].idxmin()

c1, c2, c3 = st.columns(3)
c1.metric("기준 이상 회복한 지표", f"{done} / {len(latest)} 개", help=f"기준: {mode}")
c2.metric("가장 많이 회복", f"{latest.loc[hi, 'index']:.0f}%")
c2.caption(hi)
c3.metric("가장 덜 회복", f"{latest.loc[lo, 'index']:.0f}%")
c3.caption(lo)
st.caption(f"회복률 = 마지막 조사 값 ÷ 기준값 × 100 (기준: {mode}, 연도 범위 {yr0}~{yr1}). "
           "100%면 기준을 회복, 100% 미만이면 아직 못 미친 것입니다.")

# ---------- 차트 1: 지수 추이 ----------
f1 = px.line(view, x="year", y="index", color="indicator", markers=True, title=f"연도별 지수 ({mode}=100)",
             labels={"year": "연도", "index": "지수", "indicator": "지표"})
f1.add_hline(y=100, line_dash="dash", line_color=GRAY)
if yr0 <= 2021 and yr1 >= 2020:
    f1.add_vrect(x0=2019.5, x1=2021.5, fillcolor=GRAY, opacity=0.12, line_width=0,
                 annotation_text="코로나", annotation_position="top left")
f1.update_xaxes(dtick=1)
f1.update_yaxes(rangemode="tozero")
f1.update_layout(legend_title_text="", margin=dict(t=60))
st.plotly_chart(f1, width="stretch")
st.caption("사회조사 지표(관람률·독서)는 2년마다, 나머지는 매년 조사되어 점의 간격이 다릅니다. 선은 조사된 해만 이은 것입니다.")

# ---------- 차트 2: 최근 회복률 순위 / 차트 3: 영화 분해 ----------
left, right = st.columns(2)
bar = latest.reset_index().sort_values("index")
bar["라벨"] = bar["indicator"] + " (" + bar["year"].astype(str) + ")"
bar["상태"] = np.where(bar["index"] >= 100, "기준 이상", "기준 미만")
f2 = px.bar(bar, x="index", y="라벨", orientation="h", color="상태", text=bar["index"].round(0).astype(int),
            color_discrete_map={"기준 이상": BLUE, "기준 미만": ORANGE},
            title="지표별 회복률(%) · 괄호는 값의 연도", labels={"index": "회복률(%)", "라벨": ""})
f2.add_vline(x=100, line_dash="dash", line_color=GRAY)
f2.update_layout(legend_title_text="", margin=dict(t=60))
left.plotly_chart(f2, width="stretch")

mv = pd.DataFrame({k: series[k] for k in ["영화 관람률", "1인당 영화관람 횟수"]}).dropna()
mv["관람자당 횟수"] = mv["1인당 영화관람 횟수"] / (mv["영화 관람률"] / 100)
mv = mv.loc[[y for y in (2019, 2021, 2023) if y in mv.index]]
rel = (mv / mv.loc[BASE] * 100).drop(index=BASE).rename(columns={
    "영화 관람률": "영화를 본 사람 비율", "1인당 영화관람 횟수": "1인당 관람 횟수", "관람자당 횟수": "본 사람 1명당 횟수"})
rel = rel.reset_index(names="연도").melt("연도", var_name="측정", value_name="2019=100")
rel["연도"] = rel["연도"].astype(str) + "년"
f3 = px.bar(rel, x="측정", y="2019=100", color="연도", barmode="group", text_auto=".0f",
            color_discrete_sequence=[ORANGE, BLUE], title="영화: 사람이 돌아왔나, 횟수가 돌아왔나(2019=100)")
f3.add_hline(y=100, line_dash="dash", line_color=GRAY)
f3.update_layout(xaxis_title="", legend_title_text="", margin=dict(t=60))
right.plotly_chart(f3, width="stretch")
right.caption("본 사람 1명당 횟수 = 1인당 횟수 ÷ 영화 관람률. 인구 기준이 달라(총인구/13세 이상) 근사치입니다.")

# ---------- 차트 4: 집단별 회복률 / 차트 5: 궁·능원 구성 ----------
st.subheader("누가, 무엇으로 회복했나")
l2, r2 = st.columns(2)
g = data[(data["indicator"] == g_ind) & (data["group_type"] == g_type) & data["year"].isin([BASE, g_year])]
gp = g.pivot(index="group", columns="year", values="value")
order = list(dict.fromkeys(data[(data["group_type"] == g_type)]["group"]))
gp = gp.reindex([o for o in order if o in gp.index])
gp["회복률"] = gp[g_year] / gp[BASE] * 100
f4 = px.bar(gp.reset_index(), x="group", y="회복률", text_auto=".0f", color_discrete_sequence=[BLUE],
            title=f"{g_ind}: {g_type}별 {g_year}년 회복률(2019=100)", labels={"group": g_type, "회복률": "회복률(%)"})
f4.add_hline(y=100, line_dash="dash", line_color=GRAY)
f4.update_layout(margin=dict(t=60))
f4.update_yaxes(rangemode="tozero")
l2.plotly_chart(f4, width="stretch")
l2.caption("작은 비율(무용 등)은 표본 변동이 커서 회복률이 크게 흔들릴 수 있습니다.")

pal = ["궁·능원 관람객 합계", "궁·능원 내국인 관람객(합계−외국인)", "궁·능원 외국인 관람객", "궁·능원 유료 관람객", "궁·능원 무료 관람객"]
pk = pd.DataFrame({k.replace("궁·능원 ", ""): series[k] for k in pal})
pk = pk[pk.index >= BASE]
pk = (pk / pk.loc[BASE] * 100).reset_index().melt("year", var_name="구분", value_name="2019=100")
f5 = px.line(pk, x="year", y="2019=100", color="구분", markers=True, title="궁·능원 관람객: 누가 늘었나(2019=100)",
             labels={"year": "연도"})
f5.add_hline(y=100, line_dash="dash", line_color=GRAY)
f5.update_xaxes(dtick=1)
f5.update_yaxes(rangemode="tozero")
f5.update_layout(legend_title_text="", margin=dict(t=60))
r2.plotly_chart(f5, width="stretch")
r2.caption("유료 관람객은 2019년 수준에 머물고 무료·외국인이 크게 늘었습니다. 외국인은 유·무료 구분 없이 합계에 포함됩니다.")

# ---------- 결론과 한계 ----------
def at(ind, y):
    return series[ind].get(y, np.nan)


def pct(ind, y):
    return at(ind, y) / at(ind, BASE) * 100


read_vs_trend = at("독서인구 비율", 2025) / baseline(series["독서인구 비율"], 2025, "코로나 전 추세") * 100
total_ind = "관람률(공연·전시·스포츠 전체)"
non_film = [g for g in genres[2:]]
n_up = sum(pct(g, 2025) >= 100 for g in non_film)
st.subheader("결론과 한계")
cl, cr = st.columns(2)
with cl:
    st.markdown("**결론: 어디까지 회복했나**")
    st.markdown(
        f"- **회복 정도는 지표마다 다릅니다.** 2019년을 100으로 보면 궁·능원 관람객 {pct('궁·능원 관람객 합계', 2025):.0f}"
        f"(2025), 음악·연주회 관람률 {pct('음악·연주회 관람률', 2025):.0f}(2025), "
        f"1인당 영화관람 횟수 {pct('1인당 영화관람 횟수', 2024):.0f}(2024)입니다.\n"
        f"- **영화는 사람은 돌아왔지만 횟수는 아닙니다.** 2023년 영화 관람률은 2019년의 {pct('영화 관람률', 2023):.0f}%, "
        f"1인당 관람 횟수는 {pct('1인당 영화관람 횟수', 2023):.0f}%였습니다.\n"
        f"- **전체 관람률은 아직 2019년에 못 미칩니다.** 공연·전시·스포츠 관람률은 2021년 {at(total_ind, 2021):.1f}%까지 떨어졌다가 "
        f"2025년 {at(total_ind, 2025):.1f}%로 2019년({at(total_ind, 2019):.1f}%)의 {pct(total_ind, 2025):.0f}% 수준입니다. "
        f"그런데 영화를 뺀 장르 {len(non_film)}개 중 {'모두' if n_up == len(non_film) else f'{n_up}개'}는 2019년 이상입니다. 장르별 값은 2019년 이상인데 '한 번이라도 본 사람'의 "
        f"비율은 낮아, 관람이 일부 사람에게 더 몰렸을 가능성이 있지만 이 자료만으로는 확인할 수 없습니다.\n"
        f"- **궁·능원은 무료·외국인 관람객이 회복을 이끌었습니다.** 2019년 대비 유료 {pct('궁·능원 유료 관람객', 2025):.0f}%, "
        f"무료 {pct('궁·능원 무료 관람객', 2025):.0f}%, 외국인 {pct('궁·능원 외국인 관람객', 2025):.0f}%입니다.\n"
        f"- **독서는 '회복'보다 '추세'의 문제입니다.** 독서인구 비율은 2013년 {at('독서인구 비율', 2013):.1f}%에서 "
        f"2019년 {at('독서인구 비율', 2019):.1f}%, 2025년 {at('독서인구 비율', 2025):.1f}%로 코로나 전부터 낮아지는 흐름입니다. "
        f"2019년 기준 회복률은 {pct('독서인구 비율', 2025):.0f}%이지만, 코로나 전 추세를 연장한 값과 비교하면 {read_vs_trend:.0f}%입니다. "
        f"기준에 따라 결론이 달라지므로 왼쪽에서 기준을 바꿔 보세요.")
with cr:
    st.markdown("**한계: 이 결과를 어디까지 믿을 수 있나**")
    st.markdown(
        "- 관람률과 독서인구 비율은 **표본조사이고 2년 주기**라서 2020년 값이 없습니다. 작은 비율(예: 무용 1~2%)은 변동이 큽니다.\n"
        "- 지표마다 조사 기관·대상·정의가 달라, 2019=100으로 맞춘 비교는 **대략적인 비교**입니다.\n"
        "- 공연·전시·스포츠 '전체' 관람률에는 영화가 들어 있지 않습니다(표 주석 기준).\n"
        "- 영화 '본 사람 1명당 횟수'는 총인구와 13세 이상 인구가 섞인 **근사치**입니다.\n"
        "- 코로나 외의 요인은 분리하지 않아 **원인을 단정할 수 없습니다.** 회복은 '2019년과 비교한 수준'을 뜻합니다.")

with st.expander("데이터 출처·집계 기준(자세히 보기)"):
    try:
        st.markdown((HERE / "data" / "SOURCES.md").read_text(encoding="utf-8"))
    except FileNotFoundError:
        st.write("출처 정보 파일을 찾을 수 없습니다.")

# ---------- 표와 CSV ----------
st.subheader("현재 선택한 지표의 값")
table = view.pivot(index="year", columns="indicator", values="value").round(2)
st.dataframe(table, width="stretch")
st.download_button("현재 선택 CSV 저장", data=view.to_csv(index=False).encode("utf-8-sig"),
                   file_name="culture_recovery_selected.csv", mime="text/csv")
st.caption("이 자료만으로 회복의 원인을 단정하지 않습니다. 관람률은 표본조사이고 지표마다 조사 대상·주기가 다릅니다. "
           "자세한 정의와 한계는 위의 '데이터 출처·집계 기준'을 보세요.")
