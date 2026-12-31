import html
from datetime import datetime
from utils.analysis import generate_business_findings

# Soft neumorphic palette matching app.py: warm stone, deep green, terracotta.
# Literal colors (no CSS variables, no violet, no gradients) plus inline styles
# so both email clients and Gradio preview panes keep text crisp and readable.
REPORT_CSS = """
.report-wrapper {
    max-width: 820px;
    margin: 0 auto;
    padding: 26px;
    background: #e6e2d9;
    color: #1b2421;
    font-family: 'Public Sans', 'Segoe UI', Arial, sans-serif;
    line-height: 1.55;
    border: 1px solid #cbc5b9;
    border-radius: 18px;
}
.report-wrapper * {
    box-sizing: border-box;
}
.report-wrapper .report-header {
    background: #1e4d3b;
    color: #f9f7f2;
    padding: 22px 24px;
    border-radius: 14px;
    border-bottom: 4px solid #b34a34;
    margin-bottom: 22px;
}
.report-wrapper .report-title {
    font-size: 24px;
    font-weight: 700;
    color: #f9f7f2;
    margin: 0 0 6px;
}
.report-wrapper .report-subtitle {
    font-size: 13px;
    color: #ebe8e0;
    margin: 0;
}
.report-wrapper h2 {
    font-size: 17px;
    font-weight: 700;
    color: #1b2421;
    margin: 24px 0 12px;
    padding-bottom: 6px;
    border: none;
    border-bottom: 1.5px solid #cbc5b9;
}
.report-wrapper .metric-grid {
    display: flex;
    flex-wrap: wrap;
    gap: 14px;
}
.report-wrapper .metric-card {
    flex: 1 1 170px;
    margin: 2px;
    padding: 15px 16px;
    background: #e6e2d9;
    color: #1b2421;
    border: 1px solid #cbc5b9;
    border-radius: 14px;
    box-shadow: 5px 5px 11px #c4bfb4, -5px -5px 11px #fcfaf5;
}
.report-wrapper .metric-label {
    font-size: 12px;
    font-weight: 700;
    color: #3f4d48;
    margin-bottom: 5px;
}
.report-wrapper .metric-value {
    font-size: 19px;
    font-weight: 700;
    color: #1e4d3b;
}
.report-wrapper .note {
    font-size: 12px;
    color: #3f4d48;
    margin: 0 0 10px;
}
.report-wrapper .well {
    overflow-x: auto;
    padding: 8px 14px;
    background: #dedad0;
    border: 1px solid #cbc5b9;
    border-radius: 14px;
    box-shadow: inset 4px 4px 9px #c0bbb0, inset -4px -4px 9px #faf8f3;
}
.report-wrapper table {
    width: 100%;
    border-collapse: collapse;
    margin: 0;
    font-size: 14px;
    background: transparent;
    color: #1b2421;
}
.report-wrapper th,
.report-wrapper td {
    padding: 10px 8px;
    text-align: left;
    color: #1b2421;
    background: transparent;
    border: none;
    border-bottom: 1px solid #cbc5b9;
}
.report-wrapper th {
    color: #1e4d3b;
    font-weight: 700;
    border-bottom: 2px solid #1e4d3b;
}
.report-wrapper tbody tr:last-child td {
    border-bottom: none;
}
.report-wrapper .findings {
    margin-top: 26px;
    padding: 16px 20px;
    background: #e6e2d9;
    color: #1b2421;
    border: 1px solid #cbc5b9;
    border-left: 5px solid #b34a34;
    border-radius: 14px;
    box-shadow: 5px 5px 11px #c4bfb4, -5px -5px 11px #fcfaf5;
}
.report-wrapper .findings h2 {
    margin: 0 0 10px;
    padding: 0;
    border: none;
    color: #8c3523;
}
.report-wrapper .findings ul {
    margin: 0;
    padding-left: 20px;
}
.report-wrapper .findings li {
    margin-bottom: 6px;
    color: #1b2421;
}
.report-wrapper .report-footer {
    text-align: center;
    margin-top: 22px;
    padding-top: 12px;
    border-top: 1px solid #cbc5b9;
    font-size: 12px;
    color: #3f4d48;
}
"""


