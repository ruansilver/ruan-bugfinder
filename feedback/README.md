# 我发现 Bugfinder 漏查了，怎样让它在下一版改进？

## 1　把材料放进 inbox

只需把对 **ruan-bugfinder 自身** 的反馈放进 [inbox/](inbox/)。一个文件、一组截图或按日期建子目录都可以。尽量带上你当时的请求、观察到的结果、你认为应该出现的结果和版本。没有正式模板要求。推荐使用新文件名保留旧输入。

例如，写下“增量排查时，我新增了批量撤销入口，旧库存文件没有变。报告沿用了上次的已查结论。下次应该把这个新入口单独列为待查”。这是改进排查能力的需求。某个订单实际多退了两次款，是业务项目的问题，保存在该项目的排查资料里。

## 2　收集需求

在本仓根新开 Codex 会话，直接发下面这行。它同时说明输入已经更新。

```text
$ruan-requirement-skills 输入已更新，请收集 feedback/inbox/ 里的反馈，核实本仓现状，整理下一版范围并给出交接结果。
```

上面的名字是[本仓入口](../.agents/skills/ruan-requirement-skills/SKILL.md)，复用已安装的 `$ruan-requirement-discovery`。宿主未列出仓库入口时可直接用以下请求。

```text
$ruan-requirement-discovery 输入已更新。按 feedback/README.md 收集 feedback/inbox/ 的反馈，以本仓为代码根，输出到 feedback/inbox-requirement-discovery/。只做需求分析。
```

不要求用户自己建分析目录、编号或填写索引。以 `feedback/inbox-requirement-discovery/ENTRY.md` 恢复。原始文件和分析结果都由 Git 忽略。换会话用同一个工作副本，单独从远端克隆看不到这些资料。

- 对照当前源码、设计、回归场景和实测报告。已有结论只在适用范围内沿用。旧材料变动时重新核对关联需求，保留编号和历史决定。
- 按需求发现 Skill 的标准维护 FEEDBACK_INDEX、CONTEXT、DECISIONS、CONFLICTS、CURRENT_QUESTIONS 和 requirements/REQ-xxx.md。出现会改变范围的分歧时，只问无法从本仓确定的事项。
- 最后在 ENTRY 的现有恢复信息中补充本轮对照的 Git 提交、已选 REQ、排除和阻塞项、已有交付记录、下一步。以实际用户选择为准，未选择时列候选。每个选项给出可观察的改进和应保留的原行为。就绪条件沿用 `planning-ready`。不复制需求正文。
- 例如 REQ-007 已就绪且列入本轮，针对新增批量入口。REQ-008 与旧行为冲突，保留待确认。新会话只处理 REQ-007。已交付的 REQ 若被新证据推翻，记录修订依据后才重新纳入。

## 3　交给新会话

在同一目录新开会话，发送[迭代与推送提示词](../prompts/迭代与推送.md)。它指向本地 ENTRY 和正式 REQ，完成实现、测试、文档、提交与远端核对。开发完成后回填本机交付记录，保留原件。下一轮仍向同一个 inbox 投放反馈。

不要上传真实业务日志、私密截图或原始分析。公开的版本设计和验证报告只写经过脱敏的行为、输入、差异和结论。首次实现还没有反馈分析时直接使用[首版提示词](../prompts/首版开发.md)。
