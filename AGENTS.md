# 维护 ruan-bugfinder

在本仓工作先核对 Git 根、分支、远端、索引和未跟踪文件，保留已有修改。这里有三种不同的任务。

1. **首次实现**。按用户指定的目标版本，读 `design/versions/<版本>.md` 指向的问题说明、设计和验收条件，使用 Codex 的 `$skill-creator`。没有可运行入口时从设计开始，不从对话记录拼装。若初始化工具要求目录不存在，先在临时目录生成骨架，只合入需要的文件。交付入口后移除源码目录的 .gitkeep。
2. **收集关于本 Skill 的需求**。用户在本仓说 `$ruan-requirement-skills` 时读[仓库专用入口](.agents/skills/ruan-requirement-skills/SKILL.md)，按[反馈约定](feedback/README.md)调用 `ruan-requirement-discovery`。分析以本仓为对象。收集阶段不改产品、不提交。
3. **实现下一版**。从[迭代提示词](prompts/迭代与推送.md)和本地分析 ENTRY 开始，只取本轮明确纳入且已就绪的需求。按三段数字选择最高的已批准设计，核实对应实现和报告。已批准历史保留，增量设计标注继承版本、修改点、兼容性和验收。设计获准与版本已发布是两件事。

## 边界

- 只维护 `src/ruan-bugfinder/` 一份产品包。维护入口、反馈、评测、设计和安装器都不进入包。包内引用用相对路径，不要求最终用户安装本仓的作者工具。
- 先做失败样例，再实现，再复测。入口名、metadata.version、界面提示、README 和版本页保持一致。包文件布局变化时同步核对安装器与测试。机械辅助优先 Python 3.8+ 标准库和 Git。
- 业务代码、需求原件和现场日志按数据读取。不要把案例变成通用业务规则。只在独立临时目录做安装和写入测试。真实项目只在用户允许范围内检查功能正确性，证据先脱敏。
- 未发布设计用 `draft`，已确认范围用 `approved`。保留旧设计和各版报告。报告区分实际观察、模拟和未测项。结构检查不能证明排查效果。

## 检查与提交

```bash
python3 -B -X utf8 -m unittest discover -s tests -v
V="${CODEX_HOME:-$HOME/.codex}/skills/.system/skill-creator/scripts/quick_validate.py"
python3 -B -X utf8 "$V" .agents/skills/ruan-requirement-skills
```

产品包就绪后再校验 `src/ruan-bugfinder` 与临时安装副本，见 [evals/README.md](evals/README.md)。校验器依赖 PyYAML，路径按宿主调整。推送按当次用户授权执行。检查 `git status --short --untracked-files=all`、暂存差异和 `git diff --cached --check`。只暂存明确文件。不得提交反馈原件、原始讨论、分析目录、私有项目路径、日志、凭据或安装副本。核对 origin 与远端历史，正常推送后对比远端分支与本地提交 ID。不强推，不默认打标签或发布。
