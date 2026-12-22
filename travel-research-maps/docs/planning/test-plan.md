# travel-research-maps 测试计划

## 文档目的

定义无 API Key 多平台研究后的自动化和人工验证方式，覆盖评分脚本、skill 文档、Keyless/浏览器/电脑控制边界和 Google Maps 写入审批。

## 适用范围

适用于 `travel-research-maps/` 下的 Python 评分脚本、测试、skill 指令、评分规则和 agent 配置。本文档仅根据当前仓库可见内容整理；未在仓库中找到证据的内容均不做假设。

## Plan 或项目证据

| 证据 | 测试含义 |
| --- | --- |
| `score_candidates.py` | 可用 unittest 覆盖离线评分逻辑。 |
| `test_score_candidates.py` | 当前回归测试覆盖分层、过滤、去重、严重风险和平台门槛。 |
| `SKILL.md` 及其流程参考文件 | Keyless Firecrawl、浏览器/电脑控制和 Google Maps 流程需要人工审阅。 |
| `AGENTS.md` | 修改 skill 后需要运行 quick validate。 |

## 自动化检查

评分器单测：

```bash
cd /Users/jerryszz/Desktop/Projects/szzSkills/travel-research-maps/scripts
python3 -m unittest test_score_candidates.py
```

Skill 元数据验证：

```bash
PYTHONPATH=/Users/jerryszz/.cache/uv/archive-v0/chiAkiAXGjq6ADkz \
python3 /Users/jerryszz/.codex/skills/.system/skill-creator/scripts/quick_validate.py \
/Users/jerryszz/Desktop/Projects/szzSkills/travel-research-maps
```

## 回归场景

| 场景 | 验收 |
| --- | --- |
| 景点达到正向来源、净分和 2 个正向平台门槛 | 结果为 `priority`。 |
| 餐厅单平台高分但要求 2 个平台 | 结果降为 `backup`。 |
| Google Maps 核验产生严重风险 | `hard_risks` 直接排除。 |
| 相同内容指纹跨平台转载 | 只计一个独立来源。 |
| 营销、过期、未知日期证据 | 不计入有效证据。 |

## 人工审阅

- `references/research-workflow.md` 明确 Keyless Firecrawl 使用显式空 API Key，且不调用 Firecrawl MCP、启动器、环境变量或 Keychain。
- `references/research-workflow.md` 明确浏览器控制优先于电脑控制，二者均只读取公开页面且不绕过访问限制。
- Google Maps 写入仍必须等用户批准。
- 未达标类别只报告缺口，达标类别仍可独立交付。
- 文档中不包含 API key、Cookie、token 或账号凭据。

### 路由场景检查（指令审阅，不等于实际任务测试）

| 请求或环境 | 预期行为 |
| --- | --- |
| “只研究京都餐厅” | 只读取研究流程，不强制补景点；评分时再读评分细则。 |
| “把已审核的 A、B 保存到列表 X” | 已明确批准时直接衔接地图保存，仍核验匹配和状态。 |
| “先给几个京都景点作灵感” | 提供带来源的快速初选，未审核，不打分或写地图。 |
| “把已有景点排成三天行程” | 不触发完整地点研究。 |
| Keyless 不可用 | 走浏览器/电脑控制；均无法取证时报告缺口，不索取密钥。 |
| 只有研究请求、无地图批准 | 输出审核清单，不保存地图。 |

## 未覆盖风险

- Keyless Firecrawl、浏览器和电脑控制对各平台的真实读取质量无法由本地 unittest 覆盖。
- Google Maps UI 变化、列表写入失败和地点匹配歧义未由自动化测试覆盖。
- 平台登录墙、验证码、付费墙或反爬限制需要真实任务中记录。

## 待确认

- 是否需要未来补一个本地 fixture，用静态 `evidence.json` 演示多平台输入输出。
