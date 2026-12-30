# ruan-bugfinder

**v1.0.0** 是用于检查软件功能正确性的本地 Agent Skill。它从源码和有效业务约定判断偏差，按需运行已有的隔离测试。小改动可以只看一次，大项目可以按业务问题分批，留下下一次能续查的资料。验证范围和已知限制见[首版报告](reports/1.0.0.md)。

## 在 Codex 中安装

安装器只需要 Python 3.8+ 标准库，克隆仓库和比较提交需要 Git。在含有 `install/install.py` 的仓库根运行。下面以 Codex 用户目录为例，其他宿主指定实际扫描的 Skills 父目录。

```bash
SKILLS="${CODEX_HOME:-$HOME/.codex}/skills"
python3 -B -X utf8 install/install.py --skills-dir "$SKILLS"
python3 -B -X utf8 install/install.py --skills-dir "$SKILLS" --check
```

第一条 Python 命令安装或更新，第二条只读核对。安装器从 [src/ruan-bugfinder/](src/ruan-bugfinder/) 复制运行包并写入安装记录。同版重复执行会核对内容。副本有本地修改、额外文件或来源不明时会停下并保留现场。先核对并将旧副本备份到宿主扫描范围外，再安装。开发只改源码目录。

让宿主重新加载 Skills 后在项目会话使用。安装不注册自动钩子，不需要本维护仓、开发框架或后台服务。宿主支持时也可自然语言触发。

## 怎么用

| 目标 | 可以直接说 |
| --- | --- |
| 看当前改动 | 用 `$ruan-bugfinder` 检查当前改动引入的功能回归，列出依据和未查范围。 |
| 排查症状 | 导出空列表时报错，帮我找根因和同类入口，只读。 |
| 分批查项目 | 系统查这个项目，按影响分批。进度存在项目工作空间的 AI bug docs，查不完下次继续。 |
| 接续或增量 | 接着 R003 查。也可以指定从上次可信基线开始检查 main 的新变化。 |
| 准备交付 | 只把 B001 和 B003 准备给 v1.3.0，先核对有没有接过单。 |
| 回归 | 复核 B001 在 main 和维护分支的修复，逐入口说明结果。 |

默认不改业务代码。临时任务直接回答，不建资料。明确只读时即使全仓检查也不落盘。报告会区分源码推演、实际复现、待补证和排除依据。没有 Git、测试、子 Agent 或开发资料仍可定向检查，结论会说明可验证的边界。

持续排查默认在明确的项目工作空间中，与代码仓平级维护一份 `AI bug docs/`。地图指向入口和最近核实的版本，`runs/Rxxx.md` 保留进度与下一步，`issues/Bxxx-标题.md` 保存原卡和逐分支历史。全部跟踪分支关闭后才归入 `issues/closed/`。交付只取经核对的选中卡，开发端接单后才记排期。可选的[机械工具](src/ruan-bugfinder/scripts/bugfinder.py)仅检查编号和复制已审核的选卡，不自动脱敏、派工或关单。

## 维护和复测

- [验收方法](evals/README.md)包括运行包校验、临时安装、公开场景及独立对照。自动化测试可在仓库根执行 `python3 -B -X utf8 -m unittest discover -s tests -v`。
- [问题说明](design/ruan-bugfinder-设计解决的问题.md)、[首版设计](design/ruan-bugfinder-设计稿v1.0.0.md)和[版本页](design/versions/1.0.0.md)记录设计依据。[首版开发提示词](prompts/首版开发.md)保留用于追溯，后续使用[迭代与推送](prompts/迭代与推送.md)。
- 对本工具的漏查、误报等反馈按[反馈流程](feedback/README.md)在本仓使用 `$ruan-requirement-skills`。维护入口、设计、评测、安装器和反馈都不随产品安装。业务问题卡和私有排查材料留在业务工作空间。
