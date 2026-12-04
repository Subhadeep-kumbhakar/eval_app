import pytest
from pdf_processing.multimodal_extractor import (
    detect_equations_from_text,
    detect_code_snippets_from_text,
    MultimodalDocument,
)


def test_detect_equations_from_text():
    sample_text = """
    In Turing machines, the transition is defined as $\\delta(q_0, a) = (q_1, b, R)$.
    The time complexity is bounded by:
    $$O(n \\log n)$$
    Furthermore:
    \\[ E = mc^2 \\]
    And another inline equation: $\\sum_{i=1}^n i = \\frac{n(n+1)}{2}$.
    """
    eqs = detect_equations_from_text(sample_text)
    assert len(eqs) >= 3
    assert any("delta" in t or "\\delta" in t for t in eqs)
    assert any("O(n \\log n)" in t for t in eqs)
    assert any("mc^2" in t for t in eqs)


def test_detect_code_snippets_from_text():
    sample_text = """
    Here is the algorithm implementation:
    ```python
    def binary_search(arr, target):
        low, high = 0, len(arr) - 1
        while low <= high:
            mid = (low + high) // 2
            if arr[mid] == target:
                return mid
        return -1
    ```
    """
    snippets = detect_code_snippets_from_text(sample_text)
    assert len(snippets) >= 1
    assert any("binary_search" in s for s in snippets)


def test_multimodal_document_to_prompt_context():
    doc = MultimodalDocument(filename="automata_theory.pdf", total_pages=2)
    doc.add_page({
        "page_number": 1,
        "text": "Automata theory introduction and state transition",
        "tables": [
            {
                "table_index": 1,
                "headers": ["State", "Input 0", "Input 1"],
                "markdown": "| State | Input 0 | Input 1 |\n|---|---|---|\n| q0 | q1 | q0 |",
            }
        ],
        "images": [],
        "diagrams": [
            {
                "diagram_type": "State Machine / Automata Diagram",
                "description": "Visual diagram showing states and transitions between q0 and q1.",
            }
        ],
        "equations": ["\\delta: Q \\times \\Sigma \\to Q"],
        "code_snippets": ["def accepts(w): pass"],
    })

    assert doc.summary["total_tables"] == 1
    assert doc.summary["total_diagrams"] == 1
    assert doc.summary["total_equations"] == 1
    assert doc.summary["total_code_blocks"] == 1
    assert doc.summary["has_multimodal_content"] is True

    prompt_ctx = doc.to_prompt_context(max_chars=5000)
    assert "TABLE 1" in prompt_ctx
    assert "STATE MACHINE / AUTOMATA DIAGRAM" in prompt_ctx
    assert "MATHEMATICAL EQUATIONS" in prompt_ctx
    assert "CODE SNIPPET 1" in prompt_ctx
