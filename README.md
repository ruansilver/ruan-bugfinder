# ruan-bugfinder

面向持续迭代项目的功能缺陷排查 Skill。目标是让开发者知道哪个输入会产生错误、哪些路径还没查、下一次从哪里接着查。确认的问题单可以交给开发 AI，修复后按原条件复核。

**当前阶段为 v1.0.0 设计与开发准备。** 安装器和维护工作流可测试。产品入口由下一次实现会话创建，当前仓库尚不能用来实际排查项目。

## 从哪里开始

| 想做的事 | 入口 |
| --- | --- |
| 开发第一版 | 先读 [AGENTS.md](AGENTS.md) 和 [设计目录](design/)，再按首版实现提示推进 |
| 反馈 Skill 的漏查、误报或使用问题 | 直接放进 [feedback/inbox/](feedback/inbox/)，在本仓运行 `$ruan-requirement-skills` |
| 从已收集的需求迭代并推送 | 在同一工作副本新开会话，使用[迭代提示词](prompts/迭代与推送.md) |
| 写测试或复核试跑结果 | [验收方法](evals/README.md) 与 [reports/](reports/) |

[反馈流程](feedback/README.md)只处理本工具的改进。用 Bugfinder 查业务项目时，长期问题单保存在该项目工作空间的 `AI bug docs/issues/`，不进入这个维护仓。

## 仓库布局

- `src/ruan-bugfinder/` 是唯一产品源码。安装器从这里复制，安装后不依赖本仓。
- `install/` 放安装器，`tests/` 放标准库测试。无第二份发行源码。
- `design/` 放问题说明与版本化设计。`evals/` 放公开评测方法与脱敏场景，`reports/` 仅记录实际结果。
- `.agents/skills/ruan-requirement-skills/` 是维护仓专用的需求入口，不随产品安装。
- `prompts/` 放可交给新会话的指令。原始反馈、分析和真实项目试跑现场不进 Git。

## 本地验证与安装

安装器使用 Python 3.8+ 标准库。当前即可执行安装器测试，测试在临时目录生成示例包。

```bash
python3 -B -X utf8 -m unittest discover -s tests -v
```

产品实现完成后，在维护仓根执行以下命令。选择宿主实际扫描的一个 Skills 父目录，示例采用 Codex 的用户目录。

```bash
python3 -B -X utf8 install/install.py --skills-dir "$HOME/.codex/skills"
python3 -B -X utf8 install/install.py --skills-dir "$HOME/.codex/skills" --check
```

缺少 `src/ruan-bugfinder/SKILL.md` 时会报错并保留目标现状。`--check` 只比较，不写入。更新也使用相同命令。已有副本须与安装记录一致，手改过、含额外文件或来源不明时先核对并备份到发现目录外。不要在安装副本中开发。
