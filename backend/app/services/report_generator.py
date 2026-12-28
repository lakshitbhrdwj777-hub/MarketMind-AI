"""PDF and CSV report generation utilities.

Uses reportlab when installed; falls back cleanly to a valid minimal pure-Python
PDF generator so PDF export works out of the box even without native PDF libs.
"""
from __future__ import annotations

import csv
import io
import json
from typing import Any, Dict, List


def _escape_pdf_text(text: str) -> str:
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _build_minimal_pdf(lines: List[str]) -> bytes:
    """Create a clean single-page or multi-page valid PDF 1.4 document in pure Python."""
    # Paginate at ~48 lines per page
    page_size = 48
    pages = [lines[i : i + page_size] for i in range(0, max(len(lines), 1), page_size)]

    objects: List[bytes] = []
    # 1: Catalog, 2: Pages, 3: Font
    page_obj_nums = []
    content_obj_nums = []
    next_num = 4
    for _ in pages:
        page_obj_nums.append(next_num)
        next_num += 1
        content_obj_nums.append(next_num)
        next_num += 1

    kids_str = " ".join(f"{n} 0 R" for n in page_obj_nums)
    objects.append(b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n")
    objects.append(
        f"2 0 obj << /Type /Pages /Kids [{kids_str}] /Count {len(pages)} >> endobj\n".encode("latin-1")
    )
    objects.append(b"3 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n")

    for p_idx, page_lines in enumerate(pages):
        p_num = page_obj_nums[p_idx]
        c_num = content_obj_nums[p_idx]
        stream_parts = ["BT", "/F1 10 Tf", "45 770 Td", "14 TL"]
        for line in page_lines:
            safe = _escape_pdf_text(line[:98].encode("latin-1", "replace").decode("latin-1"))
            stream_parts.append(f"({safe}) Tj T*")
        stream_parts.append("ET")
        stream_bytes = "\n".join(stream_parts).encode("latin-1")
        objects.append(
            f"{p_num} 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            f"/Resources << /Font << /F1 3 0 R >> >> /Contents {c_num} 0 R >> endobj\n".encode("latin-1")
        )
        objects.append(
            f"{c_num} 0 obj << /Length {len(stream_bytes)} >> stream\n".encode("latin-1")
            + stream_bytes
            + b"\nendstream endobj\n"
        )

    out = io.BytesIO()
    out.write(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objects:
        offsets.append(out.tell())
        out.write(obj)
    xref_pos = out.tell()
    out.write(f"xref\n0 {len(offsets)}\n".encode("latin-1"))
    out.write(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        out.write(f"{off:010d} 00000 n \n".encode("latin-1"))
    out.write(
        f"trailer << /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("latin-1")
    )
    return out.getvalue()


def generate_report_pdf(title: str, report_type: str, summary: str, content: Dict[str, Any]) -> bytes:
    """Render report data as a downloadable PDF document."""
    try:
        from reportlab.lib.pagesizes import LETTER
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

        buf = io.BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=LETTER, title=title)
        styles = getSampleStyleSheet()
        story = [
            Paragraph(title, styles["Title"]),
            Paragraph(f"Report Type: {report_type.replace('_', ' ').title()}", styles["Heading3"]),
            Spacer(1, 12),
            Paragraph("Executive Summary", styles["Heading2"]),
            Paragraph(summary, styles["BodyText"]),
            Spacer(1, 12),
            Paragraph("Structured Metrics & Findings", styles["Heading2"]),
        ]
        for key, value in content.items():
            story.append(Paragraph(key.replace("_", " ").title(), styles["Heading4"]))
            serialized = json.dumps(value, indent=2, default=str)[:2500]
            story.append(Paragraph(serialized.replace("\n", "<br/>").replace(" ", "&nbsp;"), styles["Code"]))
            story.append(Spacer(1, 8))
        doc.build(story)
        return buf.getvalue()
    except ImportError:
        lines = [
            f"MarketMind AI Report: {title}",
            f"Type: {report_type.replace('_', ' ').title()}",
            "=" * 70,
            "Executive Summary:",
            summary,
            "-" * 70,
        ]
        for key, value in content.items():
            lines.append(f"[{key.replace('_', ' ').title()}]")
            if isinstance(value, list):
                for item in value[:25]:
                    lines.append("  - " + json.dumps(item, default=str))
            elif isinstance(value, dict):
                for k, v in value.items():
                    lines.append(f"  {k}: {json.dumps(v, default=str)}")
            else:
                lines.append(f"  {value}")
            lines.append("")
        return _build_minimal_pdf(lines)


def generate_report_csv(title: str, report_type: str, content: Dict[str, Any]) -> bytes:
    """Flatten structured report content into downloadable CSV bytes."""
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["report_title", "report_type", "section", "key_or_index", "value"])

    for section, value in content.items():
        if isinstance(value, list):
            for idx, item in enumerate(value):
                if isinstance(item, dict):
                    writer.writerow([title, report_type, section, idx + 1, json.dumps(item, default=str)])
                else:
                    writer.writerow([title, report_type, section, idx + 1, str(item)])
        elif isinstance(value, dict):
            for k, v in value.items():
                writer.writerow([title, report_type, section, k, json.dumps(v, default=str)])
        else:
            writer.writerow([title, report_type, section, "value", str(value)])

    return buf.getvalue().encode("utf-8")
