# AI 实验复现与报告生成 Agent

这是一个本地可运行的多 Agent 原型，用来把实验指导书转成可提交成果草稿。它面向机器学习、图像处理、嵌入式等课程实验，重点解决代码难复现、结果缺少分析、报告结构不完整的问题。

## 多 Agent 流程

- 任务解析 Agent：读取指导书，抽取实验目标、环境要求、输入输出、评分要点，并生成统一任务状态表。
- 代码生成 Agent：按实验类型和语言生成 Python、MATLAB 或 C 基线代码，自动加入注释和结果输出。
- 运行验证 Agent：对 Python 代码进行实际执行，检查路径、依赖、指标文件和异常指标；MATLAB/C 给出工具链验证建议。
- 分析写作 Agent：根据实验要求和运行结果生成 `结果与讨论`、`调参方案`、`实验总结` 等报告初稿。

## 快速开始

```powershell
python -m ai_lab_agent.cli --guide sample_guides/ml_linear_regression.md --out outputs/demo
```

也可以指定语言：

```powershell
python -m ai_lab_agent.cli --guide sample_guides/ml_linear_regression.md --out outputs/matlab_demo --language matlab
python -m ai_lab_agent.cli --guide sample_guides/ml_linear_regression.md --out outputs/c_demo --language c
```

## 生成内容

运行后会生成：

- `src/experiment.py`、`src/experiment.m` 或 `src/experiment.c`
- `results/metrics.json`，Python 工作流会自动生成
- `report_draft.md`
- `task_status.json`

## 测试

```powershell
python -m unittest discover -s tests
```

## 设计说明

当前版本不依赖网络或外部大模型，使用规则抽取和保守模板先跑通闭环。后续可以在 `TaskParsingAgent` 和 `AnalysisWritingAgent` 内接入 LLM，把指导书理解、代码补全和报告润色做得更智能。
