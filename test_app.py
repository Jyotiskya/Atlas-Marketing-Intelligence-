import json
import os
import tempfile
from unittest.mock import MagicMock, patch

import pandas as pd
import pytest

from backend import generate_report, process, send_report
from utils.analysis import compute_cpl, compute_metrics, generate_comparative_analysis
from utils.ingestion import load_strategy_documents
from utils.rag import NO_INFO_MESSAGE, retrieve_context
from utils.validation import validate_csv

SAMPLE_CSV = os.path.join("sample_data", "marketing_campaigns.csv")
SAMPLE_PDF = os.path.join("sample_data", "marketing_strategy.pdf")


def test_core_marketing_metrics():
    df = validate_csv(SAMPLE_CSV)
    metrics = compute_metrics(df)

    assert metrics["record_count"] == 78
    assert metrics["total_spend_inr"] == round(float(df["spend_inr"].sum()), 2)
    assert metrics["total_leads"] == int(df["leads"].sum())
    assert metrics["total_conversions"] == int(df["conversions"].sum())
    assert metrics["reporting_period"] == "2026-08-03 to 2026-10-26"
    assert metrics["campaign_count"] == 6

    expected_leading = df.groupby("campaign")["conversions"].sum().idxmax()
    assert metrics["leading_campaign"] == expected_leading


def test_cpl_uses_aggregated_spend_over_leads():
    df = validate_csv(SAMPLE_CSV)
    cpl = compute_cpl(df)

    for ch, val in cpl["cpl_by_channel"].items():
        ch_df = df[df["channel"] == ch]
        expected = round(float(ch_df["spend_inr"].sum() / ch_df["leads"].sum()), 2)
        assert val == expected

    # Lowest CPL channel should be Email
    assert cpl["lowest_cpl_channel"] == "Email"


def test_cpl_handles_zero_leads_without_misleading_zero():
    df = pd.DataFrame([
        {"record_id": "1", "week_start": "2026-08-03", "campaign": "A", "channel": "ZeroCh", "spend_inr": 1000, "leads": 0, "conversions": 0},
        {"record_id": "2", "week_start": "2026-08-03", "campaign": "B", "channel": "ValidCh", "spend_inr": 500, "leads": 5, "conversions": 1},
    ])
    cpl = compute_cpl(df)
    assert cpl["cpl_by_channel"]["ZeroCh"] is None
    assert cpl["cpl_by_channel"]["ValidCh"] == 100.0
    assert cpl["lowest_cpl_channel"] == "ValidCh"
    assert cpl["lowest_cpl_value"] == 100.0


def test_comparative_analysis_monthly_and_channel():
    df = validate_csv(SAMPLE_CSV)
    comp = generate_comparative_analysis(df)

    assert list(comp["monthly_spend"].keys()) == ["2026-08", "2026-09", "2026-10"]
    assert len(comp["channel_performance"]) == 4
    # Sorted descending by conversions
    convs = [row["conversions"] for row in comp["channel_performance"]]
    assert convs == sorted(convs, reverse=True)


def test_rag_channel_guideline_and_benchmark_retrieval():
    chunks = load_strategy_documents(SAMPLE_PDF)
    assert len(chunks) > 0

    passages = retrieve_context(chunks, "What is the internal CPL benchmark for Search Ads?")
    assert any("450" in p and "Search Ads" in p for p in passages)

    report_html, answer, _, _, _ = process(
        SAMPLE_CSV, None, SAMPLE_PDF, "What is the internal CPL benchmark for Search Ads?"
    )
    assert "450" in answer
    assert "Atlas Marketing Performance Report" in report_html


def test_rag_campaign_review_guidance():
    _, answer, _, _, _ = process(
        SAMPLE_CSV,
        None,
        SAMPLE_PDF,
        "What should the marketing team investigate when a campaign exceeds its CPL benchmark for two weeks?",
    )
    assert "two consecutive" in answer.lower() or "landing-page" in answer.lower() or "targeting" in answer.lower()


