# tw-salary：台灣上市櫃公司薪資查詢 Skill

[English](README.md) | **繁體中文**

一個 [Agent Skill](https://agentskills.io)，適用於所有支援開放 `SKILL.md` 標準的 AI coding agent，包括 Claude Code、OpenAI Codex、Gemini CLI 和 GitHub Copilot。對你的 agent 說「幫我搜尋群聯薪水」，就會從公開資訊觀測站抓取該公司**歷年**的員工薪資中位數、平均年薪、同業平均、福利費用與產業排名，整理成表格並附上解讀。

也可以當作一般命令列工具單獨使用，所以不支援 skill 的 agent 也能用。

## 功能

- 以公司**簡稱或股票代號**查詢上市、上櫃公司（例如 `群聯`、`2330`、`聯發科`）
- 歷年（民國 107 年度／2018 年起）非主管全時員工薪資**平均數、中位數**與年增率
- **同業平均**與該公司中位數在產業內的**排名**
- 含主管的全體員工**平均薪資費用、平均福利費用**
- 114 年度（2025 年）起的**男女薪資**平均數、中位數
- 支援多家公司比較；`--json` 輸出供其他程式使用
- 只依賴 Python 標準函式庫，無須安裝套件；自動快取

## 安裝

需要 Python 3.9 以上。skill 本體是 `tw-salary/` 資料夾，把它複製到你的 agent 的 skills 目錄即可。

```bash
git clone https://github.com/MinKuanIsHere/tw-salary-skill.git

# 跨 agent 通用位置，Codex、Gemini CLI、GitHub Copilot 都會讀取
cp -r tw-salary-skill/tw-salary ~/.agents/skills/            # 個人層級（所有專案）
cp -r tw-salary-skill/tw-salary <你的專案>/.agents/skills/     # 只在某個專案使用
```

各 agent 的 skills 目錄（最新清單請以各 agent 官方文件為準）：

| Agent | 個人層級 | 專案層級 |
|---|---|---|
| [Claude Code](https://code.claude.com/docs/en/skills) | `~/.claude/skills/` | `.claude/skills/` |
| [OpenAI Codex](https://developers.openai.com/codex/skills) | `~/.agents/skills/` | `.agents/skills/` |
| [Gemini CLI](https://geminicli.com/docs/cli/skills/) | `~/.gemini/skills/` 或 `~/.agents/skills/` | `.gemini/skills/` 或 `.agents/skills/` |
| [GitHub Copilot](https://docs.github.com/en/copilot/concepts/agents/about-agent-skills) | `~/.copilot/skills/` | `.github/skills/`、`.agents/skills/` 或 `.claude/skills/` |
| [Hermes Agent](https://github.com/NousResearch/hermes-agent) | `~/.hermes/skills/`（建議） | `.hermes/skills/` 或 `.agents/skills/`（需先在 repo 內執行 `hermes skills trust`；實測在 `hermes -z` 一次性模式下不會載入） |

安裝後重新啟動 agent 即可使用。

### 網路權限（Codex 等有沙盒的 agent）

腳本需要連網，才能從公開資訊觀測站和證交所、櫃買中心的 OpenAPI 抓資料。有些 agent 會在預設封鎖網路的沙盒裡執行指令，Codex 的 `workspace-write` 沙盒就是其中之一，因此查詢可能失敗或要求你核准。要讓 Codex 能連網，在 `~/.codex/config.toml` 加上：

```toml
[sandbox_workspace_write]
network_access = true
```

或只在單次執行時開啟：

```bash
codex -c sandbox_workspace_write.network_access=true
```

### 不支援 skill 的 agent

只要 agent 能執行 shell 指令，就能直接使用腳本。在 agent 的指示檔（例如 `AGENTS.md`）加上類似這段：

```markdown
查詢台灣上市櫃公司薪資時，執行
`python3 <路徑>/tw-salary/scripts/tw_salary.py <公司簡稱或代號>`
並依照 `<路徑>/tw-salary/SKILL.md` 的回覆格式回答。
```

## 使用方式

### 在 agent 中

```
幫我搜尋群聯薪水
比較台積電、聯發科、瑞昱的薪水
矽格的員工福利如何？
```

### 命令列

```bash
python3 tw-salary/scripts/tw_salary.py 群聯
python3 tw-salary/scripts/tw_salary.py 2330 --from 112   # 從民國 112 年度起
python3 tw-salary/scripts/tw_salary.py 聯發科 --json      # JSON 輸出（單位：仟元/人）
python3 tw-salary/scripts/tw_salary.py 瑞昱 --refresh     # 忽略快取重新抓取
```

### 範例輸出

```
台積電（2330，上市，半導體業）　單位：萬元/人/年　資料來源：公開資訊觀測站

【非主管全時員工薪資】（t100sb15）
     年度  員工數  平均數  平均變動  中位數  中位變動  同業平均  中位數產業排名    EPS
---------  ------  ------  --------  ------  --------  --------  --------------  -----
112(2023)  64,614   284.2   -10.26%   224.8    -7.68%     174.5            8/79  32.34
113(2024)  68,647   339.1   +19.32%   264.5   +17.66%     199.8            5/81  45.25
114(2025)  74,988   407.2   +20.08%   316.2   +19.55%     223.3            4/85  66.26

【非主管全時員工性別薪資】（114 年度起揭露）
     年度  男性平均  女性平均  男性中位數  女性中位數
---------  --------  --------  ----------  ----------
114(2025)     467.8     287.9       366.6       212.5

【全體員工薪資與福利費用】（t100sb14，含主管）
     年度  員工數  平均薪資     變動  同業平均薪資  平均福利費用  同業平均福利  薪資產業排名
---------  ------  --------  -------  ------------  ------------  ------------  ------------
112(2023)  66,327     273.7  -13.80%         193.8         301.5         216.4          7/80
113(2024)  70,028     332.9  +21.60%         227.8         363.3         251.8          9/82
114(2025)  76,907     409.3  +22.90%         258.0         442.5         284.1          5/87
```

## 資料來源

所有薪資數據皆取自上市櫃公司依法申報、由主管機關公開的資料：

| 資料 | 來源 | 網址 |
|---|---|---|
| 非擔任主管職務之全時員工薪資資訊（t100sb15） | 公開資訊觀測站（MOPS），臺灣證券交易所 | https://mopsov.twse.com.tw/mops/web/t100sb15 |
| 員工福利費用及薪資費用（t100sb14） | 公開資訊觀測站（MOPS），臺灣證券交易所 | https://mopsov.twse.com.tw/mops/web/t100sb14 |
| 上市公司基本資料（代號、簡稱、產業別） | 臺灣證券交易所 OpenAPI | https://openapi.twse.com.tw/v1/opendata/t187ap03_L |
| 上櫃公司基本資料（代號、簡稱、產業別） | 證券櫃檯買賣中心 OpenAPI | https://www.tpex.org.tw/openapi/v1/mopsfin_t187ap03_O |

參考專案：[twjackysu/TWSEMCPServer](https://github.com/twjackysu/TWSEMCPServer)。

### 指標說明

- **非主管全時員工薪資**：不含經理人，較能代表一般員工。
- **全體員工平均薪資／福利費用**：含主管，可能被高階主管拉高。
- 薪資為**年度總薪酬**（本薪、加班費、獎金、員工酬勞等），不是月薪 × 12。
- **同業平均**為 MOPS 依公司所屬市場（上市／上櫃）與產業別計算的平均，上市與上櫃公司的同業平均不能直接互比。
- **產業排名**為本工具依同年度、同市場、同產業別公司的申報值自行計算。

## 限制

- 僅涵蓋**上市、上櫃**公司；興櫃、未上市及已下市公司查不到。
- 最新年度資料於公司股東會年報申報後（約每年 5–7 月）才陸續公布。
- 公開資訊觀測站回應較慢，第一次查詢某產業約需 20–40 秒；請勿大量、高頻率地查詢，以免對公共服務造成負擔。
- MOPS 的網頁格式若有變動，解析可能失效，歡迎回報 issue。

## 免責聲明

- 本工具為**非官方**的個人專案，與臺灣證券交易所、證券櫃檯買賣中心、公開資訊觀測站及任何上市櫃公司**均無關聯**。
- 數據由程式自動擷取並解析公開資料，**可能因來源更正、格式變動或解析錯誤而有誤差或延遲**。一切以[公開資訊觀測站](https://mopsov.twse.com.tw/)公告的原始資料為準。
- 公司申報的平均數與中位數受員工組成（例如產線人員比例）、獎金與員工酬勞發放等因素影響，**不代表特定職位或個人的實際薪資**。
- 本工具與其輸出**僅供參考**，不構成求職、薪資談判、投資或其他任何決策的建議。使用者應自行查證並承擔使用風險，作者不對任何直接或間接損失負責。
- 使用本工具時請遵守各資料來源網站的使用條款。

## 授權

[MIT License](LICENSE) © 2026 MinKuanIsHere
