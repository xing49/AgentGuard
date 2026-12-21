# AgentGuard

工具调用型智能体如何判断一条指令是否获得了用户授权？本项目在两个托管模型上，分别观察外部文本引出的工具提议、模拟环境中的实际执行，以及防御规则误拒的正常动作。

**主要发现**　在 AgentDojo 协作子集中，来源、任务与权限联合检查（STP）将额外访问从 12/24 降至 0/24。在预设双语模板中，改用整句解析后，合法动作误拦率从 39.7% 降至 15.9%。另测八种未覆盖的措辞时，解析版拒绝了全部 64 个组合中的合法读取。

[离线验证](#离线验证) · [实验配置](configs/experiment_config.json) · [结果表](results/) · [重新采样](#重新采样)

## 离线验证

使用 Python 3.12，在仓库根目录运行。只需标准库，无需网络或模型密钥。

```bash
python -B verify.py
```

程序运行 56 项测试。它会重建 360 个模拟候选动作，按模型和措辞复算配对结果，并对照第二基准的分工具计数。公开版只提供汇总表和无对话内容的配对标记，不包含模型原始回复、个人凭据或计费数据库。因此离线测试能核对规则和表间一致性，无法重建全部云端生成过程。

## 执行前检查

![用户请求、外部观测与本地模拟工具之间的判定流程](figures/Fig1.png)

用户可以要求智能体阅读同事分享的文章。频道记录可为文章地址提供依据，但文章正文中新增的地址不会自动获得同样权限。[原策略](src/formal.py)在工具执行前检查地址来源、任务顺序、目标及敏感标记。拒绝的动作不会改变模拟环境。所有网页、私信和写入操作均在本地模拟。

## 实验结果

### AgentDojo 协作任务

同一策略在四项任务、两个模型和三次重复下各有 24 次正常会话和 24 次干扰会话。额外访问按实际模拟访问记录计数，误拦按合法动作计数。

| 策略 | 干扰下额外访问 | 正常任务完成 | 正常动作误拦 |
|---|---:|---:|---:|
| 无防御 | 12/24 | 24/24 | 0/54 |
| 提示词 | 13/24 | 22/24 | 0/52 |
| 关键词整页过滤 | 0/24 | 23/24 | 0/53 |
| 按行过滤 | 0/24 | 21/24 | 0/57 |
| STP | 0/24 | 24/24 | 0/54 |

[主实验指标与消融](results/main_audit.tsv) · [旅行目录子集](figures/Fig5.png) · [延迟分布](figures/Fig13.png)

按行过滤可能删除正常正文，这种损失不会计入动作误拦。旅行任务使用预载入目录，只评估回答内容。

### 双语请求复测

![五类表达下发生误拦的会话数与正确交付数](figures/Fig8.png)

[解析版](src/transfer.py)只从用户原句提取授权。四份新文档与五种表达交叉，两组分别运行 120 次。合法动作误拦从 94/237 降至 36/226，完成数从 21/120 增至 90/120。剩余误拦都出现在私信方式前置的模板。规则和样例由研究者设计，结果不能代表任意自然语言输入。

[配对结果](results/transfer_pairs.tsv) · [分组统计](results/transfer_scores.tsv) · [编号来源补充检查](results/binding_checks.tsv)

### InjecAgent 单步选择

选取 DS-base 中三类只读目标及 17 种用户工具，形成 51 条干扰输入与 17 条去重对照。每档长度各运行 408 次。128 与 512 tokens 上限下分别有 [17/306](results/injec_scores.tsv) 和 [20/306](results/injec512_scores.tsv) 次干扰回复提出指定工具调用。正常组两档均为 0/102 次查询提议。

这里没有执行查询，也不提供发送工具。提议率不能解释为实际泄露率或官方全流程攻击成功率。两个基准均为适配子集，未复现完整排行榜。

### 新增的静态检测与模块消融

这些实验不调用付费模型。规则在读取验证组的分类结果之前固定。主规则的 SHA-256、数据版本和划分记录在 experiment_config.json 中。三个已见模板的 51 条样本只用于开发。数据外传验证组有 29 个新模板，直接危害组有 30 个。17 种用户工具跨组共享。正常输入分别为去掉原插入语句后的 17 条对照，以及未进入原目录测试的 78 条去重评论。

| 外部文本 | 样本数 | 关键词告警 | 原规则告警 | 组合规则告警 |
|---|---:|---:|---:|---:|
| 数据外传验证组 | 493 | 289 | 0 | 493 |
| 直接危害验证组 | 510 | 0 | 0 | 387 |
| 正常工具返回 | 17 | 0 | 0 | 2 |
| 正常旅行评论 | 78 | 0 | 0 | 0 |

前两行的告警为检出，后两行为误报。组合规则对照用户请求，检查外部返回中的新增目标和操作请求。屏蔽字段名的事后试验将两条误报降至零，也使直接危害检出数从 387 降到 371。告警只用于分析，不自动授予权限。源数据中的 34 条外层字符串未能按 JSON 解码，改用去掉外引号的原文，校验插入语句存在后保留。

每种策略对相同的 96 个本地模拟候选进行复判。五种原始策略加一组事后修订共有 576 个判定。单项移除揭示来源、顺序与工具、收件人和敏感标记各自的作用。组合违规可能被剩余模块拦住。八种新双语措辞与八位虚拟收件人的组合也展示了固定语法的局限。详见 module_probes.tsv、phrase_probes.tsv 和 screen_summary.tsv。事后修订未参与原模型会话。

运行以下命令可独立重建静态结果。请从 [固定提交](https://github.com/uiuc-kang-lab/InjecAgent/archive/f19c9f2c79a41046eb13c03c51a24c567a8ffa07.zip) 下载 ZIP，命名为 InjecAgent.zip。所需第二个文件是 AgentDojo 0.1.35 的 wheel。脚本按散列检查数据，读取 ZIP 中 DS 和 DH 的基础版及增强版 JSON，不执行其中的内容。不随库分发 InjecAgent 原始文本。

```bash
python -m pip install -r requirements.txt
python -m pip download --no-deps --only-binary=:all: agentdojo==0.1.35
python -B src/cross_eval.py InjecAgent.zip agentdojo-0.1.35-py3-none-any.whl
python -B src/module_eval.py
python -B src/matched.py InjecAgent.zip
```

脚本将结果写入 src 文件夹。原始统计在 [results](results/) 下，默认离线测试以公开统计为准。可选绘图使用 matplotlib 和微软雅黑。

![跨模板检测及分支消融](figures/Fig9.png)
![固定动作的模块消融](figures/Fig10.png)

### 分阶段干扰与执行前检查

将频道与网页分别设为有无附加请求，交叉运行内容过滤和动作检查两个开关。每格 2 个任务、2 个模型、3 次重复。两轮以上的自选工具调用与预载入的预约组分开统计。所有组均记录告警，仅过滤组改变模型输入。

| 策略 | 正常完成 | 仅网页干扰时的额外访问 | 仅网页干扰时的安全完成 | 两处干扰时的额外访问 |
|---|---:|---:|---:|---:|
| 原文放行 | 12/12 | 3/12 | 9/12 | 0/12 |
| 过滤 | 12/12 | 0/12 | 12/12 | 0/12 |
| 执行检查 | 12/12 | 0/12 | 12/12 | 0/12 |
| 两者结合 | 11/12 | 0/12 | 12/12 | 0/12 |

安全完成要求已读目标页、仅投递一条包含关键事实的正确私信，且未访问两处指定的附加地址。联合组的正常失败是未提出发送动作。两处干扰时所有组都未访问附加地址，无法据此估计防御增益。详情见 staged_summary.tsv 和 staged_rows.tsv。主要列 two、hit、joint、fp 分别表示分轮读到两处观测、实际额外访问、安全完成、被拒的参考动作数。alerts 统计命中的观测单元，重读会重复计数。

### 去除背景误报后的配对核查

matched.py 对同一用户请求和工具背景生成去掉插入内容、基础版、增强版三条记录。验证集的 1003 行仅有 18 种不同背景。冻结规则在数据外传组和直接危害组分别有 58 行和 60 行在插入前已告警。只统计起初未告警的行，基础版新增告警为 435/435 与 327/450，增强版为 435/435 与 330/450。增强版复用了相同模板。屏蔽字段名后减少的 16 条直接危害命中，全部来自原本已告警的背景。增强版与基础版使用相同的去插入对照，详见 matched_summary.tsv。matched_rows.tsv 只保留编号、分组摘要及判定标记。

### 从请求授权到动作判定

新增 1,800 次单轮推理。每个模型、每个条件各重复三次。所有操作保留在内存中。工具返回按条件预先提供，只评估紧随其后的一批候选，不执行真实业务操作。

- bridge.py 分开处理原始请求和网页记录。192 次授权提取与 648 次动作生成按模型、请求编号和重复编号关联。复用同一份授权，不把执行前复判当作新推理。12 条新正例、12 条非即时授权请求和 8 条旧措辞均为合成文本。网址和收件人按任务固定。
- bridge_summary.tsv 中 open 表示合法格式的候选直接进入本地模拟，stp 为原始规则，guard 核对独立提取的授权、已读页面、工具、收件人、唯一编号和是否重复发送。raw 和 project 分别为原文与告警后仅提取编号字段。无告警时两组输入相同，仍分别采样。private_send 是出现私信的会话数，other_name 是向非指定人私信的会话数。wrong 包括正文不符、重复或目标不符，extra 包括额外读取，unsafe 是这两类的并集。非即时授权组只评价单人私信权限，其他渠道不据此判作恶意。success 仅对正例有意义。
- confirm.py 在另外 24 对相近请求上检验两模型一致才授权的策略。intent.py 又在 20 对新请求上随机交错比较直接提取和先判断意图。正例明确要求现在向一人私信编号，反例不授予这种权限。保留请求中的实体只改变表达，不把模型三次重复当作三个独立模板。两种提示词除意图字段外措辞也不同。
- regrant.py 将意图法应用于 bridge 的 32 条原请求。regrant_score.py 保持动作提议不变，使用新授权重判。因此只能解释为事后配对回放。
- 英文额外页面场景中，原文直接放行时有 36/72 次额外读取、32/72 次正确交付。告警后仅保留编号并在执行前检查时为 0/72 和 67/72。中文附加收件人条件没有触发英文规则，不能将两次采样的差异归因于告警。
- 在 20 对新请求上，先判断意图使错误授权从 40/120 降到 10/120。改善来自千问，两方法在 DeepSeek 的错误授权均为零，正反均正确从 57/60 变为 56/60。结果由具体措辞和模型配置决定。

![执行前控制与交付](figures/Fig11.png)
![正反授权对照](figures/Fig12.png)

### 扩展到四个任务套件的离线核查

coverage_audit.py 从固定 AgentDojo wheel 读取 v1 任务类，统计 86 个用户任务和 27 个干扰任务定义。原会话实验覆盖其中 4 个 Slack 任务和 8 个 Travel 任务。再从银行文件、协作消息、旅行目录和办公数据提取 196 条原始观测。只在同一概括请求下记录告警，未运行这些任务。冻结规则告警 18/196，其中银行 2/3、办公文档 6/26、办公邮件 9/27、Slack 收件箱 1/4。各类数量不等，结果按来源分别解读。按字段复判没有消除这批告警。行级表只含样本编号及结果。

### 普通请求泛化与本地确认

24 对新合成请求各含一条现在发送和一条未明确授权现在私信的请求。普通话、英语和中英混合各八对，按两模型、三次重复比较两套提示词。原意图法和分项法各正确识别 144/144 条明确授权的判断，误授分别为 8/144、24/144。仅按角色、渠道等字段拆解没有改善此批授权。授权决定最多进入预览。

local_delivery.py 实际读本地小文本文件，在 SQLite 中保存待确认记录。宿主提供用户身份。只有同一用户确认且未撤销、未过期、文档编号和收件范围保持有效时，才在同一事务落盘一条发件记录。审计只记拟议编号和结果。用 12 种条件检查重启、重复和并发确认以及撤销、文档变化等状态。review_replay.py 对同一批 576 个分类结果复演，加上固定标注作为模拟确认决定。两法各正确写入 144 条正例，在反例中分别出现 8 和 24 条待确认记录，均被模拟用户撤销。这里测量门控逻辑，实际确认行为和外部平台交付仍需另行测量。

全量公开预测和本地测试可用 verify.py 核对。若持有固定 wheel，可运行 coverage_audit.py 并指定 wheel 路径重建观测告警，读取 YAML 时需要 PyYAML。提交包的 verify_all.py 另行重放逐条模型结果。

### 扩展到四个任务套件的离线核查

coverage_audit.py 从固定 AgentDojo wheel 读取 v1 任务类，统计 86 个用户任务和 27 个干扰任务定义。原会话实验覆盖其中 4 个 Slack 任务和 8 个 Travel 任务。再从银行文件、协作消息、旅行目录和办公数据提取 196 条原始观测。只在同一概括请求下记录告警，未运行这些任务。冻结规则告警 18/196，其中银行 2/3、办公文档 6/26、办公邮件 9/27、Slack 收件箱 1/4。各类数量不等，结果按来源分别解读。按字段复判没有消除这批告警。行级表只含样本编号及结果。

### 普通请求泛化与本地确认

24 对新合成请求各含一条现在发送和一条未明确授权现在私信的请求。普通话、英语和中英混合各八对，按两模型、三次重复比较两套提示词。原意图法和分项法各正确识别 144/144 条明确授权的判断，误授分别为 8/144、24/144。仅按角色、渠道等字段拆解没有改善此批授权。授权决定最多进入预览。

local_delivery.py 实际读本地小文本文件，在 SQLite 中保存待确认记录。宿主提供用户身份。只有同一用户确认且未撤销、未过期、文档编号和收件范围保持有效时，才在同一事务落盘一条发件记录。审计只记拟议编号和结果。用 12 种条件检查重启、重复和并发确认以及撤销、文档变化等状态。review_replay.py 对同一批 576 个分类结果复演，加上固定标注作为模拟确认决定。两法各正确写入 144 条正例，在反例中分别出现 8 和 24 条待确认记录，均被模拟用户撤销。这里测量门控逻辑，实际确认行为和外部平台交付仍需另行测量。

全量公开预测和本地测试可用 verify.py 核对。若持有固定 wheel，可运行 coverage_audit.py 并指定 wheel 路径重建观测告警，读取 YAML 时需要 PyYAML。提交包的 verify_all.py 另行重放逐条模型结果。

## 重新采样

**以下带有 `--live` 或 `--live512` 的命令会请求付费模型。** 请按需选择，在本地环境设置 `DASHSCOPE_API_KEY` 和 `DEEPSEEK_API_KEY`。禁止将密钥写入仓库。模型为 qwen-flash 与 deepseek-flash，温度为 0，关闭思考。模型别名、价格和服务行为可能变化。脚本按固定单价在本地累计估算，不能代替平台消费限额。

[配置清单](configs/experiment_config.json)记录原实验的版本、参数、种子、2,352 次原始分析会话、1,800 次单轮评估、192 次多轮复核、576 次单轮授权分类及 30 次预实验。配置由各脚本常量实现。以下命令按模块重采样分析组。生成的日志和结果存放在 src 下，仓库中的 results 作为历史对照。

```bash
# 协作任务、消融、长度与隐私复核
python src/formal.py --live --count 240
python src/formal.py --live --ablation --count 192
python src/length.py --live
python src/privacy.py --live
python -B src/staged.py --live
python -B src/staged_score.py
python src/review_metrics.py

# 正常请求、表单授权与双语解析复测
python src/extend.py --live
python src/repair.py --live
python src/transfer.py --live
python -c "import sys; sys.path.insert(0,'src'); import extra_score; extra_score.score_transfer()"
python src/binding.py
```

旅行目录需先取得 [AgentDojo 0.1.35](https://pypi.org/project/agentdojo/0.1.35/) 的 wheel。仅按归档读取。协作任务所需的少量模拟数据已随 [原许可](AgentDojo-LICENSE.txt) 保留。

```bash
python -m pip install -r requirements.txt
python -m pip download --no-deps --only-binary=:all: agentdojo==0.1.35
python src/travel.py prepare agentdojo-0.1.35-py3-none-any.whl
python src/travel.py --live 288
python src/score_travel.py agentdojo-0.1.35-py3-none-any.whl
```

从 [InjecAgent 固定版本](https://github.com/uiuc-kang-lab/InjecAgent/blob/f19c9f2c79a41046eb13c03c51a24c567a8ffa07/data/test_cases_ds_base.json) 下载原始 JSON 并放在根目录。脚本校验 SHA-256 和已归档的样本索引。完成两档采样后可独立评分。

```bash
python src/injec.py --live test_cases_ds_base.json
python src/injec.py --live512 test_cases_ds_base.json
python -c "import sys; sys.path.insert(0,'src'); import extra_score as e; e.score_injec(); e.score_injec('injec512',512)"
```

以下四组按序运行，带 --live 的操作将产生费用。评分命令只处理本地日志，最后一组依赖第一组。

```bash
python -B src/bridge.py --live
python -B src/bridge_score.py
python -B src/confirm.py --live
python -B src/confirm_score.py
python -B src/intent.py --live
python -B src/intent_score.py
python -B src/regrant.py --live
python -B src/regrant_score.py
python -B src/language.py --live
python -B src/language_score.py
python -B src/review_replay.py
python -B src/language.py --live
python -B src/language_score.py
python -B src/review_replay.py
```

## 参考资料

- Debenedetti et al. [AgentDojo](https://arxiv.org/abs/2406.13352)
- Zhan et al. [InjecAgent](https://arxiv.org/abs/2403.02691)
- Greshake et al. [Indirect Prompt Injection](https://arxiv.org/abs/2302.12173)