def test_unknown_document_question_returns_cannot_verify():
    _, answer, _, _, _ = process(
        SAMPLE_CSV,
        None,
        SAMPLE_PDF,
        "What is the exact future revenue forecast for next month?",
    )
    assert NO_INFO_MESSAGE in answer

    _, clv_answer, _, _, _ = process(
        SAMPLE_CSV,
        None,
        SAMPLE_PDF,
        "What is the customer lifetime value?",
    )
    assert NO_INFO_MESSAGE in clv_answer


def test_data_questions_routing_and_filters():
    # Filtered channel question (placeholder example in app.py)
    _, ans_search, _, _, _ = process(SAMPLE_CSV, None, SAMPLE_PDF, "What is the total spend for Search Ads channel?")
    assert "Search Ads" in ans_search
    assert "₹" in ans_search

    # Channel comparison
    _, ans_cmp, _, _, _ = process(
        SAMPLE_CSV, None, SAMPLE_PDF, "Compare total conversions for Search Ads and Social Media."
    )
    assert "Search Ads" in ans_cmp and "Social Media" in ans_cmp

    # Lowest CPL
    _, ans_cpl, _, _, _ = process(SAMPLE_CSV, None, SAMPLE_PDF, "Which channel has the lowest cost per lead?")
    assert "Email" in ans_cpl

    # Monthly spend
    _, ans_month, _, _, _ = process(
        SAMPLE_CSV, None, SAMPLE_PDF, "Compare total marketing spend for August, September and October."
    )
    assert "2026-08" in ans_month and "2026-09" in ans_month and "2026-10" in ans_month


def test_txt_strategy_document_supported():
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as tmp:
        tmp.write("Email channel guideline: focus on opted-in contacts with upgrade offers.")
        tmp_path = tmp.name
    try:
        chunks = load_strategy_documents(tmp_path)
        assert len(chunks) == 1
        assert "opted-in" in chunks[0]
    finally:
        os.remove(tmp_path)


def test_missing_or_invalid_data_validation():
    with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, encoding="utf-8") as tmp:
        tmp.write("record_id,week_start,spend_inr\n1,2026-08-03,100\n")
        bad_path = tmp.name
    try:
        report_html, answer, metrics, cpl, comp = process(bad_path, None, None, "What is total spend?")
        assert report_html == ""
        assert answer.startswith("Error:")
        assert metrics == {}
    finally:
        os.remove(bad_path)


def test_standalone_report_generation():
    html, status, metrics, cpl, comp = generate_report(SAMPLE_CSV, None)
    assert "Atlas Marketing Performance Report" in html
    assert "2026-08-03 to 2026-10-26" in html
    assert "Business Findings" in html
    assert "successfully" in status.lower()


def test_email_validation_and_empty_report():
    assert "❌" in send_report("not-an-email", "<html>Report</html>")
    assert "❌" in send_report("", "<html>Report</html>")
    assert "❌" in send_report("manager@example.com", "")


def test_valid_email_sends_expected_webhook_payload():
    mock_resp = MagicMock()
    mock_resp.getcode.return_value = 200
    mock_resp.read.return_value = b'{"status": "ok", "message": "Email dispatched"}'
    mock_resp.__enter__.return_value = mock_resp

    with patch.dict(os.environ, {"N8N_WEBHOOK_URL": "http://localhost:5678/webhook/send-report"}):
        with patch("utils.n8n.webhook.urllib.request.urlopen", return_value=mock_resp) as mock_urlopen:
            result = send_report("manager@northstar.test", "<html><body>Atlas Report</body></html>")
            assert result.startswith("✅")
            sent_req = mock_urlopen.call_args[0][0]
            payload = json.loads(sent_req.data.decode("utf-8"))
            assert payload["recipient"] == "manager@northstar.test"
            assert payload["report_title"] == "Atlas Marketing Performance Report"
            assert "<html>" in payload["html_report"]


def test_app_builds_without_error():
    import app
    demo = app.main()
    assert demo is not None
