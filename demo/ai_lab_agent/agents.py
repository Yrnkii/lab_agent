from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

from .models import ExperimentSpec, GeneratedArtifact, ValidationResult, WorkItem


def _clean_lines(text: str) -> list[str]:
    return [line.strip(" \t\r\n-*#：:") for line in text.splitlines() if line.strip()]


class TaskParsingAgent:
    name = "任务解析 Agent"

    SECTION_ALIASES = {
        "objectives": ("实验目的", "实验目标", "任务目标", "目标"),
        "environment": ("环境要求", "实验环境", "软件环境", "硬件环境", "依赖"),
        "inputs": ("输入数据", "数据集", "实验数据", "输入"),
        "outputs": ("输出结果", "提交内容", "实验结果", "输出"),
        "grading_points": ("评分标准", "评分要点", "考核要求", "验收标准"),
    }

    def parse(self, text: str, source_path: str = "", language: str | None = None) -> ExperimentSpec:
        lines = _clean_lines(text)
        title = self._guess_title(lines)
        experiment_type = self._guess_type(text)
        preferred_language = language or self._guess_language(text, experiment_type)
        buckets = self._extract_sections(text)

        tasks = [
            WorkItem("T1", "数据准备与路径检查", "任务解析 Agent", "done", "已从指导书提取输入数据要求。"),
            WorkItem("T2", "算法实现与代码生成", "代码生成 Agent"),
            WorkItem("T3", "运行验证与异常检查", "运行验证 Agent"),
            WorkItem("T4", "结果分析与报告初稿", "分析写作 Agent"),
        ]
        return ExperimentSpec(
            title=title,
            experiment_type=experiment_type,
            preferred_language=preferred_language,
            objectives=buckets["objectives"] or self._fallback_objectives(experiment_type),
            environment=buckets["environment"] or self._fallback_environment(preferred_language),
            inputs=buckets["inputs"] or ["按指导书准备数据；若未给出数据集，本原型会生成最小示例数据。"],
            outputs=buckets["outputs"] or ["可运行代码", "实验指标", "结果图或结果文件", "实验报告初稿"],
            grading_points=buckets["grading_points"] or ["代码可复现", "指标计算正确", "结果分析有原因解释", "报告结构完整"],
            tasks=tasks,
            source_path=source_path,
        )

    def _guess_title(self, lines: list[str]) -> str:
        for line in lines[:10]:
            if 4 <= len(line) <= 80 and not re.search(r"^(实验目的|环境要求|输入|输出|评分)", line):
                return line
        return "机器学习/图像处理/嵌入式实验"

    def _guess_type(self, text: str) -> str:
        lowered = text.lower()
        if any(word in lowered for word in ["cnn", "分类", "回归", "sklearn", "机器学习", "神经网络"]):
            return "machine_learning"
        if any(word in lowered for word in ["图像", "滤波", "边缘", "opencv", "直方图"]):
            return "image_processing"
        if any(word in lowered for word in ["单片机", "stm32", "嵌入式", "gpio", "uart", "c语言"]):
            return "embedded"
        return "general"

    def _guess_language(self, text: str, experiment_type: str) -> str:
        lowered = text.lower()
        if "matlab" in lowered:
            return "matlab"
        if any(word in lowered for word in ["c语言", "stm32", "keil", "gcc"]):
            return "c"
        if "python" in lowered or experiment_type in {"machine_learning", "image_processing"}:
            return "python"
        return "python"

    def _extract_sections(self, text: str) -> dict[str, list[str]]:
        result = {key: [] for key in self.SECTION_ALIASES}
        current: str | None = None
        for raw_line in text.splitlines():
            line = raw_line.strip()
            if not line:
                continue
            normalized = line.strip("#* -\t")
            for key, aliases in self.SECTION_ALIASES.items():
                if any(normalized.startswith(alias) for alias in aliases):
                    current = key
                    tail = re.sub(r"^[^:：]{2,12}[:：]?", "", normalized).strip()
                    if tail and tail != normalized:
                        result[key].append(tail)
                    break
            else:
                if current and len(normalized) > 1:
                    result[current].append(normalized)
        return {key: self._dedupe(values[:8]) for key, values in result.items()}

    def _dedupe(self, values: list[str]) -> list[str]:
        seen: set[str] = set()
        cleaned = []
        for value in values:
            value = value.strip("；;。.")
            if value and value not in seen:
                cleaned.append(value)
                seen.add(value)
        return cleaned

    def _fallback_objectives(self, experiment_type: str) -> list[str]:
        labels = {
            "machine_learning": "掌握模型训练、评价指标计算和误差分析流程",
            "image_processing": "掌握图像预处理、算法处理和结果可视化流程",
            "embedded": "掌握外设初始化、主循环控制和调试记录方法",
            "general": "完成实验任务复现并形成结构完整的报告",
        }
        return [labels[experiment_type]]

    def _fallback_environment(self, language: str) -> list[str]:
        defaults = {
            "python": "Python 3.10+，仅使用标准库生成可运行基线",
            "matlab": "MATLAB R2020b+ 或 Octave 兼容语法",
            "c": "C99 编译器；嵌入式实验按目标板补充 HAL/驱动库",
        }
        return [defaults.get(language, defaults["python"])]


