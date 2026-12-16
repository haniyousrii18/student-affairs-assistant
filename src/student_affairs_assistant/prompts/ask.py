"""Prompt builder for the /ask flow (pure text, no I/O)."""

from __future__ import annotations


def build_ask_prompt(question: str, excerpts: list[tuple[str, str]]) -> str:
    """Build the grounded-answer prompt.

    ``excerpts`` is a list of ``(citation_label, chunk_text)`` pairs.
    The model is told to answer only from the excerpts and to cite
    them; with no excerpts it must admit it does not know instead of
    hallucinating a regulation, a fee, or a deadline.
    """
    if not excerpts:
        return (
            "A student asked the question below, but no student-affairs "
            "documents have been uploaded yet, so there are no excerpts "
            "to answer from. Reply that you don't have this information "
            "in the uploaded documents and ask them to upload the "
            "student guide or regulations first. Do not invent any "
            f"rule, fee, or deadline.\n\nQuestion: {question}"
        )
    blocks = "\n\n".join(
        f"Excerpt {i} {label}:\n{text}"
        for i, (label, text) in enumerate(excerpts, start=1)
    )
    return (
        "Answer the student's question using ONLY the excerpts below "
        "from the university student guide / regulations. Cite every "
        "fact like [document name, page/section]. If the excerpts do "
        "not contain the answer, say so clearly instead of guessing. "
        "Answer in the same language as the question.\n\n"
        f"{blocks}\n\nQuestion: {question}"
    )
