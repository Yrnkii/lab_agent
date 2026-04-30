from __future__ import annotations

import argparse
import json
from pathlib import Path

from .workflow import LabAgentWorkflow


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="AI 实验复现与报告生成 Agent")
    parser.add_argument("--guide", required=True, help="实验指导书路径，支持 .md/.txt，安装可选依赖后支持 .docx/.pdf")
    parser.add_argument("--out", default="outputs/lab_run", help="生成成果目录")
    parser.add_argument("--language", choices=["python", "matlab", "c"], help="覆盖自动识别的代码语言")
    parser.add_argument("--json", action="store_true", help="以 JSON 输出运行摘要")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    result = LabAgentWorkflow().run(args.guide, args.out, args.language)
    summary = {
        "title": result.spec.title,
        "type": result.spec.experiment_type,
        "language": result.spec.preferred_language,
        "output_dir": str(Path(result.output_dir).resolve()),
        "validation_ok": result.validation.ok,
        "artifacts": [artifact.__dict__ for artifact in result.artifacts],
        "issues": result.validation.issues,
        "suggestions": result.validation.suggestions,
    }
    if args.json:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    else:
        print(f"实验: {summary['title']}")
        print(f"类型/语言: {summary['type']} / {summary['language']}")
        print(f"输出目录: {summary['output_dir']}")
        print(f"验证结果: {'通过' if result.validation.ok else '需检查'}")
        for artifact in result.artifacts:
            print(f"- {artifact.description}: {Path(artifact.path).resolve()}")
        if result.validation.issues:
            print("问题:")
            for issue in result.validation.issues:
                print(f"- {issue}")
    return 0 if result.validation.ok or result.spec.preferred_language != "python" else 1


if __name__ == "__main__":
    raise SystemExit(main())
