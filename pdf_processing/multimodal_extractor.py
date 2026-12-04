import os
import re
import logging
from typing import Dict, List, Any
import pymupdf as fitz

logger = logging.getLogger("eval_app.pdf.multimodal")

# LaTeX and math formula patterns
MATH_EQUATION_PATTERNS = [
    r"\\[a-zA-Z]+(?:\{[^}]*\})*",            # LaTeX commands e.g. \frac{a}{b}, \sum, \int
    r"[\$\$\$][^\$]+[\$\$\$]",               # Inline or block math $x^2 + y^2 = r^2$
    r"[a-zA-Z0-9_]+\s*=\s*[-+]?[0-9a-zA-Z_\\/()^]+(?:\s*[-+*/]\s*[-+]?[0-9a-zA-Z_\\/()^]+)+",  # Arithmetic/algebraic equations
    r"(?:lim|log|ln|sin|cos|tan|det|dim|ker|sup|inf)\s*[\(_]", # Math operators with arguments
    r"[∀∃∈∉⊂⊆∪∩∧∨¬⇒⇔∑∏∫∮√∂∇]",              # Unicode mathematical symbols
]

MATH_REGEX = re.compile("|".join(MATH_EQUATION_PATTERNS))

CODE_KEYWORDS = [
    "def ", "class ", "return ", "import ", "from ", "function ", "const ", "let ",
    "var ", "public ", "private ", "static ", "void ", "int ", "float ", "double ",
    "char ", "bool ", "struct ", "for (", "while (", "if (", "else {", "printf(", "cout <<",
    "std::", "SELECT ", "FROM ", "WHERE ", "INSERT INTO "
]


class MultimodalDocument:
    """Structured representation of a rich document preserving text,
    tables, equations, diagrams, state machines, and code snippets.
    """

    def __init__(self, filename: str = "", total_pages: int = 0):
        self.filename = filename
        self.total_pages = total_pages
        self.pages: List[Dict[str, Any]] = []
        self.summary: Dict[str, Any] = {
            "total_tables": 0,
            "total_images": 0,
            "total_diagrams": 0,
            "total_equations": 0,
            "total_code_blocks": 0,
            "has_multimodal_content": False,
        }

    def add_page(self, page_data: Dict[str, Any]):
        self.pages.append(page_data)
        self.summary["total_tables"] += len(page_data.get("tables", []))
        self.summary["total_images"] += len(page_data.get("images", []))
        self.summary["total_diagrams"] += len(page_data.get("diagrams", []))
        self.summary["total_equations"] += len(page_data.get("equations", []))
        self.summary["total_code_blocks"] += len(page_data.get("code_snippets", []))
        if (
            self.summary["total_tables"] > 0
            or self.summary["total_images"] > 0
            or self.summary["total_diagrams"] > 0
            or self.summary["total_equations"] > 0
            or self.summary["total_code_blocks"] > 0
        ):
            self.summary["has_multimodal_content"] = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "filename": self.filename,
            "total_pages": self.total_pages,
            "summary": self.summary,
            "pages": self.pages,
        }

    def to_prompt_context(self, max_chars: int = 20000) -> str:
        """Converts structured document elements into a rich markdown context
        suitable for feeding into Gemini LLM prompts.
        """
        sections = []
        sections.append(f"# DOCUMENT STUDY MATERIAL: {self.filename}")
        sections.append(
            f"[Summary: {self.total_pages} Pages | "
            f"Detected: {self.summary['total_tables']} Tables, "
            f"{self.summary['total_diagrams']} Diagrams/Figures, "
            f"{self.summary['total_equations']} Equations, "
            f"{self.summary['total_code_blocks']} Code blocks]"
        )

        for p in self.pages:
            p_num = p.get("page_number", 1)
            p_text = p.get("text", "").strip()
            tables = p.get("tables", [])
            diagrams = p.get("diagrams", [])
            equations = p.get("equations", [])
            code_snippets = p.get("code_snippets", [])

            p_section = [f"--- PAGE {p_num} ---"]
            if p_text:
                p_section.append(p_text)

            # Ingest tables
            if tables:
                for idx, t in enumerate(tables, 1):
                    p_section.append(f"\n[TABLE {idx} (Page {p_num})]:\n{t.get('markdown', '')}")

            # Ingest diagrams & automata
            if diagrams:
                for idx, d in enumerate(diagrams, 1):
                    diag_type = d.get("diagram_type", "Diagram / Figure")
                    desc = d.get("description", "Structural diagram or visual illustration.")
                    p_section.append(f"\n[{diag_type.upper()} {idx} (Page {p_num})]:\n{desc}")

            # Ingest equations
            if equations:
                eq_lines = "\n".join(f"- {eq}" for eq in equations[:8])
                p_section.append(f"\n[MATHEMATICAL EQUATIONS (Page {p_num})]:\n{eq_lines}")

            # Ingest code snippets
            if code_snippets:
                for idx, c in enumerate(code_snippets[:3], 1):
                    p_section.append(f"\n[CODE SNIPPET {idx} (Page {p_num})]:\n```\n{c}\n```")

            sections.append("\n".join(p_section))

        full_context = "\n\n".join(sections)
        if len(full_context) > max_chars:
            return full_context[:max_chars] + "\n\n[... Remaining content truncated for token limits ...]"
        return full_context


