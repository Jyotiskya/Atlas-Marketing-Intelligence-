import re
import pandas as pd
from utils.validation import validate_csv, validate_excel
from utils.ingestion import load_strategy_documents
from utils.rag import answer_document_question, NO_INFO_MESSAGE
from utils.analysis import compute_metrics, compute_cpl, generate_comparative_analysis
from utils.report import render_report
from utils.n8n import webhook


def extract_file_path(file_obj):
    """Extract file path from Gradio file object (handles various formats)."""
    if file_obj is None:
        return None
    if isinstance(file_obj, dict):
        return file_obj.get('path') or file_obj.get('name')
    if hasattr(file_obj, 'path'):
        return file_obj.path
    if isinstance(file_obj, str):
        return file_obj
    return None


# Strategy / document-grounded routing pattern (evaluated BEFORE numeric keywords)
DOC_PATTERN = re.compile(
    r"\b(benchmarks?|guidelines?|guidance|strategy|policy|policies|objectives?|goals?|"
    r"audience|review|procedures?|descriptions?|document|recommend\w*|investigate|"
    r"promotes?|primarily|define|definition|rules?|catalogue|exceeds?|threshold|"
    r"future|forecasts?|next month|lifetime value|clv|ltv|profitability|"
    r"individual lead\w*|lead identit\w*|does not provide)\b",
    re.IGNORECASE,
)

# Explicit numeric / data calculation routing pattern
DATA_PATTERN = re.compile(
    r"\b(spend|spent|spending|expenditure|cost per lead|cpl|leads?|conversions?|"
    r"conversion rate|impressions?|clicks?|attributed revenue|revenue|roas|"
    r"highest|lowest|cheapest|most|top|leading|total|sum|compare|monthly|month|months|"
    r"august|september|october|period|date range|how many|how much)\b",
    re.IGNORECASE,
)

MONTH_MAP = {
    "january": 1, "february": 2, "march": 3, "april": 4,
    "may": 5, "june": 6, "july": 7, "august": 8,
    "september": 9, "october": 10, "november": 11, "december": 12,
}


def _has(text, pattern):
    return bool(re.search(pattern, text, re.IGNORECASE))


def load_and_validate_data(csv_path, excel_path):
    """Load and validate campaign data from CSV or Excel (not both)."""
    if csv_path and excel_path:
        raise ValueError("Upload either a CSV or an Excel file, not both.")
    if csv_path:
        return validate_csv(csv_path)
    if excel_path:
        return validate_excel(excel_path)
    return pd.DataFrame()


def load_strategy_context(doc_path):
    """Load and chunk strategy document (PDF/TXT) if provided."""
    if not doc_path:
        return []
    return load_strategy_documents(doc_path)


def is_strategy_question(question):
    """Determine if a question should be answered from the strategy document (RAG)."""
    if not question:
        return False
    return bool(DOC_PATTERN.search(question))


def is_numeric_question(question):
    """Determine if a question is about campaign performance data (pandas)."""
    if not question:
        return False
    return bool(DATA_PATTERN.search(question))


def _find_mentioned_values(q_lower, series):
    """Find dataset dimension values explicitly mentioned in the question."""
    matches = []
    for val in series.dropna().unique():
        val_str = str(val)
        if val_str.lower() in q_lower:
            matches.append(val_str)
    return matches


