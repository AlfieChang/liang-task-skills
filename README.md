# 凉 · 任务前综合与任务后综合

**Liang Task Skills** · Two portable Agent Skills for planning a task, checking the outcome and deciding when to adapt a workflow. The instructions are in Chinese. No account, external API or background service is required.

这一对技能解决两个问题。动手前怎样选对方法，以及交付前怎样确认真的做到了。已有技能是可复用的经验。遇到过时接口、环境不匹配或更好的办法，允许更换实现，保留用户明确指定的条件。

| 入口 | 什么时候用 | 可以交付什么 |
| --- | --- | --- |
| [凉 · 任务前综合](skills/liang-before-task/SKILL.md) | 进入实际任务，或发现关键条件互相矛盾 | 决定下一步、保留项与验收依据 |
| [凉 · 任务后综合](skills/liang-after-task/SKILL.md) | 准备交付、发现返工或复核改进 | 结果、证据、限制和可选改进建议 |

## 开始使用

把 `skills/` 下面需要的**子目录**复制到宿主支持的技能目录。两个入口可独立使用。已有同名版本时先比较差异并备份，不直接覆盖。先通过宿主技能列表确认可见，再用一个小任务验证实际表现。仅复制文件不会自动建立全局钩子。

以支持直接指定技能名的 Codex 为例，可以参考下面两种用法。

> 请用 $liang-before-task 审视表格转换需求。保留公式和原顺序，输出一份可编辑副本，已知条件不要重复问。
>
> 交付前用 $liang-after-task 检查行标识、公式与可编辑性，说明没有验证的部分。

两个入口是指令文档，不要求安装 Python。想要重放可选的配对检查，可在仓库根目录使用 Python 3.10 以上版本。

~~~sh
python -B skills/liang-after-task/scripts/review.py examples/comparison.json
~~~

[完整示例](examples/worked-example.md) 演示如何把临时换方法和正式调整技能分开。[方法选择与版本迭代](docs/methods.md) 解释判据、结果与局限。

## 从问题找到方法

想把需求交给另一位执行者，可以试试这句。

> 用 $liang-before-task 给同事写一份展品归还核对指令。只读本地表格，重号单列，先给指令，不执行。

[专业提示词模板](skills/liang-before-task/references/prompt.md) 包含一份可直接改写的例子，以及只改一句和保持指定格式的处理办法。[方法选择指南](skills/liang-before-task/references/techniques.md) 用七个具体问题说明何时用消融实验、蒙特卡罗模拟、金字塔原理等方法，分别给出适用条件和验证方式。

### 试算一次超时风险

~~~sh
python -B skills/liang-before-task/scripts/scenario_risk.py skills/liang-before-task/references/scenario.json
~~~

示例使用虚构的处理与等待时间。严格超过 20 分钟的比例应接近三分之一，等于期限算按时。只用 Python 标准库，脚本仅读指定文件，不访问网络。参数与局限见[示例说明](skills/liang-before-task/references/techniques.md)。两个技能仍可独立复制，使用新版时请一并保留其子目录。

## 试一次完整迭代

例如，表格模板的样式好用，排序却会改动原始行序。这次可以留下样式、换掉排序。要让改动成为下一版默认行为，还需要在其他输入上验证。

1. 查看[试验计划](examples/plan.json)。给旧版和候选版定名，约定哪些行为必须保留。
2. 运行第一行，得到本次路线 `combine` 和计划编号。两版独立作答后，将判断依据写入[结果记录](examples/results.json)的副本。
3. 运行第二行。示例会得到 `candidate`，表示有一题改善，另两题通过。改动应用后还要复查入口与实际行为。

~~~sh
python -B skills/liang-after-task/scripts/cycle.py examples/plan.json
python -B skills/liang-after-task/scripts/cycle.py examples/plan.json examples/results.json
~~~

想看退步如何处理，可以在结果副本中把最后一题的 `alternative` 改成 `false`。重新检查应返回 `regression`，即使原题有改善。两段程序仅读取记录。它们不调用模型、不安装技能，也不会修改任何宿主配置。

## 适配自己

将个人偏好、专有工具、设备流程和文件位置留在本机。公开版保留任务路由、授权边界、精确改动、交付验证和复盘能力。默认没有固定用户名、硬编码工作盘、账号连接、强制提问或自动清理。

## 验证与维护

~~~sh
python -B -m unittest discover -s tests -v
python -B tools/test_check_repo.py -v
python -B tools/check_repo.py --head
~~~

最后一条需要 Git 克隆。检查程序核对发布文件集合和常见敏感字段，无法代替人工审阅。未启用自动部署或写入型 CI。

[Agent 协作约定](AGENTS.md) · [维护流程](docs/agent-workflow.md) · [贡献说明](CONTRIBUTING.md) · [版本历史](CHANGELOG.md) · [安全说明](SECURITY.md)

本仓库尚未指定开源许可证。公开可读不代表授予再分发权。