def extract_tables_from_page(page: fitz.Page) -> List[Dict[str, Any]]:
    """Extracts tabular data from a PDF page using PyMuPDF table finder."""
    extracted_tables = []
    try:
        # PyMuPDF built-in find_tables
        tabs = page.find_tables()
        if tabs and hasattr(tabs, "tables"):
            for t_idx, tab in enumerate(tabs.tables):
                extracted_data = tab.extract()
                if not extracted_data or len(extracted_data) < 2:
                    continue

                # Build markdown representation
                headers = [str(c or "").strip().replace("\n", " ") for c in extracted_data[0]]
                md_rows = [
                    "| " + " | ".join(headers) + " |",
                    "| " + " | ".join(["---"] * len(headers)) + " |",
                ]

                for row in extracted_data[1:]:
                    cells = [str(c or "").strip().replace("\n", " ") for c in row]
                    # Ensure matching cell count
                    if len(cells) < len(headers):
                        cells += [""] * (len(headers) - len(cells))
                    elif len(cells) > len(headers):
                        cells = cells[: len(headers)]
                    md_rows.append("| " + " | ".join(cells) + " |")

                extracted_tables.append({
                    "table_index": t_idx + 1,
                    "rows_count": len(extracted_data),
                    "cols_count": len(headers),
                    "headers": headers,
                    "markdown": "\n".join(md_rows),
                })
    except Exception as e:
        logger.debug("Table finder skipped or not supported on this page: %s", e)

    return extracted_tables


def detect_diagrams_from_page(page: fitz.Page, page_text: str) -> List[Dict[str, Any]]:
    """Detects vector drawings, state machines, flowcharts, and raster figures."""
    diagrams = []
    try:
        # 1. Check vector drawings
        drawings = page.get_drawings()
        img_list = page.get_images()

        num_drawings = len(drawings)
        num_images = len(img_list)

        # Check for state machine / automata keywords in adjacent text
        is_state_machine = bool(re.search(r"\b(DFA|NFA|automata|state machine|transition table|transitions|start state|final state|q0|q1)\b", page_text, re.IGNORECASE))
        is_flowchart = bool(re.search(r"\b(flowchart|decision|process flow|flow diagram)\b", page_text, re.IGNORECASE))
        is_graph_chart = bool(re.search(r"\b(graph|bar chart|histogram|scatter plot|plot)\b", page_text, re.IGNORECASE))

        if num_drawings >= 10 or num_images > 0 or is_state_machine or is_flowchart or is_graph_chart:
            if is_state_machine:
                diag_type = "Automata / State Machine Diagram"
                desc = (
                    "State transition diagram or automata graph detected on page. "
                    "Represents formal states (e.g. q0, q1), labeled transition symbols, and acceptance criteria."
                )
            elif is_flowchart:
                diag_type = "Flowchart / Process Diagram"
                desc = "Flowchart illustrating step-by-step logic flow, decision branches, and execution stages."
            elif is_graph_chart:
                diag_type = "Data Graph / Chart"
                desc = "Data visualization chart displaying metric distributions, trends, or analytical coordinates."
            elif num_images > 0:
                diag_type = "Embedded Figure / Diagram"
                desc = f"Visual figure/diagram embedded on page ({num_images} image asset(s) present)."
            else:
                diag_type = "Technical Schematic / Diagram"
                desc = f"Vector schematic containing {num_drawings} vector geometry paths and connection contours."

            diagrams.append({
                "diagram_type": diag_type,
                "drawing_paths": num_drawings,
                "raster_images": num_images,
                "description": desc,
            })

    except Exception as e:
        logger.debug("Diagram detection error on page: %s", e)

    return diagrams