def _esc(value):
    return html.escape(str(value))


def _cards(*items):
    """Metric cards from (label, already-safe value) pairs."""
    cards = "".join(
        '<div class="metric-card" style="flex:1 1 170px;margin:2px;padding:15px 16px;background:#e6e2d9;color:#1b2421;border:1px solid #cbc5b9;border-radius:14px;">'
        f'<div class="metric-label" style="font-size:12px;font-weight:700;color:#3f4d48;margin-bottom:5px;">{label}</div>'
        f'<div class="metric-value" style="font-size:19px;font-weight:700;color:#1e4d3b;">{value}</div></div>'
        for label, value in items
    )
    return f'<div class="metric-grid" style="display:flex;flex-wrap:wrap;gap:14px;">{cards}</div>'


def _table(headers, rows, empty_message):
    head = "".join(
        f'<th style="padding:10px 8px;text-align:left;color:#1e4d3b;font-weight:700;border-bottom:2px solid #1e4d3b;">{h}</th>'
        for h in headers
    )
    body = rows or f'<tr><td colspan="{len(headers)}" style="padding:10px 8px;color:#1b2421;">{empty_message}</td></tr>'
    return (
        '<div class="well" style="overflow-x:auto;padding:8px 14px;background:#dedad0;border:1px solid #cbc5b9;border-radius:14px;">'
        f'<table style="width:100%;border-collapse:collapse;color:#1b2421;"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'
    )


def render_report(metrics, cpl, comparative, question="", context_chunks=None):
    """Generate an independent, fixed-format HTML marketing performance report per FR-08.

    Required sections:
    - Report Title: Atlas Marketing Performance Report
    - Reporting Period
    - Advertising Spend
    - Lead Generation
    - Conversions
    - Leading Campaign
    - Leading Channel by CPL
    - Business Findings
    """
    metrics = metrics or {}
    cpl = cpl or {}
    comparative = comparative or {}

    total_spend = metrics.get('total_spend_inr', 0)
    total_leads = metrics.get('total_leads', 0)
    total_conversions = metrics.get('total_conversions', 0)
    conversion_rate = metrics.get('conversion_rate', 0)
    leading_campaign = metrics.get('leading_campaign', 'N/A')
    leading_conversions = metrics.get('leading_campaign_conversions', 0)
    reporting_period = _esc(metrics.get('reporting_period', 'N/A'))
    campaign_count = metrics.get('campaign_count', 0)

    lowest_channel = cpl.get('lowest_cpl_channel', 'N/A')
    lowest_value = cpl.get('lowest_cpl_value')

    td_style = 'style="padding:10px 8px;text-align:left;color:#1b2421;border-bottom:1px solid #cbc5b9;"'
    cpl_rows = "".join(
        f"<tr><td {td_style}>{_esc(channel)}</td>"
        f"<td {td_style}>{f'₹{value:,.2f}' if value is not None else 'N/A (no leads)'}</td></tr>"
        for channel, value in cpl.get('cpl_by_channel', {}).items()
    )
    monthly_rows = "".join(
        f"<tr><td {td_style}>{_esc(month)}</td><td {td_style}>₹{spend:,.2f}</td></tr>"
        for month, spend in comparative.get('monthly_spend', {}).items()
    )
    channel_rows = "".join(
        f"<tr><td {td_style}>{_esc(row.get('channel', 'N/A'))}</td>"
        f"<td {td_style}>{int(row.get('leads', 0)):,}</td>"
        f"<td {td_style}>{int(row.get('conversions', 0)):,}</td>"
        f"<td {td_style}>₹{float(row.get('spend_inr', 0)):,.2f}</td>"
        f"<td {td_style}>{float(row.get('conversion_rate', 0)):.2f}%</td></tr>"
        for row in comparative.get('channel_performance', [])
    )

    findings = generate_business_findings(metrics, cpl, comparative)
    findings_html = "".join(
        f'<li style="margin-bottom:6px;color:#1b2421;">{_esc(f)}</li>'
        for f in findings or [
            "No campaign data uploaded yet. Upload a CSV or Excel file to generate findings."
        ]
    )

    campaign_display = _esc(leading_campaign)
    if leading_campaign != 'N/A' and leading_conversions:
        campaign_display += f" ({leading_conversions:,} conversions)"
    channel_display = _esc(lowest_channel)
    if lowest_channel != 'N/A' and lowest_value is not None:
        channel_display += f" (₹{lowest_value:,.2f})"

    generated_at = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    h2_style = 'style="font-size:17px;font-weight:700;color:#1b2421;margin:24px 0 12px;padding-bottom:6px;border:none;border-bottom:1.5px solid #cbc5b9;"'

    return f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8" />
    <title>Atlas Marketing Performance Report</title>
    <style>{REPORT_CSS}</style>
