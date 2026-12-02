"""data/raw/의 e-나라지표 통계표(HTML)를 읽어 data/culture_recovery.csv 한 파일로 정리합니다.
실행: python build_data.py  (표준 라이브러리 + pandas만 사용)

열: indicator(지표) · domain(분야) · kind(측정 종류) · group_type · group · year · value · unit · source
"""
import html
import re
from pathlib import Path

import pandas as pd

HERE = Path(__file__).parent
RAW = HERE / "data" / "raw"
OUT = HERE / "data" / "culture_recovery.csv"


def read_table(path):
    """표를 행 단위 셀 목록으로 읽고, 머리글 행(연도 목록)을 돌려줍니다."""
    s = path.read_text(encoding="utf-8")
    rows = []
    for tr in re.findall(r"(?s)<tr[^>]*>(.*?)</tr>", s):
        cells = [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", c))).strip()
                 for c in re.findall(r"(?s)<t[hd][^>]*>(.*?)</t[hd]>", tr)]
        rows.append(cells)
    return rows


def num(x):
    x = x.replace(",", "").strip()
    return float(x) if re.fullmatch(r"-?\d+(\.\d+)?", x) else None


def data_rows(rows, n):
    """값이 n개 이상 붙은 행만 골라 (라벨, 값 n개)로 돌려줍니다. 라벨은 값 앞의 마지막 글자 셀입니다."""
    for r in rows:
        vals = r[-n:] if len(r) >= n else []
        if len(vals) == n and all(v == "-" or num(v) is not None for v in vals) and len(r) > n:
            labels = [c for c in r[:-n] if c]
            if labels:                      # 머리글(연도) 행과 빈 행은 라벨이 없어 건너뜁니다
                yield labels[-1], [num(v) for v in vals]


def clean(label):
    return re.sub(r"\s*\d\)$", "", label).strip()


records = []


def add(indicator, domain, kind, year, value, unit, source, group_type="전체", group="전체"):
    if value is None:
        return
    records.append(dict(indicator=indicator, domain=domain, kind=kind, group_type=group_type,
                        group=group, year=int(year), value=value, unit=unit, source=source))


# 01 · 관람률(전체·장르) · 사회조사 · 2007~2025, 2011년부터 사용(2007~2009 박물관·미술관 값이 불연속)
rows = read_table(next(RAW.glob("01_*")))
years = [int(y) for y in rows[0][1:] if y.isdigit()]
src1 = "국가데이터처 사회조사(e-나라지표 F0163)"
for label, vals in data_rows(rows, len(years)):
    label = clean(label)
    name = "관람률(공연·전시·스포츠 전체)" if label == "전체" else f"{label} 관람률"
    for y, v in zip(years, vals):
        if y >= 2011:
            add(name, "관람 참여", "참여율", y, v, "%", src1)