class CodeGenerationAgent:
    name = "代码生成 Agent"

    def generate(self, spec: ExperimentSpec, output_dir: Path) -> list[GeneratedArtifact]:
        src_dir = output_dir / "src"
        src_dir.mkdir(parents=True, exist_ok=True)
        if spec.preferred_language == "matlab":
            code_path = src_dir / "experiment.m"
            code_path.write_text(self._matlab_template(spec), encoding="utf-8")
        elif spec.preferred_language == "c":
            code_path = src_dir / "experiment.c"
            code_path.write_text(self._c_template(spec), encoding="utf-8")
        else:
            code_path = src_dir / "experiment.py"
            code_path.write_text(self._python_template(spec), encoding="utf-8")

        spec.tasks[1].status = "done"
        spec.tasks[1].output = str(code_path)
        return [GeneratedArtifact(str(code_path), f"{spec.preferred_language} 实验代码")]

    def _python_template(self, spec: ExperimentSpec) -> str:
        return f'''"""
Generated experiment code for: {spec.title}
Type: {spec.experiment_type}

This baseline is intentionally dependency-light so students can reproduce it first,
then replace the toy data or algorithm block according to the lab guide.
"""

from __future__ import annotations

import csv
import json
import math
from pathlib import Path


OUT_DIR = Path(__file__).resolve().parents[1] / "results"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def load_or_create_data() -> list[tuple[float, float]]:
    data_path = OUT_DIR / "sample_data.csv"
    if not data_path.exists():
        rows = [(x, 2.0 * x + 1.0 + ((-1) ** x) * 0.3) for x in range(1, 11)]
        with data_path.open("w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(["x", "y"])
            writer.writerows(rows)
    with data_path.open("r", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        return [(float(row["x"]), float(row["y"])) for row in reader]


def fit_linear_regression(rows: list[tuple[float, float]]) -> tuple[float, float]:
    n = len(rows)
    mean_x = sum(x for x, _ in rows) / n
    mean_y = sum(y for _, y in rows) / n
    numerator = sum((x - mean_x) * (y - mean_y) for x, y in rows)
    denominator = sum((x - mean_x) ** 2 for x, _ in rows)
    slope = numerator / denominator if denominator else 0.0
    intercept = mean_y - slope * mean_x
    return slope, intercept


def evaluate(rows: list[tuple[float, float]], slope: float, intercept: float) -> dict[str, float]:
    predictions = [slope * x + intercept for x, _ in rows]
    actuals = [y for _, y in rows]
    mse = sum((pred - y) ** 2 for pred, y in zip(predictions, actuals)) / len(rows)
    mae = sum(abs(pred - y) for pred, y in zip(predictions, actuals)) / len(rows)
    variance = sum((y - sum(actuals) / len(actuals)) ** 2 for y in actuals)
    residual = sum((pred - y) ** 2 for pred, y in zip(predictions, actuals))
    r2 = 1 - residual / variance if variance else 0.0
    return {{"mse": mse, "mae": mae, "r2": r2, "rmse": math.sqrt(mse)}}


def main() -> None:
    rows = load_or_create_data()
    slope, intercept = fit_linear_regression(rows)
    metrics = evaluate(rows, slope, intercept)
    result = {{
        "experiment_title": {spec.title!r},
        "model": "least_squares_linear_regression",
        "parameters": {{"slope": slope, "intercept": intercept}},
        "metrics": metrics,
        "data_size": len(rows),
    }}
    (OUT_DIR / "metrics.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
'''

    def _matlab_template(self, spec: ExperimentSpec) -> str:
        return f"""% Generated experiment code for: {spec.title}
% Replace sample data with the dataset required by the guide.

x = (1:10)';
y = 2.0 * x + 1.0 + 0.3 * (-1) .^ x;

p = polyfit(x, y, 1);
y_pred = polyval(p, x);
mse = mean((y_pred - y) .^ 2);
mae = mean(abs(y_pred - y));

fprintf('slope=%.4f, intercept=%.4f\\n', p(1), p(2));
fprintf('mse=%.4f, mae=%.4f\\n', mse, mae);
"""

    def _c_template(self, spec: ExperimentSpec) -> str:
        return f"""/*
 * Generated experiment code for: {spec.title}
 * Embedded/C baseline: adapt init_peripherals() and read_sensor_value()
 * to the target board required by the guide.
 */

#include <stdio.h>

static void init_peripherals(void) {{
    puts("init peripherals: GPIO/UART/ADC placeholders");
}}

static int read_sensor_value(void) {{
    return 42;
}}

int main(void) {{
    init_peripherals();
    for (int step = 0; step < 5; ++step) {{
        int value = read_sensor_value();
        printf("step=%d,value=%d\\n", step, value);
    }}
    return 0;
}}
"""


