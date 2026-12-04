#!/usr/bin/env python3
"""查詢台灣上市/上櫃公司歷年員工薪資與福利資訊（資料來源：公開資訊觀測站 MOPS）。

資料集：
  t100sb15  非擔任主管職務之全時員工薪資資訊（平均數、中位數、同業平均）
  t100sb14  員工福利費用及薪資費用（全體員工平均薪資費用、平均福利費用、同業平均）

用法：
  python3 tw_salary.py 群聯
  python3 tw_salary.py 2330 --from 110
  python3 tw_salary.py 聯發科 --json

快取位置：$TW_SALARY_CACHE，未設定則為 ~/.cache/tw-salary/

免責聲明：資料僅供參考，以公開資訊觀測站公告為準，詳見 README。
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

CACHE = Path(os.environ.get("TW_SALARY_CACHE") or Path(
    os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "tw-salary")
MOPS = "https://mopsov.twse.com.tw/mops/web/ajax_{ds}"
COMPANY_LISTS = {
    "sii": "https://openapi.twse.com.tw/v1/opendata/t187ap03_L",
    "otc": "https://www.tpex.org.tw/openapi/v1/mopsfin_t187ap03_O",
}
MARKET_NAME = {"sii": "上市", "otc": "上櫃"}
FIRST_YEAR = 107  # MOPS 薪資揭露自民國 107 年度起
UA = "Mozilla/5.0 (X11; Linux x86_64) tw-salary-lookup"


# ---------------------------------------------------------------- HTTP / cache
def http(url: str, data: dict | None = None, retries: int = 4) -> str:
    body = urllib.parse.urlencode(data).encode() if data else None
    last = None
    for i in range(retries):
        try:
            req = urllib.request.Request(url, data=body, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:  # network hiccups / MOPS throttling
            last = e
            time.sleep(3 * (i + 1))
    raise RuntimeError(f"request failed: {url} {data} ({last})")


def cached_json(path: Path, max_age_days: float | None, producer):
    if path.exists() and (
        max_age_days is None
        or time.time() - path.stat().st_mtime < max_age_days * 86400
    ):
        return json.loads(path.read_text("utf-8"))
    value = producer()
    if value is not None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value, ensure_ascii=False), "utf-8")
    return value


# ---------------------------------------------------------------- companies
def load_companies() -> list[dict]:
    out = []
    for market, url in COMPANY_LISTS.items():
        rows = cached_json(CACHE / f"companies_{market}.json", 7,
                           lambda url=url: json.loads(http(url)))
        for r in rows:
            out.append({
                "market": market,
                "code": (r.get("公司代號") or r.get("SecuritiesCompanyCode") or "").strip(),
                "short": (r.get("公司簡稱") or r.get("CompanyAbbreviation") or "").strip(),
                "name": (r.get("公司名稱") or r.get("CompanyName") or "").strip(),
                "industry": (r.get("產業別") or r.get("SecuritiesIndustryCode") or "").strip(),
            })
    return out


def find_company(query: str) -> dict:
    q = query.strip().replace("臺", "台")
    cos = load_companies()
    norm = lambda s: s.replace("臺", "台")
    for test in (
        lambda c: c["code"] == q,
        lambda c: norm(c["short"]) == q,
        lambda c: q in norm(c["short"]),
        lambda c: q in norm(c["name"]),
    ):
        hits = [c for c in cos if test(c)]
        if len(hits) == 1:
            return hits[0]
        if len(hits) > 1:
            opts = "、".join(f'{c["short"]}({c["code"]})' for c in hits[:15])
            sys.exit(f"「{query}」符合多家公司，請指定：{opts}")
    sys.exit(f"找不到上市/上櫃公司「{query}」（興櫃與已下市公司不在查詢範圍）")


# ---------------------------------------------------------------- MOPS tables
def _num(s: str):
    s = s.replace(",", "").replace("%", "").strip()
    if s in ("", "-", "N/A"):
        return None
    try:
        return float(s)
    except ValueError:
        return s


def parse_rows(page: str) -> list[list[str]]:
    rows = []
    for tr in re.findall(r"<tr>(<td.*?)</tr>", page, re.S):
        cells = re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)
        cells = [html.unescape(re.sub(r"<[^>]+>", " ", c)).replace("\xa0", " ").strip()
                 for c in cells]
        if len(cells) >= 12 and re.fullmatch(r"\w{4,6}", cells[1]):
            rows.append(cells)
    return rows


def _chg(cur, prev):
    if isinstance(cur, float) and isinstance(prev, float) and prev:
        return round((cur - prev) / prev * 100, 2)
    return None


# MOPS 欄位配置隨年度不同：
#   t100sb15  107 年 13 欄（無中位數）／108–112 年 16 欄（無變動%）／113 年 19 欄
#             114 年起 31 欄（新增男女薪資平均數、中位數）
#   t100sb14  107 年 13 欄（無前一年度）／108 年起 15 欄
_T15 = {
    13: ["total_k", "headcount", "avg", "eps", "peer_avg", "peer_eps"],
    16: ["total_k", "headcount", "avg", "avg_prev", "median", "median_prev",
         "eps", "peer_avg", "peer_eps"],
    19: ["total_k", "headcount", "avg", "avg_prev", "avg_chg", "median",
         "median_prev", "median_chg", "eps", "peer_avg", "peer_eps"],
    31: ["total_k", "headcount", "avg", "avg_prev", "avg_chg", "median",
         "median_prev", "median_chg", "eps",
         "male_avg", "male_avg_prev", "male_avg_chg",
         "female_avg", "female_avg_prev", "female_avg_chg",
         "male_median", "male_median_prev", "male_median_chg",
         "female_median", "female_median_prev", "female_median_chg",
         "peer_avg", "peer_eps"],
}
_T14 = {
    13: ["type", "benefit_total_k", "salary_total_k", "headcount", "avg_benefit",
         "avg_salary", "eps", "peer_avg_benefit", "peer_avg_salary", "peer_eps"],
    15: ["type", "benefit_total_k", "salary_total_k", "headcount", "avg_benefit",
         "avg_salary", "avg_salary_prev", "avg_salary_chg", "eps",
         "peer_avg_benefit", "peer_avg_salary", "peer_eps"],
}


def _record(c, layouts):
    n = max(k for k in layouts if k <= len(c))
    rec = {"industry": c[0], "code": c[1], "name": c[2]}
    for key, val in zip(layouts[n], c[3:]):
        rec[key] = val if key == "type" else _num(val)
    return rec


def t15_record(c):
    r = _record(c, _T15)
    r.setdefault("avg_chg", _chg(r.get("avg"), r.get("avg_prev")))
    r.setdefault("median_chg", _chg(r.get("median"), r.get("median_prev")))
    return r


def t14_record(c):
    r = _record(c, _T14)
    r.setdefault("avg_salary_chg", _chg(r.get("avg_salary"), r.get("avg_salary_prev")))
    return r


PARSERS = {"t100sb15": t15_record, "t100sb14": t14_record}


def fetch_table(ds: str, market: str, industry: str, year: int, latest: int,
                refresh: bool) -> list[dict]:
    path = CACHE / f"{ds}_{market}_{industry or 'all'}_{year}.json"

    def produce():
        page = http(MOPS.format(ds=ds), {
            "encodeURIComponent": 1, "step": 1, "firstin": 1,
            "TYPEK": market, "RYEAR": year, "code": industry,
        })
        recs = [PARSERS[ds](r) for r in parse_rows(page)]
        # 最新年度可能尚未申報完畢，不快取空結果；舊年度空結果照樣快取
        return recs if recs or year < latest else None

    if refresh and path.exists():
        path.unlink()
    # 最新年度資料可能陸續補報，快取 3 天；舊年度永久快取
    return cached_json(path, 3 if year >= latest else None, produce) or []


def company_history(co: dict, years: list[int], latest: int, refresh: bool):
    jobs = [(ds, y) for y in years for ds in PARSERS]

    def run(job):
        ds, y = job
        table = fetch_table(ds, co["market"], co["industry"], y, latest, refresh)
        rec = next((r for r in table if r["code"] == co["code"]), None)
        if rec is None:  # 可能當年度產業別或市場不同 → 退回查全市場
            for m in (co["market"], "otc" if co["market"] == "sii" else "sii"):
                full = fetch_table(ds, m, "", y, latest, refresh)
                rec = next((r for r in full if r["code"] == co["code"]), None)
                if rec:
                    table = [r for r in full if r["industry"] == rec["industry"]]
                    break
        return ds, y, rec, table

    with ThreadPoolExecutor(max_workers=3) as ex:
        return list(ex.map(run, jobs))


# ---------------------------------------------------------------- output
def wan(v):  # 仟元 → 萬元
    return "-" if not isinstance(v, (int, float)) else f"{v / 10:,.1f}"


def pct(v):
    return "-" if not isinstance(v, (int, float)) else f"{v:+.2f}%"


def intval(v):
    return "-" if not isinstance(v, (int, float)) else f"{v:,.0f}"


def rank(table, code, key):
    vals = sorted((r for r in table if isinstance(r.get(key), (int, float))),
                  key=lambda r: r[key], reverse=True)
    for i, r in enumerate(vals, 1):
        if r["code"] == code:
            return f"{i}/{len(vals)}"
    return "-"


def render(rows: list[list[str]], headers: list[str]) -> str:
    def w(s):  # CJK 寬度
        return sum(2 if ord(ch) > 0x2E80 else 1 for ch in s)
    widths = [max(w(x) for x in col) for col in zip(headers, *rows)]
    line = lambda r: "  ".join(" " * (wd - w(x)) + x for x, wd in zip(r, widths))
    return "\n".join([line(headers), "  ".join("-" * wd for wd in widths),
                      *map(line, rows)])


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("company", help="公司代號或簡稱，例如 8299 或 群聯")
    ap.add_argument("--from", dest="start", type=int, default=FIRST_YEAR,
                    help=f"起始民國年度（預設 {FIRST_YEAR}）")
    ap.add_argument("--json", action="store_true", help="輸出 JSON")
    ap.add_argument("--refresh", action="store_true", help="忽略快取重新抓取")
    a = ap.parse_args()

    co = find_company(a.company)
    latest = dt.date.today().year - 1911 - 1  # 最新可能有資料的年度
    years = list(range(max(a.start, FIRST_YEAR), latest + 1))
    results = company_history(co, years, latest, a.refresh)

    by = {}
    for ds, y, rec, table in results:
        if rec:
            by.setdefault(y, {})[ds] = (rec, table)

    if a.json:
        rank_key = {"t100sb15": "median", "t100sb14": "avg_salary"}
        print(json.dumps({"company": co, "unit": "仟元/人", "years": {
            y: {ds: {**rec, "industry_rank": rank(t, co["code"], rank_key[ds])}
                for ds, (rec, t) in v.items()}
            for y, v in sorted(by.items())
        }}, ensure_ascii=False, indent=2))
        return

    ind = next((v[ds][0]["industry"] for v in by.values() for ds in v), "?")
    print(f'{co["short"]}（{co["code"]}，{MARKET_NAME[co["market"]]}，{ind}）'
          f'　單位：萬元/人/年　資料來源：公開資訊觀測站\n')

    r15 = []
    for y in sorted(by):
        if "t100sb15" not in by[y]:
            continue
        r, t = by[y]["t100sb15"]
        eps = r.get("eps")
        r15.append([f"{y}({y + 1911})", intval(r.get("headcount")), wan(r.get("avg")),
                    pct(r.get("avg_chg")), wan(r.get("median")), pct(r.get("median_chg")),
                    wan(r.get("peer_avg")), rank(t, co["code"], "median"),
                    f"{eps:.2f}" if isinstance(eps, float) else "-"])
    if r15:
        print("【非主管全時員工薪資】（t100sb15）")
        print(render(r15, ["年度", "員工數", "平均數", "平均變動", "中位數",
                           "中位變動", "同業平均", "中位數產業排名", "EPS"]))
        print()

    rg = []
    for y in sorted(by):
        r = by[y].get("t100sb15", ({},))[0]
        if any(isinstance(r.get(k), float) for k in
               ("male_avg", "female_avg", "male_median", "female_median")):
            rg.append([f"{y}({y + 1911})", wan(r.get("male_avg")), wan(r.get("female_avg")),
                       wan(r.get("male_median")), wan(r.get("female_median"))])
    if rg:
        print("【非主管全時員工性別薪資】（114 年度起揭露）")
        print(render(rg, ["年度", "男性平均", "女性平均", "男性中位數", "女性中位數"]))
        print()

    r14 = []
    for y in sorted(by):
        if "t100sb14" not in by[y]:
            continue
        r, t = by[y]["t100sb14"]
        r14.append([f"{y}({y + 1911})", intval(r["headcount"]), wan(r["avg_salary"]),
                    pct(r["avg_salary_chg"]), wan(r["peer_avg_salary"]),
                    wan(r["avg_benefit"]), wan(r["peer_avg_benefit"]),
                    rank(t, co["code"], "avg_salary")])
    if r14:
        print("【全體員工薪資與福利費用】（t100sb14，含主管）")
        print(render(r14, ["年度", "員工數", "平均薪資", "變動", "同業平均薪資",
                           "平均福利費用", "同業平均福利", "薪資產業排名"]))
        print()

    missing = [y for y in years if y not in by]
    if missing:
        print(f"註：{'、'.join(map(str, missing))} 年度查無資料（尚未申報或當年未上市櫃）")
    print("註：薪資含本薪、獎金、員工酬勞等；「同業平均」為 MOPS 公告之同產業公司平均。")


if __name__ == "__main__":
    main()
