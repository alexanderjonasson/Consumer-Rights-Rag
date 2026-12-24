import json

from eval.run import GOLDEN, LAWS, ROOT, QuestionResult, contains_evidence, normalize, summarize


def test_evidence_matches_across_line_breaks() -> None:
    chunk = "Risken för varan går över på konsumenten när varan \navlämnas."

    assert contains_evidence(chunk, ["går över på konsumenten när varan avlämnas"])
    assert not contains_evidence(chunk, ["något helt annat"])


def test_every_golden_evidence_exists_in_the_laws() -> None:
    rows = [json.loads(line) for line in GOLDEN.read_text(encoding="utf-8").splitlines()]
    laws = {name: normalize((ROOT / "data" / "laws" / name).read_text("utf-8")) for name in LAWS}

    assert len(rows) >= 25
    assert sum(not r["evidence"] for r in rows) >= 5
    for row in rows:
        for evidence in row["evidence"]:
            assert normalize(evidence) in laws[row["document"]], row["id"]


def row(**overrides: object) -> QuestionResult:
    values: dict[str, object] = {"id": "q", "answerable": True, "retrieved_ids": [], "hit": True}
    values.update(overrides)
    return QuestionResult(**values)  # type: ignore[arg-type]


def test_summarize_computes_each_metric_on_the_right_subset() -> None:
    rows = [
        row(hit=True, refused=False, citation_correct=True, grounded=True),
        row(hit=False, refused=True),
        row(answerable=False, hit=None, refused=True),
        row(answerable=False, hit=None, refused=False, grounded=False),
        row(hit=True, error="timeout"),
    ]

    summary = summarize(rows)

    assert summary["hit_at_k"] == 0.5  # the errored row is left out
    assert summary["false_refusal_rate_answerable"] == 0.5
    assert summary["refusal_rate_unanswerable"] == 0.5
    assert summary["citation_correctness"] == 1.0
    assert summary["groundedness"] == 0.5
    assert summary["errors"] == 1


def test_summarize_reports_answers_without_a_source_apart_from_refusals() -> None:
    rows = [
        row(hit=True, refused=False, unsourced=False, citation_correct=True, grounded=True),
        row(hit=True, refused=False, unsourced=True),
        row(answerable=False, hit=None, refused=True, unsourced=False),
        row(answerable=False, hit=None, refused=False, unsourced=True),
    ]

    summary = summarize(rows)

    assert summary["unsourced_rate"] == 0.5
    assert summary["false_refusal_rate_answerable"] == 0.0
    assert summary["refusal_rate_unanswerable"] == 0.5
    assert summary["citation_correctness"] == 1.0  # only answers the user would see


def test_summarize_retrieval_only_leaves_answer_metrics_empty() -> None:
    summary = summarize([row(hit=True), row(hit=False), row(answerable=False, hit=None)])

    assert summary["hit_at_k"] == 0.5
    assert summary["groundedness"] is None
    assert summary["refusal_rate_unanswerable"] is None
