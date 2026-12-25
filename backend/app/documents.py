"""md, docx 파일을 읽어 조항 단위로 나눈다.

두 형식을 먼저 같은 모양의 줄 목록으로 바꾼 다음, 나누는 규칙은 하나만 쓴다.
"""
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from docx import Document as open_docx
from docx.table import Table

SUPPORTED = {".md", ".docx"}
CLAUSE = re.compile(r"^#{2,}\s+(\d+(?:\.\d+)*)\.?\s+(.+)$")
META = re.compile(r"^-?\s*(문서번호|개정|시행일)\s*:\s*(.+)$")


class DocumentError(ValueError):
    """문서 형식이 약속과 다를 때."""


@dataclass
class Clause:
    clause_no: str
    heading: str
    body: str


@dataclass
class ParsedDocument:
    doc_no: str
    title: str
    revision: int
    effective_date: date
    file_name: str
    clauses: list[Clause]


def read_md(path: Path) -> list[str]:
    raw = path.read_bytes()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp949")   # 오래된 한글 윈도우 파일
    return text.splitlines()


def read_docx(path: Path) -> list[str]:
    lines = []
    for block in open_docx(str(path)).iter_inner_content():   # 문단과 표를 문서 순서대로
        if isinstance(block, Table):
            lines += table_lines(block)
        elif block.style.name == "Title":
            lines.append("# " + block.text)
        elif block.style.name.startswith("Heading"):
            level = int(block.style.name.split()[-1])
            lines.append("#" * (level + 1) + " " + block.text)
        else:
            lines.append(block.text)
    return lines


def table_lines(table: Table) -> list[str]:
    rows = [[cell.text.strip() for cell in row.cells] for row in table.rows]
    if len(rows[0]) == 2:
        return [f"{key}: {value}" for key, value in rows]
    # 여러 열이면 줄마다 열 이름을 붙인다. 한 줄만 떼어 읽어도 뜻이 통해야 하기 때문이다.
    header, *data = rows
    return [", ".join(f"{h} {v}" for h, v in zip(header, row)) for row in data]


def parse(path: Path) -> ParsedDocument:
    lines = read_docx(path) if path.suffix.lower() == ".docx" else read_md(path)
    title, meta, clauses = "", {}, []
    parents: dict[int, str] = {}   # 번호 깊이 -> 제목
    current: Clause | None = None

    for line in (raw.strip() for raw in lines):
        if match := CLAUSE.match(line):
            number, name = match.groups()
            depth = number.count(".") + 1
            parents = {d: t for d, t in parents.items() if d < depth}
            current = Clause(number, " > ".join([*parents.values(), name]), "")
            parents[depth] = name
            clauses.append(current)
        elif line.startswith("# "):
            title = line[2:].strip()
        elif current is None:
            if match := META.match(line):
                meta[match.group(1)] = match.group(2).strip()
        elif line:
            current.body = f"{current.body}\n{line}".strip()

    clauses = [c for c in clauses if c.body]   # 제목만 있는 상위 항목은 뺀다
    missing = [key for key in ("문서번호", "개정", "시행일") if key not in meta]
    if not title:
        missing.insert(0, "제목")
    if missing:
        raise DocumentError(f"{path.name}: {', '.join(missing)} 항목이 없습니다")
    if not clauses:
        raise DocumentError(f"{path.name}: '3.2 제목' 형태의 조항을 찾지 못했습니다")
    try:
        revision, effective = int(meta["개정"]), date.fromisoformat(meta["시행일"])
    except ValueError as error:
        raise DocumentError(f"{path.name}: 개정은 숫자, 시행일은 YYYY-MM-DD여야 합니다") from error
    return ParsedDocument(meta["문서번호"], title, revision, effective, path.name, clauses)