# 02 · 관람률 성별·연령·소득별 · 2019·2021·2023·2025
rows = read_table(next(RAW.glob("02_*")))
yrs = [int(y) for y in rows[0] if y.isdigit()]
cats = rows[1][: len(rows[1]) // len(yrs)]
gtype = {"전체": "전체", "남자": "성별", "여자": "성별"}
for c in cats:
    gtype.setdefault(c, "연령" if "세" in c else "소득")
n = len(yrs) * len(cats)
src2 = "국가데이터처 사회조사(e-나라지표 F0163)"
for label, vals in data_rows(rows, n):
    label = clean(label)
    name = "관람률(공연·전시·스포츠 전체)" if label == "전체" else f"{label} 관람률"
    for i, v in enumerate(vals):
        y, c = yrs[i // len(cats)], cats[i % len(cats)]
        add(name, "관람 참여", "참여율", y, v, "%", src2, gtype[c], c)

# 03 · 인구 10만 명당 예술행사 수(공급) · 2015~2024
rows = read_table(next(RAW.glob("03_*")))
years = [int(y) for y in rows[0] if y.isdigit()]
src3 = "한국문화예술위원회 문화예술활동현황조사(e-나라지표 F0155)"
for label, vals in data_rows(rows, len(years)):
    name = {"전체": "예술행사 수(10만명당) 전체", "소계": "예술행사 수(10만명당) 공연예술"}.get(
        clean(label), f"예술행사 수(10만명당) {clean(label)}")
    if clean(label) in ("전체", "소계", "시각예술"):
        for y, v in zip(years, vals):
            add(name, "공급", "행사 수", y, v, "건/10만명", src3)

# 04 · 독서인구 비율 · 2007~2025, 2011년부터 사용
rows = read_table(next(RAW.glob("04_*")))
years = [int(y) for y in rows[0][1:] if y.isdigit()]
src4 = "국가데이터처 사회조사(e-나라지표 F0164)"
for label, vals in data_rows(rows, len(years)):
    if clean(label) == "전체":
        for y, v in zip(years, vals):
            if y >= 2011:
                add("독서인구 비율", "독서", "참여율", y, v, "%", src4)

# 05 · 1인당 영화관람 횟수 · 2015~2024
rows = read_table(next(RAW.glob("05_*")))
years = [int(y) for y in rows[0] if y.isdigit()]
src5 = "영화진흥위원회 한국영화연감(e-나라지표 F0165)"
for label, vals in data_rows(rows, len(years)):
    name = {"전체": "1인당 영화관람 횟수", "한국영화": "1인당 한국영화 관람 횟수",
            "외국영화": "1인당 외국영화 관람 횟수"}[clean(label)]
    for y, v in zip(years, vals):
        add(name, "영화", "빈도", y, v, "회/명", src5)

# 06 · 문화시설 수(공급) · 2015~2024
rows = read_table(next(RAW.glob("06_*")))
years = [int(y) for y in rows[0] if y.isdigit()]
src6 = "문화체육관광부 공연예술조사·전국 문화기반시설 총람(e-나라지표 F0156)"
for label, vals in data_rows(rows, len(years)):
    if clean(label) in ("공연시설", "박물관", "미술관"):
        for y, v in zip(years, vals):
            add(f"{clean(label)} 수", "공급", "시설 수", y, v, "개소", src6)

# 07 · 궁·능원 관람객 · 2015~2025 (천 명)
rows = read_table(next(RAW.glob("07_*")))
years = [int(y) for y in rows[0] if y.isdigit()]
src7 = "문화체육관광부 국가유산청 궁능원 관람통계(e-나라지표 1674)"
got = {}
for label, vals in data_rows(rows, len(years)):
    got[label] = dict(zip(years, vals))
names = {"유료관람객수": "궁·능원 유료 관람객", "무료관람객수": "궁·능원 무료 관람객",
         "합계": "궁·능원 관람객 합계", "외국인": "궁·능원 외국인 관람객"}
for label, nm in names.items():
    for y, v in got[label].items():
        add(nm, "방문", "규모", y, v, "천명", src7)
for y in years:   # 내국인 = 합계 − 외국인(외국인은 유·무료 구분 없이 합계에 포함됨)
    add("궁·능원 내국인 관람객(합계−외국인)", "방문", "규모", y, got["합계"][y] - got["외국인"][y], "천명",
        src7 + " · 합계−외국인 계산")

df = pd.DataFrame(records)
key = ["indicator", "group_type", "group", "year"]
assert (df.groupby(key)["value"].nunique() == 1).all(), "겹치는 행의 값이 서로 다릅니다"   # 01·02표 '전체'가 겹침
df = df.drop_duplicates(key).sort_values(["indicator", "group_type", "group", "year"]).reset_index(drop=True)
df.to_csv(OUT, index=False, encoding="utf-8-sig")
print(f"저장: {OUT} · {len(df)}행 · 지표 {df['indicator'].nunique()}개")
