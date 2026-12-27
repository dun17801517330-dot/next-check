# Replication · 数据、方法和复现

This directory contains the experiment snapshot, analysis programs and tests. No upstream model calls are made. Run the commands below from this directory. Python 3.12.2, NumPy 2.3.2 and PowerShell 7.7 were used for the reference run.

[完整证据表](docs/evidence-v03.md) · [早期方案](docs/protocol.md) · [棋局复测方案](docs/v03-plan.md) · [跨任务方案](docs/transfer-plan.md)

## 复算存档

~~~sh
python -m pip install -r requirements.txt
python -m unittest discover -s tests
python src/analyze.py
python src/estimates.py
python src/sensitivity.py
python src/opportunity.py
python src/panel.py
python src/contrast.py
~~~

上述程序用本地文件计算，安装依赖后无需联网。部分运行结果写入 tmp。重放棋局时，分别启动新 PowerShell 进程，输出与归档逐行比较。

~~~powershell
pwsh -NoProfile -File ./replay.ps1
pwsh -NoProfile -File ./replicate.ps1
~~~

## 文件索引

| 文件 | 用途 |
|---|---|
| [external.json](data/v03/external.json) | 两套公开记录的来源版本与汇总。各科第一行为校准，第二行为留出。四格顺序为都错、错转对、对转错、都对 |
| [metrics.json](data/v03/metrics.json) | 原方案估计，含按开局重抽的区间和相同名额、模拟数下的结果 |
| [robust.json](data/v03/robust.json) | 更换拆分、移除异常科目与逐科排除的敏感性分析 |
| [panel.csv](data/v03/panel.csv) | Zhang 附录 F 表 11 至 13 的对应行号和修订相对初答的差值，每单位 0.01 个百分点 |
| [opportunity.json](data/v03/opportunity.json) | 首选被判为必输的六个局面及穷举逃脱结果 |
| data/archive | 重放用的旧开局、棋谱、对照回放与拟合权重 |
| data 和 data/v03 的 design.txt、results.txt | 原批及复测批的分叉分配与每个分支的完整棋谱 |
| data/v03/probes.txt | 对错误候选和首选执行反击校验的结果 |

设计行字段为开局号、黑白对阵、指定可自由决策回合和四手起始坐标。坐标按 15×15 行主序从 0 起算。结果行依次为开局号、对阵、指定回合、干预前手数、困难标记、实际调度、分支、胜方、完整棋谱。未到达的行只有开局号、对阵和 skip。

探针行依次为开局号、对阵、额外模拟数、第八与第一候选各自的反击格（−1 表示无）、两种检查的额外模拟数、前八候选、方案、胜者和棋谱。G 为原排序，X 借用第八候选的反击，L 直接查首选。最终选项始终限定为前七。

## 上游版本与范围

- [RouteLLM](https://github.com/lm-sys/RouteLLM/tree/0b64fdafe049e596a3f5657c219329f24af24198/routellm/evals/mmlu) 的 57 科对错列、科目索引和排除列表。
- [SelfCorrect Agent](https://github.com/czx6365/agent_selfcorrect/tree/095311ae689eec683890adb260f519eef97bde84/self-correct-agent/results) 的数学、代码逐题记录。
- [Zhang，附录 F](https://arxiv.org/pdf/2609.35832#page=18) 的三个汇总表。按模型名称配对后保存行号和差值，未用测试集名义大小反推题目数。

需要从原始 GitHub 文件重建汇总时，在干净副本中运行 python src/extract_public.py --fetch。此可选步骤要联网，只读取固定提交中的公开文本并比较汇总，未附带上游原始题库或完整模型输出。已有 tmp/evidence 缓存时脚本先读本地副本。旧版 src/review.py 的输入只含二元分数和是否接受。新项目根目录的 nextcheck.py 可记录第三答案和弃答，两种表格格式不同。

原始研究在本地保留了方案的时间线。此发布快照不含早期私人工作历史，不等于第三方预注册。