def answer_data(question, df, metrics, cpl, comparative):
    """Answer numeric campaign questions using pandas-computed values."""
    if df is None or df.empty:
        return None

    q = question.lower()
    work_df = df.copy()
    work_df['week_start'] = pd.to_datetime(work_df['week_start'])

    # Identify any explicit filters mentioned in the question
    mentioned_channels = _find_mentioned_values(q, work_df['channel']) if 'channel' in work_df.columns else []
    mentioned_regions = _find_mentioned_values(q, work_df['region']) if 'region' in work_df.columns else []
    mentioned_months = [m for m in MONTH_MAP if re.search(rf"\b{m}\b", q)]

    # 1. CPL questions (always aggregated spend / aggregated leads)
    if _has(q, r"\b(cpl|cost per lead)\b"):
        cpl_by_channel = cpl.get("cpl_by_channel", {})
        channel_totals = cpl.get("channel_totals", {})
        if not cpl_by_channel:
            return "CPL data not available."

        if mentioned_channels:
            lines = []
            for ch in mentioned_channels:
                val = cpl_by_channel.get(ch)
                totals = channel_totals.get(ch, {})
                if val is None:
                    lines.append(f"{ch}: N/A (no leads recorded)")
                else:
                    lines.append(
                        f"{ch}: ₹{val:,.2f} (₹{totals.get('spend_inr', 0):,.2f} ÷ {totals.get('leads', 0):,} leads)"
                    )
            return "Aggregated CPL — " + "; ".join(lines)

        table = ", ".join(
            f"{ch}: ₹{val:,.2f}" if val is not None else f"{ch}: N/A (no leads)"
            for ch, val in cpl_by_channel.items()
        )
        lowest_ch = cpl.get("lowest_cpl_channel", "N/A")
        lowest_val = cpl.get("lowest_cpl_value")
        if _has(q, r"\b(lowest|cheapest|best|most efficient|cost-efficient)\b"):
            if lowest_ch == "N/A" or lowest_val is None:
                return f"No valid CPL could be computed because no channel has positive leads. All: {table}"
            totals = channel_totals.get(lowest_ch, {})
            calc = (
                f" (₹{totals.get('spend_inr', 0):,.2f} ÷ {totals.get('leads', 0):,} leads)"
                if totals else ""
            )
            return (
                f"Lowest CPL channel: {lowest_ch} at ₹{lowest_val:,.2f}{calc}. "
                f"All channels (total spend ÷ total leads): {table}."
            )
        return f"CPL by channel (total spend ÷ total leads): {table}."

    # 2. Monthly spend comparison
    if _has(q, r"\b(month|monthly|months)\b") or len(mentioned_months) >= 2:
        if _has(q, r"\b(spend|spent|spending|expenditure)\b"):
            monthly = comparative.get("monthly_spend", {})
            if not monthly:
                return "Monthly spend data not available."
            return "Monthly advertising spend: " + ", ".join(f"{m}: ₹{v:,.2f}" for m, v in monthly.items()) + "."

    # 3. Highest-conversion campaign
    if _has(q, r"\bconversions?\b") and _has(q, r"\bcampaign\b") and _has(q, r"\b(highest|most|top|leading|best)\b"):
        leading = metrics.get("leading_campaign", "N/A")
        leading_conv = metrics.get("leading_campaign_conversions", 0)
        return f"Highest-conversion campaign: {leading} with {leading_conv:,} total conversions."

    # 4. Channel-level conversion comparison (including specific channels like "Search Ads and Social Media")
    if _has(q, r"\bconversions?\b") and (_has(q, r"\bchannel\b") or len(mentioned_channels) >= 2):
        grouped = work_df.groupby("channel")["conversions"].sum().sort_values(ascending=False)
        if mentioned_channels:
            grouped = grouped[grouped.index.isin(mentioned_channels)]
        return "Conversions by channel: " + ", ".join(f"{ch}: {int(v):,}" for ch, v in grouped.items()) + "."

    # 5. Filtered queries (single channel, region, or month)
    if mentioned_channels or mentioned_regions or mentioned_months:
        filtered = work_df
        scope_parts = []
        if mentioned_channels:
            filtered = filtered[filtered["channel"].isin(mentioned_channels)]
            scope_parts.append("channel=" + "/".join(mentioned_channels))
        if mentioned_regions:
            filtered = filtered[filtered["region"].isin(mentioned_regions)]
            scope_parts.append("region=" + "/".join(mentioned_regions))
        if mentioned_months:
            month_nums = [MONTH_MAP[m] for m in mentioned_months]
            filtered = filtered[filtered["week_start"].dt.month.isin(month_nums)]
            scope_parts.append("month=" + "/".join(m.title() for m in mentioned_months))

        scope = ", ".join(scope_parts)
        if filtered.empty:
            return f"No records found for {scope}."

        parts = []
        if _has(q, r"\b(spend|spent|spending|expenditure)\b"):
            parts.append(f"total spend: ₹{float(filtered['spend_inr'].sum()):,.2f}")
        if _has(q, r"\bleads?\b"):
            parts.append(f"total leads: {int(filtered['leads'].sum()):,}")
        if _has(q, r"\bconversions?\b"):
            parts.append(f"total conversions: {int(filtered['conversions'].sum()):,}")
        if _has(q, r"\bclicks?\b") and "clicks" in filtered.columns:
            parts.append(f"total clicks: {int(filtered['clicks'].sum()):,}")
        if _has(q, r"\bimpressions?\b") and "impressions" in filtered.columns:
            parts.append(f"total impressions: {int(filtered['impressions'].sum()):,}")
        if _has(q, r"\brevenue\b") and "attributed_revenue_inr" in filtered.columns:
            parts.append(f"attributed revenue (estimate, not profit): ₹{float(filtered['attributed_revenue_inr'].sum()):,.2f}")

        if not parts:
            parts = [
                f"total spend: ₹{float(filtered['spend_inr'].sum()):,.2f}",
                f"total leads: {int(filtered['leads'].sum()):,}",
                f"total conversions: {int(filtered['conversions'].sum()):,}",
            ]
        return f"For {scope} — " + ", ".join(parts) + "."

    # 6. Overall totals & summary metrics
    parts = []
    if _has(q, r"\b(spend|spent|spending|expenditure)\b"):
        parts.append(f"Total advertising spend: ₹{metrics.get('total_spend_inr', 0):,.2f}")
    if _has(q, r"\bleads?\b"):
        parts.append(f"Total leads: {metrics.get('total_leads', 0):,}")
    if _has(q, r"\bconversions?\b") and not _has(q, r"\bconversion rate\b"):
        parts.append(f"Total conversions: {metrics.get('total_conversions', 0):,}")
    if _has(q, r"\bconversion rate\b"):
        parts.append(f"Lead-to-conversion rate: {metrics.get('conversion_rate', 0):.2f}%")
    if _has(q, r"\broas\b") and metrics.get("roas") is not None:
        parts.append(f"ROAS (attributed revenue ÷ spend): {metrics.get('roas'):.2f}x")
    if _has(q, r"\brevenue\b") and "total_attributed_revenue_inr" in metrics:
        parts.append(f"Total attributed revenue (estimate, not profit): ₹{metrics.get('total_attributed_revenue_inr', 0):,.2f}")
    if _has(q, r"\b(period|date range)\b"):
        parts.append(f"Reporting period: {metrics.get('reporting_period', 'N/A')}")

    return ". ".join(parts) + "." if parts else None


