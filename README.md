# ruan-bugfinder

面向持续迭代项目的功能缺陷排查 Skill。目标是让开发者知道哪个输入会产生错误、哪些路径还没查、下一次从哪里接着查。确认的问题单可以交给开发 AI，修复后按原条件复核。

**当前阶段为 v1.0.0 设计与开发准备。** 安装器和维护工作流可测试。产品入口由下一次实现会话创建，当前仓库尚不能用来实际排查项目。

## 两份设计文档

先读[《ruan-bugfinder 设计解决的问题》](design/ruan-bugfinder-设计解决的问题.md)里的库存回补案例，再按[《ruan-bugfinder 设计稿v1.0.0》](design/ruan-bugfinder-设计稿v1.0.0.md)实现。后者给出了排查路由、反证条件、覆盖地图、可交付问题单、断点恢复和十个验收场景。版本依据见 [1.0.0 版本页](design/versions/1.0.0.md)。

## 从哪里开始

| 想做的事 | 入口 |
| --- | --- |
| 开发第一版 | 在本仓新开会话，使用[首版开发提示词](prompts/首版开发.md) |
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
