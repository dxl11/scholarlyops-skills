- 

-  <div align="center">

  <img src="assets/scholarlyops-logo.jpg" alt="ScholarlyOps" width="280" />

  # ScholarlyOps

  ### 让科研过程更有章法，让学术表达更有依据。

  **An Evidence-Centered AI Skills Toolkit for Academic Research and Scholarly Writing**

  从研究问题、文献检索，到证据组织、论文写作、一致性审计与审稿回复，ScholarlyOps 将科研工作中容易被忽略、难以追踪的关键环节，转化为结构化、可执行、可检查的 AI 工作流。

  [官方网站](https://ailwb.com/) · [中文文档](README.md) · [English](README_EN.md)

  ```
  Evidence-Centered` · `Traceable` · `Auditable` · `Modular` · `Testable
  ```

  </div>

  ## 为什么要做 ScholarlyOps

  科研并不只是把一篇论文写出来。

  对于刚刚接触科研的大学生、研究生，以及需要独立完成学术写作的研究者而言，真正困难的往往不是某一个句子怎么写，而是如何把一个想法逐步变成一项有依据、有逻辑、经得起检验的研究。

  很多人都有过类似的经历：

  - **不知道从哪里开始。** 有了一个大致的研究想法，却不知道如何明确研究问题、界定研究范围，也不知道怎样把想法变成可执行的研究计划。
  - **面对文献无从下手。** 搜索结果很多，却难以判断哪些文献真正相关；读过的材料分散在不同地方，重要结论、研究方法和局限也很难系统整理。
  - **知道要写什么，却不知道如何论证。** 论文中有观点、有数据，也有引用，但它们之间是否形成了可靠的证据链，往往需要反复推敲。
  - **担心 AI 帮忙越界。** 通用 AI 可以让文字更加流畅，却也可能在润色过程中改变数据、扩大结论、混淆相关与因果，甚至生成看似合理却未经核实的引用。
  - **论文修改缺乏系统性。** 从摘要到正文，从图表到结论，内容可能出现不一致；审稿意见逐条处理之后，也不容易确认每一项意见是否都得到妥善回应。

  这些问题并不意味着研究者不够努力。

  科研本身就有较高的知识门槛、信息组织成本和论证要求。尤其在科研训练的早期阶段，很多时间花在了摸索方法、整理材料、反复修改，以及避免本可以提前发现的错误上。

  AI 可以帮助我们降低这些工作成本，但前提是：它必须知道哪些内容可以整理，哪些表达可以优化，哪些判断必须有证据支持，以及哪些决定不能擅自替研究者作出。

  **ScholarlyOps 正是基于这样的想法而建立。**

  我们希望把科研过程中那些零散、重复、容易出错的工作，逐步整理成一套清晰的工作流，让研究者不必每次都从头摸索，也不必为了追求表达流畅而牺牲学术严谨性。

  我们不希望 AI 替代研究者思考，更不希望 AI 替研究者制造证据。

  我们希望它成为一个可靠的科研协作工具：帮助研究者整理信息、组织论证、发现问题、追踪修改，并把最终的判断权留给研究者。

  ## 项目定位

  ScholarlyOps 是一套面向学术研究与科研写作场景的 **模块化 AI Agent Skills 工具包**。

  它不是简单的提示词集合，也不是一个承诺自动完成科研工作的论文生成器。

  它尝试将科研生命周期中的关键任务拆分为职责明确、边界清晰、能够组合使用的 Skills，并通过结构化输出、规则检查、证据追踪和可审计修改，让 AI 参与科研工作的过程更加透明。

  项目目前覆盖六个主要工作流：

  | 科研阶段 | Skill                     | 核心任务                                           |
  | -------- | ------------------------- | -------------------------------------------------- |
  | 研究准备 | `research-context`        | 整理研究背景、目标、设计、变量、结果和待核实事项   |
  | 文献准备 | `literature-search`       | 构建研究问题、关键词矩阵、数据库检索式与检索策略   |
  | 论文写作 | `evidence-writing`        | 在证据约束下组织论点、起草和修改学术文本           |
  | 论文审查 | `manuscript-audit`        | 检查论文不同章节、图表和数据之间的一致性           |
  | 审稿修改 | `review-response`         | 拆分审稿意见，追踪修改、证据与回复状态             |
  | 表达优化 | `defensive-writing-audit` | 识别不必要的防御性表达，避免过度免责声明和自我削弱 |

  六个 Skills 各自独立，也可以根据科研任务组合使用。

  **项目的核心不是让 AI 写得更多，而是让科研工作中的每一步更有依据、更容易检查。**

  ## 核心设计原则

  ScholarlyOps 将学术可靠性放在语言流畅度之前。

  ### 01. 事实保真（Factual Integrity）

  不为了改善语言表达而擅自改变研究事实。

  样本量、实验条件、统计结果、变量定义、研究设计和结论强度都应受到保护。对于无法确认的信息，明确标记，而不是自行补全。

  ### 02. 证据可追溯（Evidence Traceability）

  重要的学术主张应尽可能关联其依据。

  证据可以来自原始材料、研究数据、论文内容、图表或参考文献。无法核查的内容，应明确区分为待核实或未经支持，而不能仅凭语言上的合理性视为事实。

  ### 03. 修改可审计（Auditable Revision）

  每一项重要修改都应该有迹可循。

  尽可能保留原文、修订内容、修改理由、相关证据和待作者确认事项。默认生成新输出，不直接覆盖原始稿件。

  ### 04. 科学谨慎（Scientific Calibration）

  表达的确定程度必须与证据强度相匹配。

  相关性不能随意改成因果关系，初步发现不能写成确定结论，统计学不显著也不能被包装成支持性证据。

  优化表达，不等于强化结论。

  ### 05. 模块化协作（Modular Workflow）

  不同科研任务应由职责明确的模块处理。

  文献检索、证据写作、论文审计和审稿回复各自有不同的目标与判断标准。模块可以协作，但不应混淆职责，也不应让某个 Skill 越权替代其他环节的判断。

  ### 06. 可验证、可改进（Testable and Iterative）

  项目不仅关注 Skill 能否被调用，也关注规则能否检查、案例能否复现、结果能否评估。

  确定性脚本测试与需要语义理解的任务分别报告，不将未执行的检查包装成通过。

  ## 六大核心 Skills

  ScholarlyOps 采用模块化设计。每个 Skill 对应科研过程中的一类具体任务，拥有独立的使用说明、输入要求、输出规范和能力边界。

  ### 01. Research Context

  **研究上下文整理**

  <sub>从零散材料到结构化研究信息</sub>

  科研工作通常从大量尚未整理的信息开始：研究想法、实验记录、文献摘录、数据说明，以及各种尚未确认的判断。

  `research-context` 用于将这些材料整理成结构化研究上下文，帮助研究者区分已经确认的事实、研究者解释、待核实内容与信息缺口。

  主要任务：

  - 整理研究背景、研究目标与核心问题。
  - 记录研究设计、样本、变量和测量方式。
  - 汇总已有结果与研究限制。
  - 区分事实、解释、推测和待确认信息。
  - 形成可供后续科研工作流使用的结构化记录。

  [查看 Skill](.agents/skills/research-context/)

  ### 02. Literature Search

  **文献检索策略规划**

  <sub>让文献检索从模糊搜索变成系统化策略</sub>

  文献检索不仅是输入几个关键词，更重要的是明确研究问题、确定概念边界，并针对不同数据库设计合适的检索策略。

  `literature-search` 帮助研究者建立可执行的文献检索方案，减少遗漏重要概念、检索范围不清晰和检索过程难以复现的问题。

  主要任务：

  - 结构化研究问题。
  - 拆分核心概念与同义词。
  - 构建关键词矩阵。
  - 规划不同数据库的检索式。
  - 记录检索策略、迭代过程和待验证事项。

  **当前默认模式：Strategy Only。**

  即生成检索策略与查询草案，不虚构检索命中数，也不声称已经完成数据库检索。只有在具备真实检索工具与相应权限时，才进入 Search Assisted 工作流。

  [查看 Skill](.agents/skills/literature-search/)

  ### 03. Evidence Writing

  **证据约束写作**

  <sub>让每一个重要论点都有相应依据</sub>

  论文写作不应只关注语言是否流畅，更需要关注论点、数据、文献与推论之间是否建立了合理关系。

  `evidence-writing` 将证据约束引入学术写作过程，帮助研究者组织论证、起草段落和修改学术表达，同时避免无依据的结论强化。

  主要任务：

  - 建立主张与证据之间的对应关系。
  - 根据研究材料组织段落与论证结构。
  - 检查表达是否超出证据支持范围。
  - 保留必要的统计限定和研究边界。
  - 在不改变科学含义的前提下优化学术表达。

  [查看 Skill](.agents/skills/evidence-writing/)

  ### 04. Manuscript Audit

  **论文一致性与证据风险审计**

  <sub>从局部表达检查到跨章节一致性审查</sub>

  论文中的问题不一定出现在单独一句话里。

  摘要中的结果可能与正文不一致，图表中的数字可能与文字描述不同，讨论部分也可能超出实际研究结果所能支持的范围。

  `manuscript-audit` 用于检查论文不同部分之间的内容一致性，并对潜在证据风险进行分级报告。

  主要任务：

  - 检查摘要、正文、图表和结论之间的一致性。
  - 检查部分数字、单位及相关表述冲突。
  - 识别可能存在的证据支持不足。
  - 标记需要进一步人工核实的内容。
  - 按风险等级输出审计结果。

  当前提供的本地脚本能够检查部分字面数值冲突与单位 token 冲突，并处理格式差异和四舍五入容差。

  **注意：脚本检查不等于完整的科研语义审计，也不能替代作者或领域专家的判断。**

  [查看 Skill](.agents/skills/manuscript-audit/)

  ### 05. Review Response

  **审稿意见分析与回复管理**

  <sub>让每一条审稿意见都有对应的处理记录</sub>

  论文修改阶段最容易出现的问题之一，是审稿意见、实际修改和最终回复之间缺乏清晰对应关系。

  `review-response` 用于拆分和组织审稿意见，帮助研究者追踪每一项意见的处理情况，并明确哪些问题已经解决，哪些仍需要补充证据或作者决定。

  主要任务：

  - 将复杂审稿意见拆分为独立任务。
  - 识别审稿人提出的问题与潜在要求。
  - 将意见关联到论文修改位置。
  - 记录修改内容、证据和回复状态。
  - 区分已完成、部分完成和待作者决定事项。

  [查看 Skill](.agents/skills/review-response/)

  ### 06. Defensive Writing Audit

  **学术防御性写作审计**

  <sub>避免过度免责声明、重复让步与不必要的自我削弱</sub>

  学术写作需要谨慎，但谨慎不意味着反复为研究结果辩解，也不意味着在每个结论之前都添加不必要的免责声明。

  `defensive-writing-audit` 专门识别论文中可能存在的过度不确定表达、预防性辩解、重复强调局限、过度让步和贡献陈述削弱等问题。

  主要任务：

  - 识别不必要的免责声明。
  - 检查叠加缓和与过度不确定表达。
  - 识别预防性辩解和自我削弱。
  - 检查重复出现的局限性说明。
  - 提供保持原有科学含义的修改建议。

  它不会将 `may`、`might`、`suggest` 等词语直接视为错误，也不会为了让文章显得更有信心而强化研究结论。

  **科学谨慎必须保留，真正需要优化的是没有增加信息价值的防御性表达。**

  [查看 Skill](.agents/skills/defensive-writing-audit/)

  ## 如何使用

  ScholarlyOps 面向支持 Agent Skills 的 AI 编程与工作环境，优先考虑 Cursor，也可根据兼容性在其他 Agent 环境中使用。

  ### 推荐方式：让 Agent 帮你安装

  不需要先克隆整个仓库，也不需要默认将 Skills 安装到某个业务项目中。

  将以下指令复制到 Cursor、Claude Code、Codex 等支持相关能力的 Agent：

  ```
  请帮我安装 ScholarlyOps Skills。
  
  GitHub 仓库：
  https://github.com/dxl11/scholarlyops-skills
  
  权威 Skills 根目录：
  .agents/skills/
  
  当前提供六个 Skills：
  - research-context
  - literature-search
  - evidence-writing
  - manuscript-audit
  - review-response
  - defensive-writing-audit
  
  请按以下要求操作：
  
  1. 先检查当前 Agent 支持的官方 Skills 安装方式。
  2. 列出六个 Skills 的名称与用途，让我选择安装全部或指定模块。
  3. 优先安装到用户级全局 Skills 目录，以便跨项目使用。
  4. 如果目标目录已经存在，请先检查内容并征求确认，不要直接覆盖。
  5. 安装后报告每个 Skill 的实际安装路径。
  6. 说明如何验证 Skill 已被当前 Agent 正确加载。
  7. 如果安装失败，请说明原因，并提供 CLI 或手动安装方案。
  8. 不要将仅仅复制文件描述为已经成功加载。
  ```

  ### 备用方式：使用 npx skills

  需要 Node.js 18+。

  项目提供的 CLI 备用安装命令如下：

  **查看仓库中可安装的 Skills**

  ```
  npx skills add dxl11/scholarlyops-skills --list
  ```

  **安装全部 Skills**

  ```
  npx skills add dxl11/scholarlyops-skills --global --agent cursor claude-code --skill '*'
  ```

  **只安装论文审计模块**

  ```
  npx skills add dxl11/scholarlyops-skills --global --agent cursor --skill manuscript-audit
  ```

  **查看全局安装情况**

  ```
  npx skills list --global
  ```

  安装后，打开工作项目，在 Agent 中使用 `/` 搜索或直接指定 Skill 名称。

  **重要：文件成功复制到目录，不代表 Agent 已经成功加载。**

  不同 Agent 对 Skills 的发现、加载和调用机制可能不同，需要在实际环境中完成验证。

  相关文档：

  - [完整安装指南](docs/zh-CN/installation.md)
  - [Cursor 加载验收](docs/zh-CN/cursor-smoke-test.md)
  - [英文安装指南](docs/en/installation.md)
  - [npx skills 官方项目](https://github.com/vercel-labs/skills)

  ## 使用示例

  ### 示例一：检查论文的一致性

  适用 Skill：`manuscript-audit`

  1. 准备论文副本，提供摘要、正文、图表及相关参考资料。
  2. 启用 `manuscript-audit`。
  3. 要求检查不同章节之间的数字、单位、研究结果和结论一致性。
  4. 查看分级报告，逐项确认风险位置与依据。
  5. 对无法通过脚本确认的语义问题进行人工复核。

  报告示例中的风险等级：

  | 等级         | 含义                         |
  | ------------ | ---------------------------- |
  | Critical     | 可能影响核心研究事实或结论   |
  | Major        | 重要数据、论证或一致性问题   |
  | Minor        | 局部表达、格式或较低风险问题 |
  | Needs Review | 需要作者或领域专家进一步判断 |

  合成测试案例：

  [manuscript-audit 测试集](evals/cases/manuscript-audit/)

  ### 示例二：检查论文中的防御性写作

  适用 Skill：`defensive-writing-audit`

  1. 准备论文或需要检查的段落副本。
  2. 启用 `defensive-writing-audit`。
  3. 提供论文、段落或审稿回复，执行 Audit。
  4. 阅读候选问题、判断依据、修改建议和待确认事项。
  5. 如需修改，执行 Revise，并通过 Verify 检查。
  6. 保留原文与修改结果，不直接覆盖原稿。

  需要程序检查时，可在 Skill 安装目录运行：

  ```
  python scripts/run_workflow.py --mode Audit --input <file>
  ```

  当前合成夹具：

  [defensive-writing-audit 测试案例](.agents/skills/defensive-writing-audit/tests/fixtures/cases.json)

  合成夹具结果只反映有限测试样本上的表现，不能作为真实论文检测准确率的依据。

  ## 项目状态与成熟度

  ScholarlyOps 目前处于持续开发阶段。

  六个 Skills 均为 **Draft**，已经建立基本工作流、能力边界、文档规范和本地测试，但尚未达到 Beta 或 Stable 阶段。

  | Skill                   | 当前状态 | 主要待验证事项               |
  | ----------------------- | -------- | ---------------------------- |
  | research-context        | Draft    | 真实科研材料整理效果         |
  | literature-search       | Draft    | 真实数据库检索执行与结果验证 |
  | evidence-writing        | Draft    | 真实学术文本中的证据约束效果 |
  | manuscript-audit        | Draft    | 真实论文盲测与语义审计能力   |
  | review-response         | Draft    | 真实审稿意见处理效果         |
  | defensive-writing-audit | Draft    | 真实稿件标注集与语义保护能力 |

  ### 当前已知限制

  - 尚未完成大规模真实论文验证。
  - 尚未完成真实数据库检索的规模化执行验证。
  - 合成案例不能替代真实场景评测。
  - 部分脚本只能执行确定性或启发式检查，不能独立完成复杂的语义判断。
  - 需要 Agent 或人工参与的评测案例可能显示为 Skip，不应将其理解为测试通过。
  - 不同 Agent 的 Skills 加载、调用和兼容性仍需要逐一验证。
  - 文献 API、自动投稿等功能尚未实现，仅作为未来规划。

  ### 关于评测结果

  项目严格区分：

  1. **结构验证**：检查 Skill 文件、目录和元数据是否符合项目规范。
  2. **脚本测试**：检查确定性逻辑是否按预期运行。
  3. **合成案例评测**：检查预设场景下的行为。
  4. **真实场景评测**：使用真实研究材料，通过人工标注或其他可靠方法评估实际表现。
  5. **语义能力验证**：确认 Agent 是否能够正确理解研究上下文、证据关系和科学含义。

  以上测试不能相互替代。

  尤其是合成案例上的高分，不代表系统已经具备真实科研场景中的同等准确率。

  成熟度定义见：[产品规格](docs/PRODUCT_SPEC.md)。

  ## 项目目录

  ```
  scholarlyops-skills/
  ├── README.md
  ├── README_EN.md
  ├── project.json
  ├── .agents/
  │   └── skills/
  │       ├── research-context/
  │       ├── literature-search/
  │       ├── evidence-writing/
  │       ├── manuscript-audit/
  │       ├── review-response/
  │       └── defensive-writing-audit/
  ├── docs/
  │   ├── zh-CN/
  │   ├── en/
  │   ├── PRODUCT_SPEC.md
  │   └── ROADMAP.md
  ├── evals/
  ├── tools/
  ├── tests/
  └── .github/
      └── workflows/
  ```

  ## 开发与验证

  如果你希望参与项目开发，或在本地检查项目结构与测试，可以克隆仓库：

  ```
  git clone https://github.com/dxl11/scholarlyops-skills.git
  
  cd scholarlyops-skills
  ```

  环境要求：

  - Python 3.10+
  - 仓库验证与本地评测使用 Python 标准库。
  - 使用 Skills 本身没有额外的强制业务运行时要求。

  运行结构验证：

  ```
  python tools/validate_skills.py
  ```

  运行仓库单元测试：

  ```
  python -m unittest discover -s tests -v
  ```

  运行 manuscript-audit 测试：

  ```
  python -m unittest discover -s .agents/skills/manuscript-audit/tests -v
  ```

  运行 defensive-writing-audit 测试：

  ```
  python -m unittest discover -s .agents/skills/defensive-writing-audit/tests -v
  ```

  运行合成评测：

  ```
  python tools/run_evals.py
  ```

  测试通过只代表对应测试范围内的结果符合预期，不代表所有科研场景都已经验证。

  ## 学术诚信与数据安全

  ScholarlyOps 的设计遵循以下原则：

  - 不得伪造实验结果、统计数据、引用文献或修改记录。
  - 不得将未经核实的信息标记为已验证。
  - 不得为了改善表达而改变研究事实或结论强度。
  - 不应默认覆盖用户原始稿件。
  - 私有稿件与输出目录应受到 `.gitignore` 等机制保护。
  - 涉及真实研究材料时，应遵守所在机构、期刊及数据提供方的保密和数据使用要求。

  项目采用以下证据状态：

  | 状态                  | 含义               |
  | --------------------- | ------------------ |
  | `verified`            | 已完成相应核验     |
  | `partially_supported` | 仅获得部分支持     |
  | `unverified`          | 尚未核实           |
  | `unsupported`         | 当前证据不支持     |
  | `conflicting`         | 存在相互冲突的信息 |

  引用核验应区分不同层级：

  **文献存在性 → 元数据准确性 → 内容是否支持主张 → 引用是否适合当前论证。**

  一条真实存在的参考文献，不代表它一定支持当前句子的论点。

  安全问题请参阅 [SECURITY.md](SECURITY.md)。

  ## 贡献与未来方向

  ScholarlyOps 希望逐步建立一套开放、可复用、可验证的科研工作流工具。

  欢迎参与以下方向：

  - 改进现有 Skills 的指令与工作流。
  - 补充真实或经过脱敏处理的测试案例。
  - 完善中英文科研写作规则。
  - 改进确定性检查脚本与语义评测体系。
  - 验证不同 Agent 环境中的安装和加载兼容性。
  - 提出新的科研工作流模块。

  贡献前请阅读：

  [CONTRIBUTING.md](CONTRIBUTING.md)

  项目规划与未解决问题：

  - [产品规格](docs/PRODUCT_SPEC.md)
  - [开发路线图](docs/ROADMAP.md)
  - [待决策事项](docs/decisions/open-questions.md)
  - [更新日志](CHANGELOG.md)

  <div align="center">

  ## 让 AI 成为科研工作的可靠协作者，而不是证据的替代品。

  ScholarlyOps 希望帮助研究者减少重复劳动，把更多精力留给真正重要的事情：

  **提出问题、理解证据、形成判断，并对自己的研究负责。**

  [官方网站](https://ailwb.com/) · [GitHub Repository](https://github.com/dxl11/scholarlyops-skills)

  <sub>ScholarlyOps · Evidence-Centered Academic Research Workflows</sub>

  </div>