class RunValidationAgent:
    name = "运行验证 Agent"

    def validate(self, spec: ExperimentSpec, output_dir: Path) -> ValidationResult:
        if spec.preferred_language != "python":
            result = ValidationResult(
                ok=True,
                suggestions=[
                    f"{spec.preferred_language} 代码已生成；请在对应 IDE/工具链中编译运行。",
                    "补充真实硬件/数据集路径后，再记录输出日志和关键指标。",
                ],
            )
            spec.tasks[2].status = "done"
            spec.tasks[2].evidence = "非 Python 代码执行环境需要用户本地工具链。"
            return result

        code_path = (output_dir / "src" / "experiment.py").resolve()
        completed = subprocess.run(
            [sys.executable, str(code_path)],
            cwd=str(output_dir),
            capture_output=True,
            text=True,
            timeout=30,
        )
        issues: list[str] = []
        suggestions: list[str] = []
        metrics = {}
        if completed.returncode != 0:
            issues.append("代码运行失败。")
            suggestions.append("检查 Python 版本、文件路径和缺失依赖。")
        else:
            metrics_path = output_dir / "results" / "metrics.json"
            if metrics_path.exists():
                data = json.loads(metrics_path.read_text(encoding="utf-8"))
                metrics = data.get("metrics", {})
                if metrics.get("r2", 0) < 0.5:
                    issues.append("拟合指标偏低，可能需要检查特征、标签或模型假设。")
                    suggestions.append("尝试标准化数据、增加特征或更换模型。")
            else:
                issues.append("未生成 metrics.json。")
                suggestions.append("确保代码把关键实验指标写入 results/metrics.json。")

        ok = completed.returncode == 0 and not issues
        spec.tasks[2].status = "done" if completed.returncode == 0 else "blocked"
        spec.tasks[2].evidence = "已执行 Python 实验脚本。" if completed.returncode == 0 else "执行失败。"
        return ValidationResult(
            ok=ok,
            issues=issues,
            suggestions=suggestions,
            metrics=metrics,
            stdout=completed.stdout,
            stderr=completed.stderr,
        )


