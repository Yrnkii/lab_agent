from __future__ import annotations

from pathlib import Path


def load_guide(path: str | Path) -> str:
    """Load a lab guide from text-like files, with graceful optional DOCX/PDF support."""
    guide_path = Path(path)
    if not guide_path.exists():
        raise FileNotFoundError(f"实验指导书不存在: {guide_path}")

    suffix = guide_path.suffix.lower()
    if suffix in {".txt", ".md", ".markdown"}:
        return guide_path.read_text(encoding="utf-8")

    if suffix == ".docx":
        try:
            from docx import Document  # type: ignore
        except ImportError as exc:
            raise RuntimeError("读取 DOCX 需要安装 python-docx。") from exc
        doc = Document(str(guide_path))
        return "\n".join(p.text for p in doc.paragraphs if p.text.strip())

    if suffix == ".pdf":
        try:
            from pypdf import PdfReader  # type: ignore
        except ImportError as exc:
            raise RuntimeError("读取 PDF 需要安装 pypdf。") from exc
        reader = PdfReader(str(guide_path))
        return "\n".join(page.extract_text() or "" for page in reader.pages)

    raise ValueError(f"暂不支持的文件类型: {suffix}")