def route_question(question, df, context_chunks, metrics, cpl, comparative):
    """Route a question to RAG (strategy document) or pandas (campaign data)."""
    if not question or not question.strip():
        return "Please enter a question."

    # 1. Check strategy/document questions FIRST so questions like
    #    "What is the CPL benchmark for Search Ads?" or
    #    "What is the future revenue forecast?" go to RAG, not pandas totals.
    if is_strategy_question(question):
        return answer_document_question(question, context_chunks)

    # 2. Check numeric/data questions -> pandas calculations
    if is_numeric_question(question):
        if df is None or df.empty:
            return "Please upload campaign data (CSV or Excel) to answer performance metric questions."
        answer = answer_data(question, df, metrics, cpl, comparative)
        if answer:
            return answer
        return (
            f"Overall campaign summary — Total spend: ₹{metrics.get('total_spend_inr', 0):,.2f}, "
            f"Leads: {metrics.get('total_leads', 0):,}, "
            f"Conversions: {metrics.get('total_conversions', 0):,}, "
            f"Conversion rate: {metrics.get('conversion_rate', 0):.2f}%, "
            f"Leading campaign: {metrics.get('leading_campaign', 'N/A')}."
        )

    # 3. Ambiguous / general questions: try RAG if a document is uploaded
    if context_chunks:
        rag_answer = answer_document_question(question, context_chunks)
        if rag_answer != NO_INFO_MESSAGE:
            return rag_answer
        return NO_INFO_MESSAGE

    if df is not None and not df.empty:
        return (
            f"Could not match a specific question type. Overall summary — "
            f"Total spend: ₹{metrics.get('total_spend_inr', 0):,.2f}, "
            f"Leads: {metrics.get('total_leads', 0):,}, "
            f"Conversions: {metrics.get('total_conversions', 0):,}."
        )

    return "Please upload campaign data (CSV/Excel) or a strategy document (PDF/TXT) to ask questions."


def process(csv_file, excel_file, doc_file, question):
    """Main processing pipeline.

    Routes questions:
    - Campaign strategy/guideline/benchmark questions -> RAG (FAISS/TF-IDF + optional DeepSeek)
    - Marketing data/numerical questions -> pandas-based structured data analysis

    Returns:
        (report_html, answer, metrics, cpl, comparative)
    """
    try:
        csv_path = extract_file_path(csv_file)
        excel_path = extract_file_path(excel_file)
        doc_path = extract_file_path(doc_file)

        df = load_and_validate_data(csv_path, excel_path)
        context_chunks = load_strategy_context(doc_path)

        metrics = compute_metrics(df) if not df.empty else {}
        cpl = compute_cpl(df) if not df.empty else {}
        comparative = generate_comparative_analysis(df) if not df.empty else {}

        # Always generate the independent fixed-format report when campaign data is valid (FR-08)
        report_html = render_report(metrics, cpl, comparative, "", context_chunks) if not df.empty else ""

        if not question or not question.strip():
            msg = (
                "Report generated from uploaded campaign data. Enter a question to ask about metrics or strategy."
                if not df.empty
                else "Please upload campaign data or a strategy document and enter a question."
            )
            return report_html, msg, metrics, cpl, comparative

        answer = route_question(question, df, context_chunks, metrics, cpl, comparative)
        return report_html, answer, metrics, cpl, comparative

    except Exception as e:
        return "", f"Error: {e}", {}, {}, {}


def generate_report(csv_file, excel_file):
    """Generate a standalone fixed-format HTML report directly from campaign data (FR-08)."""
    try:
        csv_path = extract_file_path(csv_file)
        excel_path = extract_file_path(excel_file)
        df = load_and_validate_data(csv_path, excel_path)
        if df.empty:
            return "", "Please upload a campaign CSV or Excel file first.", {}, {}, {}
        metrics = compute_metrics(df)
        cpl = compute_cpl(df)
        comparative = generate_comparative_analysis(df)
        html = render_report(metrics, cpl, comparative, "", [])
        return html, "Report generated successfully.", metrics, cpl, comparative
    except Exception as e:
        return "", f"Error: {e}", {}, {}, {}


def send_report(recipient_email, report_html):
    """Send the generated HTML report via n8n webhook (FR-09)."""
    return webhook.send_report_email(recipient_email, report_html)
