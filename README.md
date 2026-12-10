# CEATS · 公考量化分析系统

[![CI](https://github.com/cykeblaty334/Se_Lab/actions/workflows/ci.yml/badge.svg)](https://github.com/cykeblaty334/Se_Lab/actions/workflows/ci.yml)

> **Civil Service Exam Analysis & Tracking System**
> 面向公务员考试（行测）备考场景的本地量化分析工具 —— 把「感觉复习得不够」变成
> 「哪个模块、哪个考点、差多少」的可量化结论。

软件工程课程设计项目（实验 1 ~ 实验 11 的整合交付物）。

---

## 1. 项目解决什么问题

| 备考痛点 | 具体表现 | 本项目的应对 |
| --- | --- | --- |
| 招考信息碎、乱、杂 | 公告分散在多个官网，容易错过报名节点 | 公告聚合模块：多站点定向抓取 + 关键词标记 + URL 去重 + 断网降级导航 |
| 复习进度难量化 | 「今天做了 60 题」无法说明水平是否提升 | 成绩记录模块：正确率与单题耗时即时计算，历史数据全部落库 |
| 弱项不明确 | 只知道「数量关系差」，说不出差在哪 | 弱项诊断模块：模块/考点两级聚合 + 三维加权评分 + 效率预警 |

## 2. 功能一览

| 模块 | 核心能力 |
| --- | --- |
| 公告聚合 | 抓取国家公务员局 / 广东省人事考试局公告，按关键词（报名、公告、职位表…）标记，重复自动去重；全部站点失败时降级为官方入口链接导航；`scrape --list` 可离线查看已入库公告（无需联网） |
| 成绩记录 | 校验日期、模块、考点、题数、对题数、用时共 6 类输入；支持 `25:30`、`1:05:00`、`1500` 三种用时写法；录入后立即返回正确率与速度等级 |
| 弱项诊断 | 三维加权评分（正确率 0.6 + 效率 0.3 + 稳定性 0.1），定位薄弱考点，预警单题耗时超 60 秒的模块 |
| 可视化 | 五角能力雷达图、正确率与耗时双轴趋势图、模块得分排名图（中文渲染），可用 `--show` 弹窗展示 |
| 知识库 | 行测公式、解题技巧、申论模板共 13 条专家规则，支持关键词与正文模糊检索 |
| 备考计划 | 考试倒计时（每次启动自动提醒）+ 按公考黄金比例把目标总分拆解到各模块，并与当前正确率比对差距 |
| 闪卡抽测 | 从知识库随机抽题，终端手打作答，本地算法自动判分（无需大模型），输出得分、等级与遗漏要点 |
| 错题备忘 | 录入成绩可打 `is_wrong` 标记，支持事后补打/取消；自动生成「今日优先复盘清单」（错题多 + 正确率低 + 耗时长的考点优先） |
| 报告与备份 | 一键导出 Markdown / CSV 诊断报告；一键备份数据库为带时间戳的快照，支持安全还原 |
| 数据管理 | 一键初始化建表与字典、演示数据写入、备考目标设置、录错的记录可删除与纠错 |
| 本地 Web 界面 | 浏览器图形界面（仪表盘 / 录入 / 记录 / 诊断 / 图表 / 计划 / 复盘 / 抽测 / 知识库 / 数据管理），只监听 127.0.0.1；数据管理页可一键抓取公告、上传 Excel 训练统计表导入 |

### 功能特性

- **成绩录入**：支持 `25:30`、`1:05:00`、`1500` 三种用时写法，提交后立即返回正确率与单题耗时等级；非法输入被拦截且不写入数据库。
- **弱项可视化**：五角能力雷达图、正确率与耗时双轴趋势图、模块综合得分排名图，弱项模块自动标红。

## 3. 架构与目录结构

采用「轻界面、重逻辑、数据驱动」的四层架构，依赖方向严格单向（无循环依赖）：

```
展示层 Presentation   main.py（CLI）  webapp.py（本地 Web）  visualizer.py（图表）
        ↓
业务层 Logic         recorder.py  analyzer.py  scraper.py  knowledge.py
                    planner.py   quiz.py      reviewer.py  exporter.py
        ↓
数据层 Data          database.py(DAO)  models.py  config.py  SQLite: data/ceats.db
        ↓
外部依赖 External     招考官网  matplotlib  requests + beautifulsoup4
```

```
Se_Lab/
├── src/
│   ├── __init__.py       包说明与版本
│   ├── config.py         全局配置：路径、阈值、模块/考点字典、知识库种子
│   ├── models.py         领域模型（Module / Topic / PracticeRecord / ReviewItem / QuizResult / ...）
│   ├── database.py       数据访问层：7 张表的建表、索引、增量迁移、CRUD 与聚合查询
│   ├── recorder.py       业务层：成绩录入、输入校验、正确率与效率计算、错题标记
│   ├── analyzer.py       业务层：弱项诊断、三维加权评分、趋势与预警
│   ├── planner.py        业务层：备考倒计时、目标分拆解、差距判定
│   ├── quiz.py           业务层：闪卡抽题、答案归一化与加权覆盖率判分
│   ├── reviewer.py       业务层：错题备忘、复盘优先级排序与知识卡推荐
│   ├── exporter.py       业务层：Markdown / CSV 报告导出、数据库备份与还原
│   ├── importer.py       业务层：Excel 训练统计表批量导入
│   ├── scraper.py        业务层：公告抓取（重试 / 隔离 / 降级导航）
│   ├── knowledge.py      业务层：知识库检索与分类浏览
│   ├── visualizer.py     展示层：雷达图 / 折线图 / 排名图
│   ├── webapp.py         展示层：本地 Web 界面（Flask 路由 + 10 个功能页）
│   ├── templates/        Web 页面模板（base + 10 个功能页）
│   ├── static/style.css  Web 样式表
│   └── main.py           展示层：CLI 入口（19 个子命令 + 交互菜单）
├── tests/                15 个测试文件，395 个用例
├── docs/                 设计图、图表、界面截图与文档
│   ├── diagrams/         用例图×2、系统结构图、模块依赖图、类图、时序图×2、ER 图、流程图
│   ├── charts/           雷达图、趋势图、得分排名图
│   ├── screenshots/      本地 Web 界面截图（仪表盘、录入、记录、诊断、图表、计划、复盘、抽测、知识库、数据管理）
│   ├── 需求规格说明书.md
│   └── CONTRIBUTING.md
├── data/                 SQLite 本地数据库与图表输出（不上传敏感数据）
├── hello.py              实验 1 的环境验证程序
├── requirements.txt
└── README.md
```

## 4. 快速开始

### 4.1 环境要求

- Python 3.10+（开发环境为 3.12.4）
- Windows / macOS / Linux 均可（图表中文渲染在 Windows 下自动使用 Microsoft YaHei）

### 4.2 安装

```bash
git clone https://github.com/cykeblaty334/Se_Lab.git
cd Se_Lab
pip install -r requirements.txt
```

### 4.3 初始化并试跑

```bash
python -m src.main init                    # 建库 + 写入模块/考点/知识库字典
python -m src.main record --module 数量关系 --topic 行程问题 \
       --total 20 --correct 9 --duration 25:30
python -m src.main report                  # 查看弱项诊断报告
python -m src.main chart                   # 生成雷达图 / 趋势图 / 排名图
python -m src.main chart --show            # 生成后弹窗查看（答辩演示用）

python -m src.main plan set --date 2027-11-28 --target 135   # 设定考试日期与目标总分
python -m src.main plan                    # 倒计时 + 各模块建议目标正确率
python -m src.main record --module 资料分析 --total 20 --correct 8 \
       --duration 30:00 --wrong           # --wrong 打上错题标记
python -m src.main review                  # 今日优先复盘清单（错题多 / 正确率低 / 耗时长）
python -m src.main quiz --count 5          # 闪卡抽测，终端手打作答自动判分
python -m src.main export --format all     # 导出 Markdown + CSV 诊断报告
python -m src.main backup                  # 一键备份数据库（带时间戳）
python -m src.main restore                 # 从最新备份还原（还原前自动再备份一次）
```

### 4.4 交互模式

```bash
python -m src.main
```

```
============================================================
 CEATS 公考量化分析系统  v1.1.0
============================================================
 1. 成绩录入        2. 查看历史记录     3. 弱项诊断报告
 4. 生成可视化图表  5. 招考公告抓取     6. 知识库查询
 7. 备考计划/倒计时 8. 闪卡抽测刷题     9. 今日优先复盘
 10. 导出报告      11. 数据备份/还原   12. 标记错题
 13. 删除记录      0. 退出
============================================================
[倒计时] 距离 2027 年国家公务员考试 还有 358 天 | 目标 135 分（行测需 70 分）
```

启动时会自动读取备考计划并打印倒计时提醒；数据库不存在或读取异常时该提醒静默跳过，不影响主流程。

### 4.5 本地 Web 界面（日常使用推荐）

```bash
python -m src.main web            # 默认 http://127.0.0.1:5000/
python -m src.main web --open     # 启动后自动打开浏览器
python -m src.main web --port 8080
```

界面共 10 个功能页，全部复用 CLI 的同一套 Service 层，读写的是同一个 `data/ceats.db`，
因此 CLI 与 Web 可以混用、数据完全一致：

| 页面 | 路径 | 能做什么 |
| --- | --- | --- |
| 仪表盘 | `/` | 4 张指标卡 + 弱项诊断 + 目标差距 + 最近记录 + 三张图表 |
| 成绩录入 | `/record` | 表单录入：考点自动补全、错题勾选、可补录历史日期 |
| 练习记录 | `/records` | 列表筛选（全部 / 只看错题）、标记或取消错题、删除记录 |
| 弱项诊断 | `/report` | 整体概览 + 模块诊断明细 + 效率预警 + 文本版报告 |
| 可视化图表 | `/charts` | 三张图在线查看，一键重新生成 |
| 备考计划 | `/plan` | 设置考试日期与目标分，实时看各模块差距 |
| 今日复盘 | `/review` | 优先复盘清单 + 知识卡片 + 最近错题 |
| 闪卡抽测 | `/quiz` | 网页抽题作答，提交后立即判分并列出遗漏要点 |
| 知识库 | `/knowledge` | 关键词检索或按分类浏览公式 / 技巧 / 模板 |
| 数据管理 | `/data` | 导出 MD/CSV、备份与安全还原、一键抓取公告、上传 Excel 导入、查看数据文件位置 |

![仪表盘](docs/screenshots/01-dashboard.png)

服务只监听 `127.0.0.1`，练习数据不会离开本机；关闭终端窗口即停止服务。

## 5. 命令参考

| 命令 | 说明 | 常用参数 |
| --- | --- | --- |
| `init` | 初始化数据库与字典数据（幂等，不会清空历史记录） | — |
| `record` | 录入一条练习记录 | `--module --total --correct --duration [--topic --date --note --wrong]` |
| `import` | 从 Excel 训练统计表批量导入历史练习记录 | `--file` / `--note` |
| `list` | 查看最近练习记录 | `--limit` / `--wrong` |
| `report` | 输出文本弱项诊断报告 | `--days` / `--start` / `--end` |
| `chart` | 生成三张分析图表（交互菜单中选 4 会自动弹窗） | `--days` / `--show` |
| `plan` | 查看倒计时与各模块建议目标正确率、当前差距 | — |
| `plan set` | 设置考试名称、日期、目标总分与申论预期分 | `--date --target --essay --name` |
| `quiz` | 闪卡抽测（从知识库随机抽题并自动判分） | `--count` / `--category` / `--stats` |
| `review` | 生成今日优先复盘清单 | `--days` / `--top` |
| `note` | 补打或取消某条记录的错题标记 | `--id` / `--clear` |
| `delete` | 删除一条录错的记录（默认二次确认，脚本调用可加 `--yes`） | `--id` / `--yes` |
| `web` | 启动本地 Web 界面（浏览器访问，只监听 127.0.0.1） | `--host` / `--port` / `--open` |
| `export` | 导出 Markdown / CSV 诊断报告 | `--format md\|csv\|all` / `--out` |
| `backup` | 备份数据库为带时间戳的快照（空库会拒绝，防止生成无意义的空快照） | `--list` |
| `restore` | 从备份文件还原数据库（还原前自动再备份一次当前库） | `--file`（留空用最新备份） |
| `scrape` | 抓取招考公告并入库（`--list` 只查看已入库公告，不联网） | `--keywords --limit --list` |
| `kb` | 知识库检索或按分类浏览 | `--keyword` / `--category` |
| `demo` | 写入演示数据（便于演示与出图） | `--days` |
| `menu` | 进入交互式菜单（无参数时的默认行为） | — |

## 6. 核心算法

### 6.1 弱项诊断

```
综合得分 = 0.6 × 正确率分 + 0.3 × 效率分 + 0.1 × 稳定性分

正确率分 = 模块加权正确率（0~1）
效率分   = min(1, 45 / 单题平均耗时秒数)          # 45 秒/题为满分基准
稳定性分 = max(0, 1 - 正确率标准差 / 0.2)         # 波动越小分越高
```

- 综合得分 < 60 判为**弱项**；未练习的模块**不参与评分**，统一排在结果末尾；
- 单题耗时 > 60 秒的模块进入**效率预警**；
- 所有阈值与权重集中在 [src/config.py](src/config.py)，可按个人情况调整。

### 6.2 目标分拆解（黄金比例缩放）

```
建议正确率 = 黄金基准正确率(GOLDEN_RATIO) × 目标总分 / 135
最终取值   = clamp(建议正确率, 30%, 95%)
```

黄金基准为 135 分档：言语 75%、判断 75%、资料 85%、数量 60%、常识 55%。
以 135 分为基准按比例缩放，既保证目标分与各模块难度分布自洽，又避免出现 100% 这类不现实目标。
行测目标分 = 目标总分 − 申论预期分，再由各模块参考满分（合计 100 分）换算成模块建议得分。

### 6.3 闪卡判分（本地算法，无需大模型）

1. **归一化**：全角转半角、`×`/`x`/`X` 统一为 `*`、统一小写，中文标点归一；
2. **片段切分**：按空白与标点切分标准答案，得到若干「要点片段」（保留空白切分，避免中文片段粘连）；
3. **加权覆盖率**：公式变量与数字等字母数字片段权重 2，中文片段权重 1；

```
得分 = 100 × 命中片段权重和 / 全部片段权重和
```

- 作答完全包含标准答案（去空白后）直接记 100 分；
- ≥ 60 分判定通过，并按 100 / 85 / 60 分档输出「完全正确 / 基本正确 / 部分正确 / 需加强」；
- 未作答记 0 分，同时列出**遗漏要点**便于针对性复习。

### 6.4 复盘优先级

```
优先级 = 3.0 × 错题数 + 2.0 × (1 − 正确率) + 1.5 × max(0, 单题耗时 / 45 − 1)
```

在最近 30 天的考点聚合数据上计算，取优先级最高的 3 个考点，并自动附带对应知识库卡片。
权重组合同样可在 [src/config.py](src/config.py) 中调整。

只有满足以下任一条件的考点才会进入清单，避免为了凑满条数而推荐已掌握良好的考点：

```
错题数 > 0  或  正确率 < 60%  或  单题耗时 > 45 秒
```

若窗口内所有考点状态都正常，清单会直接说明"均未触发复盘条件"，而不是列出健康考点。

## 7. 测试

```bash
python -m pytest tests -q --cov=src --cov-report=term-missing
python -m flake8 src tests      # 静态检查：PEP 8 + 行宽 100，当前零告警
```

当前状态：**395 个用例全部通过，语句覆盖率 93%**
（config / knowledge / planner / quiz / exporter 100%，recorder / reviewer 99%，
analyzer / models / visualizer / scraper 97%，database / importer / webapp 96%，main 76%）

测试不依赖真实网络与真实数据库：数据库使用临时文件或内存库，
网络请求通过可注入的 `Session` 桩对象替换。


### 7.1 性能基准

| 场景 | 数据规模 | 实测耗时（含进程启动） |
| --- | --- | --- |
| `report` 全量诊断 | 196 条记录 / 2885 题 | 约 1.35 秒 |
| `chart` 生成三张图 | 同上 | 约 2.43 秒 |
| 聚合查询（模块 / 考点） | 同上 | 0.01 秒量级 |

耗时里 Python 解释器启动与 Matplotlib 字体加载占主要部分；数据库聚合本身在
0.01 秒量级，远低于 NFR-PERF-01 要求的 0.5 秒。

### 7.2 两套数据源

默认读取 `data/ceats.db`。演示或测试时可整体重定向，互不影响：

```bash
python -m src.main report                                  # 默认库
CEATS_DATA_DIR=/path/to/real python -m src.main report      # 指定目录
```

Windows PowerShell：

```powershell
$env:CEATS_DATA_DIR = "D:\path\to\real_data"
python -m src.main report
```

Excel 汇总表可用 `import` 批量写入（支持"模块 / 总题数 / 错题数"三行块结构）：

```bash
python -m src.main import --file 训练题统计表.xlsx
```

也可以在 Web 界面「数据管理」页直接上传同一张表（填好备注后点「上传并导入」），与命令行的结果完全一致。

## 8. 数据安全说明

- 所有练习成绩仅保存在本地 `data/ceats.db`，不上传任何服务器；
- 爬虫只抓取公开列表页的标题与链接，遵守 robots 协议、低频访问、不抓取正文；
- 抓取失败时不会阻塞程序，而是给出明确原因并降级为官方入口导航；
- 备份使用 SQLite 官方 `Connection.backup` 接口生成一致性快照，避免直接复制文件时
  写到一半的脏数据；还原前会校验文件头与核心表，并**自动再备份一次当前库**，
  防止误还原覆盖已有成绩。

## 9. 技术栈

Python 3.12 · SQLite 3 · requests · BeautifulSoup4 + lxml · Matplotlib · Flask（本地 Web 界面）
· openpyxl（Excel 导入）· pytest / pytest-cov · Git / GitHub · GitHub Actions（CI）

## 10. 开发约定

分支策略、提交信息格式与代码审查要求见 [docs/CONTRIBUTING.md](docs/CONTRIBUTING.md)。

## 11. 交付物

课程设计交付文档集中放在 [`deliverables/`](deliverables/)：

| 文件 | 说明 |
| --- | --- |
| `软件工程实验报告.docx` / `.pdf` | 实验 1–10 完整实验报告（64 页，含设计图、截图与实测输出） |
| `CEATS 项目说明与演示手册.docx` | 12 章使用手册：源码逐文件详解、复现指南、答辩脚本、15 个预设问答、排错 FAQ |
| `CEATS 课程设计展示.pptx` / `（2分钟版）.pptx` | 演示用 PPT（10 页完整版 / 5 页精简版） |
| `CEATS 答辩演示提词卡.docx` | 12 步现场演示命令与讲解词 |
