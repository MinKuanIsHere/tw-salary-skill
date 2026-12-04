# tw-salary: Taiwan Listed Company Salary Lookup Skill

**English** | [繁體中文](README.zh-TW.md)

An [Agent Skill](https://agentskills.io) that works with any AI coding agent supporting the open `SKILL.md` standard, including Claude Code, OpenAI Codex, Gemini CLI and GitHub Copilot. Ask your agent something like "幫我搜尋群聯薪水" ("look up Phison's salaries") and it fetches the company's **historical** employee salary median, average annual pay, industry peer average, benefit expenses and industry ranking from the Market Observation Post System (MOPS), then presents them as tables with a short analysis.

It also works as a standalone command-line tool, so agents without skill support can still use it.

## Features

- Look up TWSE-listed and TPEx (OTC) companies by **short name or stock code** (e.g. `群聯`, `2330`, `聯發科`)
- Yearly salary **average and median** for full-time non-managerial employees since fiscal year ROC 107 (2018), with year-over-year change
- **Industry peer average**, and the company's **rank** by median within its industry
- Average **salary expense and benefit expense** per employee for all employees (including managers)
- **Salary by gender** (average and median), disclosed from fiscal year ROC 114 (2025)
- Compare multiple companies; `--json` output for use by other programs
- Python standard library only, nothing to install; results are cached automatically

## Installation

Requires Python 3.9 or later. The skill is the `tw-salary/` folder: copy it into your agent's skills directory.

```bash
git clone https://github.com/MinKuanIsHere/tw-salary-skill.git

# Cross-agent location, read by Codex, Gemini CLI and GitHub Copilot
cp -r tw-salary-skill/tw-salary ~/.agents/skills/            # personal (all projects)
cp -r tw-salary-skill/tw-salary <your-project>/.agents/skills/  # one project only
```

Skills directories by agent (check your agent's docs for the latest list):

| Agent | Personal | Project |
|---|---|---|
| [Claude Code](https://code.claude.com/docs/en/skills) | `~/.claude/skills/` | `.claude/skills/` |
| [OpenAI Codex](https://developers.openai.com/codex/skills) | `~/.agents/skills/` | `.agents/skills/` |
| [Gemini CLI](https://geminicli.com/docs/cli/skills/) | `~/.gemini/skills/` or `~/.agents/skills/` | `.gemini/skills/` or `.agents/skills/` |
| [GitHub Copilot](https://docs.github.com/en/copilot/concepts/agents/about-agent-skills) | `~/.copilot/skills/` | `.github/skills/`, `.agents/skills/` or `.claude/skills/` |
| [Hermes Agent](https://github.com/NousResearch/hermes-agent) | `~/.hermes/skills/` (recommended) | `.hermes/skills/` or `.agents/skills/` (run `hermes skills trust` in the repo first; not picked up in `hermes -z` one-shot mode in our tests) |

Restart the agent after installing so it picks up the skill.

### Network access (Codex and other sandboxed agents)

The script needs internet access to fetch data from MOPS and the exchange OpenAPIs. Some agents run commands in a sandbox that blocks the network by default; Codex's `workspace-write` sandbox is one of them, so lookups may fail or ask for approval. To allow network access in Codex, add this to `~/.codex/config.toml`:

```toml
[sandbox_workspace_write]
network_access = true
```

Or enable it for a single run:

```bash
codex -c sandbox_workspace_write.network_access=true
```

### Agents without skill support

Any agent that can run shell commands can use the script directly. Add a note like this to the agent's instruction file (for example `AGENTS.md`):

```markdown
To look up salary data for a Taiwan-listed company, run
`python3 <path>/tw-salary/scripts/tw_salary.py <company name or stock code>`
and follow the response guidelines in `<path>/tw-salary/SKILL.md`.
```

## Usage

### In your agent

```
幫我搜尋群聯薪水                         (Look up Phison's salaries)
比較台積電、聯發科、瑞昱的薪水            (Compare TSMC, MediaTek and Realtek)
Look up the salary history of 2330
```

### Command line

```bash
python3 tw-salary/scripts/tw_salary.py 群聯
python3 tw-salary/scripts/tw_salary.py 2330 --from 112   # from fiscal year ROC 112 (2023)
python3 tw-salary/scripts/tw_salary.py 聯發科 --json      # JSON output (unit: NT$ thousand per person)
python3 tw-salary/scripts/tw_salary.py 瑞昱 --refresh     # ignore the cache and refetch
```

Cache location: `$TW_SALARY_CACHE`, or `~/.cache/tw-salary/` if unset.

### Sample output

Output labels are in Traditional Chinese. Unit: NT$10,000 per person per year. Years are shown as ROC year (Gregorian year).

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

| Label | Meaning |
|---|---|
| 非主管全時員工薪資 | Salary of full-time non-managerial employees |
| 員工數 / 平均數 / 中位數 | Headcount / average / median |
| 平均變動 / 中位變動 | YoY change of average / median |
| 同業平均 | Industry peer average |
| 中位數產業排名 | Rank by median within the industry |
| 性別薪資（男性 / 女性） | Salary by gender (male / female) |
| 全體員工薪資與福利費用 | Salary and benefit expenses, all employees incl. managers |
| 平均薪資 / 平均福利費用 | Average salary expense / average benefit expense |

## Data Sources

All salary figures come from filings that listed companies are legally required to submit, published by the regulators:

| Data | Source | URL |
|---|---|---|
| Salary of full-time non-managerial employees (t100sb15) | Market Observation Post System (MOPS), Taiwan Stock Exchange | https://mopsov.twse.com.tw/mops/web/t100sb15 |
| Employee benefit and salary expenses (t100sb14) | Market Observation Post System (MOPS), Taiwan Stock Exchange | https://mopsov.twse.com.tw/mops/web/t100sb14 |
| Listed company profiles (code, short name, industry) | Taiwan Stock Exchange OpenAPI | https://openapi.twse.com.tw/v1/opendata/t187ap03_L |
| OTC company profiles (code, short name, industry) | Taipei Exchange (TPEx) OpenAPI | https://www.tpex.org.tw/openapi/v1/mopsfin_t187ap03_O |

Reference project: [twjackysu/TWSEMCPServer](https://github.com/twjackysu/TWSEMCPServer).

### Metrics

- **Non-managerial full-time employee salary** excludes managers, so it better represents typical employees.
- **All-employee average salary / benefit expense** includes managers and may be pulled up by senior executives.
- Salary is **total annual compensation** (base pay, overtime, bonuses, employee profit sharing, etc.), not monthly pay × 12.
- **Industry peer average** is computed by MOPS per market (listed / OTC) and industry category. Peer averages for listed and OTC companies are not directly comparable.
- **Industry rank** is computed by this tool from filings of companies in the same year, market and industry category.

## Limitations

- Only **TWSE-listed and TPEx (OTC)** companies are covered. Emerging-stock, unlisted and delisted companies are not available.
- Data for the latest fiscal year is published gradually after companies file their annual reports (around May–July each year).
- MOPS responds slowly; the first lookup for an industry takes about 20–40 seconds. Please avoid heavy or high-frequency querying, which burdens a public service.
- If MOPS changes its page format, parsing may break. Please open an issue if you notice this.

## Disclaimer

- This is an **unofficial** personal project. It is **not affiliated** with the Taiwan Stock Exchange, the Taipei Exchange, MOPS or any listed company.
- Data is scraped and parsed automatically from public sources and **may contain errors or delays** due to source corrections, format changes or parsing mistakes. The original data published on [MOPS](https://mopsov.twse.com.tw/) prevails.
- Reported averages and medians depend on workforce composition (e.g. share of production-line staff), bonus and profit-sharing payouts and other factors. They **do not represent the actual pay of any specific position or individual**.
- This tool and its output are **for reference only** and do not constitute advice for job seeking, salary negotiation, investment or any other decision. Users should verify the data themselves and use it at their own risk. The author is not liable for any direct or indirect loss.
- Please comply with the terms of use of each data source when using this tool.

## License

[MIT License](LICENSE) © 2026 MinKuanIsHere