def detect_equations_from_text(text: str) -> List[str]:
    """Extracts mathematical equations and formulas from page text."""
    equations = []
    lines = text.splitlines()

    for line in lines:
        line_s = line.strip()
        if len(line_s) < 3 or len(line_s) > 200:
            continue

        # Check for LaTeX commands or math patterns
        if MATH_REGEX.search(line_s):
            # Clean and add
            cleaned = re.sub(r"\s+", " ", line_s)
            if cleaned not in equations:
                equations.append(cleaned)
        elif re.search(r"[a-zA-Z]\s*=\s*[0-9a-zA-Z\(\)\+\-\*/\^]+", line_s) and not any(w in line_s for w in ["==", "!=", "print", "var "]):
            cleaned = re.sub(r"\s+", " ", line_s)
            if cleaned not in equations:
                equations.append(cleaned)

    return equations[:15]


def detect_code_snippets_from_text(text: str) -> List[str]:
    """Detects multi-line code blocks and algorithms."""
    code_blocks = []
    lines = text.splitlines()
    current_block = []

    for line in lines:
        stripped = line.strip()
        is_code_line = any(kw in line for kw in CODE_KEYWORDS) or (line.startswith("    ") and len(stripped) > 5)

        if is_code_line:
            current_block.append(line)
        else:
            if len(current_block) >= 3:
                code_blocks.append("\n".join(current_block))
            current_block = []

    if len(current_block) >= 3:
        code_blocks.append("\n".join(current_block))

    return code_blocks[:5]


def extract_multimodal_pdf(pdf_path: str, max_pages: int = 100) -> MultimodalDocument:
    """Comprehensive Multimodal PDF Analysis pipeline.
    Extracts text, structured tables, equations, vector diagrams/state machines,
    and code snippets for each page.
    """
    if not os.path.exists(pdf_path):
        raise FileNotFoundError(f"PDF file not found at path: {pdf_path}")

    filename = os.path.basename(pdf_path)
    doc_struct = MultimodalDocument(filename=filename)

    try:
        doc = fitz.open(pdf_path)
        doc_struct.total_pages = len(doc)
        pages_to_read = min(len(doc), max_pages)

        for p_idx in range(pages_to_read):
            page = doc.load_page(p_idx)
            page_num = p_idx + 1

            # 1. Text extraction
            page_text = page.get_text("text") or ""

            # 2. Table extraction
            tables = extract_tables_from_page(page)

            # 3. Diagram and figure detection
            diagrams = detect_diagrams_from_page(page, page_text)

            # 4. Math equation extraction
            equations = detect_equations_from_text(page_text)

            # 5. Code snippets extraction
            code_snippets = detect_code_snippets_from_text(page_text)

            # 6. Images metadata
            image_infos = []
            try:
                for img in page.get_images():
                    xref = img[0]
                    base_img = doc.extract_image(xref)
                    if base_img:
                        image_infos.append({
                            "xref": xref,
                            "width": base_img.get("width", 0),
                            "height": base_img.get("height", 0),
                            "format": base_img.get("ext", "png"),
                        })
            except Exception as img_err:
                logger.warning("Image metadata extraction failed on page %s of %s: %s", page_num, filename, img_err)

            page_data = {
                "page_number": page_num,
                "text": page_text,
                "tables": tables,
                "diagrams": diagrams,
                "equations": equations,
                "code_snippets": code_snippets,
                "images": image_infos,
            }
            doc_struct.add_page(page_data)

        doc.close()
        logger.info(
            "Multimodal PDF extraction completed | file=%s | pages=%s | tables=%s | diagrams=%s | equations=%s",
            filename,
            pages_to_read,
            doc_struct.summary["total_tables"],
            doc_struct.summary["total_diagrams"],
            doc_struct.summary["total_equations"],
        )
        return doc_struct

    except Exception as e:
        logger.error("Multimodal extraction failed for %s: %s", pdf_path, e, exc_info=True)
        # Fallback to plain text if fitz multimodal throws
        fallback_doc = MultimodalDocument(filename=filename, total_pages=1)
        try:
            doc = fitz.open(pdf_path)
            raw_text = "\n".join(p.get_text("text") for p in doc)
            doc.close()
        except Exception as fallback_err:
            logger.error("Plain-text fallback extraction also failed for %s: %s", pdf_path, fallback_err)
            raw_text = ""
        fallback_doc.add_page({
            "page_number": 1,
            "text": raw_text,
            "tables": [],
            "diagrams": [],
            "equations": [],
            "code_snippets": [],
            "images": [],
        })
        return fallback_doc