</head>
<body>
<div class="report-wrapper" style="max-width:820px;margin:0 auto;padding:26px;background:#e6e2d9;color:#1b2421;font-family:'Public Sans','Segoe UI',Arial,sans-serif;line-height:1.55;border:1px solid #cbc5b9;border-radius:18px;">
    <div class="report-header" style="background:#1e4d3b;color:#f9f7f2;padding:22px 24px;border-radius:14px;border-bottom:4px solid #b34a34;margin-bottom:22px;">
        <div class="report-title" style="font-size:24px;font-weight:700;color:#f9f7f2;margin:0 0 6px;">Atlas Marketing Performance Report</div>
        <div class="report-subtitle" style="font-size:13px;color:#ebe8e0;margin:0;">Northstar Systems, reporting period: {reporting_period}</div>
    </div>

    <h2 {h2_style}>Reporting Information</h2>
    {_cards(("Reporting Period", reporting_period), ("Campaigns Analyzed", campaign_count))}

    <h2 {h2_style}>Key Performance Metrics</h2>
    {_cards(
        ("Advertising Spend (INR)", f"₹{total_spend:,.2f}"),
        ("Lead Generation", f"{total_leads:,}"),
        ("Conversions", f"{total_conversions:,}"),
        ("Lead-to-Conversion Rate", f"{conversion_rate:.2f}%"),
    )}

    <h2 {h2_style}>Leading Campaign &amp; Channel</h2>
    {_cards(
        ("Leading Campaign (Conversions)", campaign_display),
        ("Leading Channel by CPL", channel_display),
    )}

    <h2 {h2_style}>Cost per Lead (CPL) by Channel</h2>
    <p class="note" style="font-size:12px;color:#3f4d48;margin:0 0 10px;">Calculated as total channel spend ÷ total channel leads.</p>
    {_table(["Channel", "CPL (INR)"], cpl_rows, "No CPL data available.")}

    <h2 {h2_style}>Monthly Advertising Spend</h2>
    {_table(["Month", "Spend (INR)"], monthly_rows, "No monthly data available.")}

    <h2 {h2_style}>Channel Conversion Performance</h2>
    {_table(["Channel", "Leads", "Conversions", "Spend (INR)", "Conv. Rate"], channel_rows,
            "No channel performance data available.")}

    <div class="findings" style="margin-top:26px;padding:16px 20px;background:#e6e2d9;color:#1b2421;border:1px solid #cbc5b9;border-left:5px solid #b34a34;border-radius:14px;">
        <h2 style="margin:0 0 10px;padding:0;border:none;color:#8c3523;font-size:17px;font-weight:700;">Business Findings</h2>
        <ul style="margin:0;padding-left:20px;color:#1b2421;">{findings_html}</ul>
    </div>

    <div class="report-footer" style="text-align:center;margin-top:22px;padding-top:12px;border-top:1px solid #cbc5b9;font-size:12px;color:#3f4d48;">Generated by Atlas Marketing Intelligence Assistant on {generated_at}</div>
</div>
</body>
</html>
"""