class AnalysisWritingAgent:
    name = "分析写作 Agent"

    def write(self, spec: ExperimentSpec, validation: ValidationResult, output_dir: Path) -> list[GeneratedArtifact]:
        report_path = output_dir / "report_draft.md"
        status_path = output_dir / "task_status.json"
        spec.tasks[3].status = "done"
        spec.tasks[3].output = str(report_path)
        report_path.write_text(self._report(spec, validation), encoding="utf-8")
        status_path.write_text(
            json.dumps(
                {
                    "title": spec.title,
                    "experiment_type": spec.experiment_type,
                    "preferred_language": spec.preferred_language,
                    "tasks": [task.__dict__ for task in spec.tasks],
                    "validation": validation.__dict__,
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
        return [
            GeneratedArtifact(str(report_path), "实验报告初稿"),
            GeneratedArtifact(str(status_path), "统一任务状态表"),
        ]

    def _report(self, spec: ExperimentSpec, validation: ValidationResult) -> str:
        metrics_text = "\n".join(f"- {key}: {value:.4f}" for key, value in validation.metrics.items())
        if not metrics_text:
            metrics_text = "- 暂无自动指标；请粘贴真实运行日志或硬件观测结果后补充。"
        issue_text = "\n".join(f"- {item}" for item in validation.issues) or "- 自动验证未发现阻塞问题。"
        suggestion_text = "\n".join(f"- {item}" for item in validation.suggestions) or "- 后续可替换真实数据集并进行多组参数对比。"
        return f"""# {spec.title}

## 一、实验目的
{self._bullets(spec.objectives)}

## 二、实验环境
{self._bullets(spec.environment)}

## 三、实验任务拆解
{self._task_table(spec)}

## 四、输入与输出
**输入数据**
{self._bullets(spec.inputs)}

**预期输出**
{self._bullets(spec.outputs)}

## 五、实现思路
本实验按照“数据准备、算法实现、运行验证、报告分析”的闭环流程复现。首先确认输入数据路径和格式，再运行基线代码得到可检查的指标文件；随后根据指标异常、依赖缺失或路径错误进行修正，最后把实验现象转化为原因分析和改进方案。

## 六、结果与讨论
自动验证得到的关键指标如下：

{metrics_text}

需要关注的问题：

{issue_text}

结果讨论应避免只写“效果较好/较差”。可以从数据规模、噪声、模型假设、参数选择和运行环境五个角度解释指标变化。例如，当误差偏大时，优先检查输入数据是否与标签对应、训练与测试划分是否合理，以及算法假设是否匹配实验对象。

## 七、调参方案
- 建立基线结果，固定随机种子或输入样例，保证每次运行可比较。
- 每次只调整一个关键参数，记录参数值、指标变化和可能原因。
- 至少保留一组失败或效果较差的设置，用于说明实验边界和改进方向。

## 八、评分要点对照
{self._bullets(spec.grading_points)}

## 九、实验总结
本次实验形成了从指导书解析到代码生成、运行验证和报告草稿的完整链路。后续提交前，应把示例数据替换为课程指定数据，补充截图、日志或硬件现象，并结合评分要点检查代码注释、结果文件和讨论内容是否完整。

## 十、修改建议
{suggestion_text}
"""

    def _bullets(self, values: list[str]) -> str:
        return "\n".join(f"- {value}" for value in values)

    def _task_table(self, spec: ExperimentSpec) -> str:
        rows = ["| ID | 子任务 | 负责 Agent | 状态 | 输出 |", "|---|---|---|---|---|"]
        for task in spec.tasks:
            rows.append(f"| {task.id} | {task.title} | {task.owner} | {task.status} | {task.output or task.evidence} |")
        return "\n".join(rows)
