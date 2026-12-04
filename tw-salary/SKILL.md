---
name: tw-salary
description: 查詢台灣上市/上櫃公司歷年員工薪資與福利（薪資中位數、平均年薪、同業/產業平均、福利費用、產業排名、男女薪資），資料來自公開資訊觀測站。當使用者說「幫我搜尋 XX 薪水」「XX 薪資」「XX 員工福利」「XX 年薪多少」或比較多家台灣公司薪水時使用。Look up historical employee salary & benefit data (median / average pay, industry peers) for Taiwan-listed (TWSE/TPEx) companies.
license: MIT
compatibility: Requires Python 3.9+ and internet access to mopsov.twse.com.tw, openapi.twse.com.tw and www.tpex.org.tw.
---

# 台灣上市櫃公司薪資查詢

資料來自公開資訊觀測站（MOPS）官方申報：
- **t100sb15 非擔任主管職務之全時員工薪資**：平均數、中位數、同業平均、EPS。107 年度起；中位數 108 年度起；男女薪資 114 年度起
- **t100sb14 員工福利費用及薪資費用**：含主管的全體員工平均薪資、平均福利費用、同業平均

## 使用方式

腳本位於本 SKILL.md 同目錄下的 `scripts/tw_salary.py`，只需 Python 3.9+ 標準函式庫：

```bash
python3 <本 skill 目錄>/scripts/tw_salary.py <公司簡稱或代號> [--from 民國年] [--json] [--refresh]
```

- 第一次查詢某產業約需 20–40 秒（MOPS 回應慢），之後走快取（`~/.cache/tw-salary/`）幾乎即時。
- 名稱有多筆符合時腳本會列出候選公司；挑出最可能的一家，或詢問使用者。
- 查不到時，可能是興櫃、未上市或已下市公司（例如群暉），請告知使用者並提供名稱相近的候選。
- 比較多家公司：逐一執行（或用 `--json`），整理成一張比較表。

## 回覆格式

1. 用表格列出歷年**中位數**、**平均數**（非主管全時員工）、**同業平均**、產業排名、EPS；單位為萬元/年。
2. 補充全體員工平均薪資與**平均福利費用**；若有男女薪資也列出。
3. 2–4 句重點解讀：趨勢、與同業差距、薪資與 EPS 的連動（台灣科技業薪資含員工酬勞，獲利好壞影響很大）、員工組成（產線人員比例高會拉低中位數）。
4. 註明資料來源與限制：
   - 非主管薪資不含經理人；全體平均含主管
   - 數字為年度總薪酬（含獎金、員工酬勞），不是月薪 × 12
   - 「同業平均」依公司所屬市場（上市/上櫃）與產業別計算，跨市場不可直接比
   - 僅涵蓋上市/上櫃公司；資料僅供參考，以公開資訊觀測站公告為準
