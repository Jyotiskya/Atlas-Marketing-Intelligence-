import gradio as gr
from backend import extract_file_path, generate_report, process, send_report

CUSTOM_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Public+Sans:wght@400;500;600;700&display=swap');

:root,
gradio-app,
.gradio-container {
    color-scheme: light !important;

    /* Force Gradio light & dark variables onto warm stone palette */
    --body-background-fill: #e6e2d9 !important;
    --body-background-fill-dark: #e6e2d9 !important;
    --body-text-color: #1b2421 !important;
    --body-text-color-dark: #1b2421 !important;
    --body-text-color-subdued: #3f4d48 !important;
    --body-text-color-subdued-dark: #3f4d48 !important;
    --background-fill-primary: #e6e2d9 !important;
    --background-fill-primary-dark: #e6e2d9 !important;
    --background-fill-secondary: #dedad0 !important;
    --background-fill-secondary-dark: #dedad0 !important;
    --block-background-fill: transparent !important;
    --block-background-fill-dark: transparent !important;
    --block-label-background-fill: transparent !important;
    --block-label-text-color: #1b2421 !important;
    --block-label-text-color-dark: #1b2421 !important;
    --block-title-text-color: #1b2421 !important;
    --block-title-text-color-dark: #1b2421 !important;
    --block-info-text-color: #3f4d48 !important;
    --block-info-text-color-dark: #3f4d48 !important;
    --input-background-fill: #e0dcd2 !important;
    --input-background-fill-dark: #e0dcd2 !important;
    --input-background-fill-focus: #ebe8e0 !important;
    --input-text-color: #1b2421 !important;
    --input-placeholder-color: #54615c !important;
    --input-border-color: #c8c2b6 !important;
    --border-color-primary: #c8c2b6 !important;
    --border-color-primary-dark: #c8c2b6 !important;
    --border-color-accent: #1e4d3b !important;
    --button-primary-background-fill: #1e4d3b !important;
    --button-primary-text-color: #f9f7f2 !important;
    --button-secondary-background-fill: #e6e2d9 !important;
    --button-secondary-text-color: #1b2421 !important;
    --color-accent: #1e4d3b !important;
    --table-text-color: #1b2421 !important;
    --table-even-background-fill: #dfdacf !important;
    --table-odd-background-fill: #e6e2d9 !important;
    --code-background-fill: #dedad0 !important;
    --prose-text-color: #1b2421 !important;

    /* Design tokens (no violet, no gradients) */
    --stone: #e6e2d9;
    --stone-well: #dedad0;
    --stone-soft: #edeae2;
    --stone-border: #cbc5b9;
    --shadow-dark: #c4bfb4;
    --shadow-light: #fcfaf5;
    --ink: #1b2421;
    --ink-muted: #3f4d48;
    --green: #1e4d3b;
    --green-hover: #163b2d;
    --terracotta: #b34a34;
    --terracotta-hover: #963c29;
    --terracotta-text: #8c3523;
    --on-accent: #f9f7f2;

    --neu-raised: 7px 7px 15px var(--shadow-dark), -7px -7px 15px var(--shadow-light);
    --neu-raised-sm: 4px 4px 9px var(--shadow-dark), -4px -4px 9px var(--shadow-light);
    --neu-inset: inset 4px 4px 9px #c0bbb0, inset -4px -4px 9px #faf8f3;
    --radius-lg: 18px;
    --radius-md: 12px;
    --radius-sm: 10px;
}

html,
body,
gradio-app,
.gradio-container {
    background: var(--stone) !important;
    color: var(--ink) !important;
    font-family: 'Public Sans', 'Segoe UI', system-ui, -apple-system, sans-serif !important;
    line-height: 1.55;
}

.gradio-container {
    max-width: 1080px !important;
    margin: 0 auto !important;
    padding: 30px 22px 48px !important;
}

footer {
    display: none !important;
}

/* Raised hero surface */
.hero-shell {
    background: var(--stone) !important;
    border: 1px solid var(--stone-border);
    border-radius: var(--radius-lg);
    box-shadow: var(--neu-raised);
    padding: 30px 32px;
    margin-bottom: 24px;
    border-left: 6px solid var(--green);
}

.hero-kicker {
    margin: 0 0 6px;
    font-size: 0.88rem;
    font-weight: 700;
    color: var(--terracotta-text) !important;
    -webkit-text-fill-color: var(--terracotta-text) !important;
}

.hero-title {
    margin: 0 0 10px;
    font-size: clamp(1.75rem, 3.6vw, 2.4rem);
    font-weight: 700;
    line-height: 1.18;
    letter-spacing: -0.02em;
    color: var(--green) !important;
    -webkit-text-fill-color: var(--green) !important;
}

.hero-subtitle {
    margin: 0;
    max-width: 66ch;
    font-size: 0.98rem;
    color: var(--ink-muted) !important;
    -webkit-text-fill-color: var(--ink-muted) !important;
}

/* Raised neumorphic section panels */
.neu-panel {
    background: var(--stone) !important;
    color: var(--ink) !important;
    border: 1px solid var(--stone-border) !important;
    border-radius: var(--radius-lg) !important;
    box-shadow: var(--neu-raised) !important;
    padding: 22px 24px !important;
    margin-bottom: 22px !important;
}

.section-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 10px;
    padding-bottom: 12px;
    margin-bottom: 16px;
    border-bottom: 1px solid var(--stone-border);
    background: transparent !important;
}

.section-head-left {
    display: flex;
    align-items: center;
    gap: 12px;
}

.step-mark {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 30px;
    height: 30px;
    border-radius: var(--radius-sm);
    font-size: 0.88rem;
    font-weight: 700;
    color: var(--on-accent) !important;
    -webkit-text-fill-color: var(--on-accent) !important;
    box-shadow: var(--neu-raised-sm);
    flex-shrink: 0;
}

.mark-green { background: var(--green) !important; }
.mark-terracotta { background: var(--terracotta) !important; }

.section-title {
    margin: 0;
    font-size: 1.12rem;
    font-weight: 700;
    color: var(--ink) !important;
    -webkit-text-fill-color: var(--ink) !important;
}

.section-hint {
    font-size: 0.85rem;
    font-weight: 500;
    color: var(--ink-muted) !important;
    -webkit-text-fill-color: var(--ink-muted) !important;
}

/* Flatten inner Gradio wrappers so no stark white boxes leak through */
.neu-panel .block,
.neu-panel .form,
.neu-panel .gr-box,
.neu-panel .gr-panel,
.neu-panel .container,
.neu-panel .wrap {
    background: transparent !important;
    color: var(--ink) !important;
    border-color: var(--stone-border) !important;
    box-shadow: none !important;
}

.neu-panel label,
.neu-panel label span,
.neu-panel .label-wrap span,
.neu-panel span[data-testid="block-info"],
.neu-panel .prose,
.neu-panel .prose p,
.neu-panel .prose li,
.neu-panel .prose strong {
    color: var(--ink) !important;
    -webkit-text-fill-color: var(--ink) !important;
    font-weight: 600 !important;
    font-size: 0.86rem !important;
}

.neu-panel .prose p,
.neu-panel .prose li {
    font-weight: 400 !important;
}

/* Recessed upload dropzones */
.neu-panel .file-container,
.neu-panel [data-testid="file"],
.neu-panel .upload-container,
.neu-panel .upload-button {
    background: var(--stone-well) !important;
    color: var(--ink) !important;
    border: 1.5px dashed #a9a295 !important;
    border-radius: var(--radius-md) !important;
    box-shadow: var(--neu-inset) !important;
    transition: border-color 0.15s ease, background-color 0.15s ease !important;
}

.neu-panel .file-container:hover,
.neu-panel [data-testid="file"]:hover,
.neu-panel .upload-container:hover {
    border-color: var(--green) !important;
    background: #dcd7cc !important;
}

.neu-panel [data-testid="file"] *,
.neu-panel .file-preview *,
.neu-panel .upload-container *,
.neu-panel .file-table *,
.neu-panel .file-table td,
.neu-panel .file-table th {
    color: var(--ink) !important;
    -webkit-text-fill-color: var(--ink) !important;
}

.neu-panel [data-testid="file"] svg {
    color: var(--green) !important;
    stroke: var(--green) !important;
}

/* Recessed inputs and textareas */
.neu-panel textarea,
.neu-panel input[type="text"],
.neu-panel input[type="email"] {
    background: var(--stone-well) !important;
    color: var(--ink) !important;
    -webkit-text-fill-color: var(--ink) !important;
    border: 1px solid var(--stone-border) !important;
    border-radius: var(--radius-md) !important;
    box-shadow: var(--neu-inset) !important;
    padding: 12px 14px !important;
    font-size: 0.95rem !important;
    transition: border-color 0.15s ease, background-color 0.15s ease !important;
}

.neu-panel textarea::placeholder,
.neu-panel input::placeholder {
    color: #525f5a !important;
    -webkit-text-fill-color: #525f5a !important;
    opacity: 1 !important;
}

.neu-panel textarea:focus,
.neu-panel input:focus {
    outline: none !important;
    background: var(--stone-soft) !important;
    border-color: var(--green) !important;
}

.answer-well textarea {
    border-left: 4px solid var(--green) !important;
    line-height: 1.65 !important;
    background: #e1dfd6 !important;
}

/* Tactile buttons */
.btn-green,
.btn-green span {
    background: var(--green) !important;
    color: var(--on-accent) !important;
    -webkit-text-fill-color: var(--on-accent) !important;
}

.btn-green {
    border: 1px solid #163b2d !important;
    border-radius: var(--radius-md) !important;
    box-shadow: var(--neu-raised-sm) !important;
    font-weight: 600 !important;
    font-size: 0.94rem !important;
    padding: 11px 22px !important;
    cursor: pointer !important;
    transition: background-color 0.15s ease, box-shadow 0.12s ease !important;
}

.btn-green:hover,
.btn-green:hover span {
    background: var(--green-hover) !important;
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
}

.btn-green:active {
    box-shadow: var(--neu-inset) !important;
}

.btn-stone,
.btn-stone span {
    background: var(--stone) !important;
    color: var(--green) !important;
    -webkit-text-fill-color: var(--green) !important;
}

.btn-stone {
    border: 1px solid var(--stone-border) !important;
    border-radius: var(--radius-md) !important;
    box-shadow: var(--neu-raised-sm) !important;
    font-weight: 600 !important;
    font-size: 0.94rem !important;
    padding: 11px 22px !important;
    cursor: pointer !important;
    transition: background-color 0.15s ease, box-shadow 0.12s ease !important;
}

.btn-stone:hover,
.btn-stone:hover span {
    background: var(--stone-soft) !important;
    color: var(--green-hover) !important;
    -webkit-text-fill-color: var(--green-hover) !important;
}

.btn-stone:active {
    box-shadow: var(--neu-inset) !important;
}

.btn-terracotta,
.btn-terracotta span {
    background: var(--terracotta) !important;
    color: var(--on-accent) !important;
    -webkit-text-fill-color: var(--on-accent) !important;
}

.btn-terracotta {
    border: 1px solid #8c3523 !important;
    border-radius: var(--radius-md) !important;
    box-shadow: var(--neu-raised-sm) !important;
    font-weight: 600 !important;
    font-size: 0.94rem !important;
    padding: 11px 22px !important;
    cursor: pointer !important;
    transition: background-color 0.15s ease, box-shadow 0.12s ease !important;
}

.btn-terracotta:hover,
.btn-terracotta:hover span {
    background: var(--terracotta-hover) !important;
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
}

.btn-terracotta:active {
    box-shadow: var(--neu-inset) !important;
}

/* Raised quick-example chips */
.chip-btn,
.chip-btn span {
    background: var(--stone) !important;
    color: var(--ink) !important;
    -webkit-text-fill-color: var(--ink) !important;
}

.chip-btn {
    border: 1px solid var(--stone-border) !important;
    border-radius: var(--radius-sm) !important;
    box-shadow: var(--neu-raised-sm) !important;
    font-size: 0.82rem !important;
    font-weight: 600 !important;
    padding: 7px 12px !important;
    transition: background-color 0.15s ease, border-color 0.15s ease !important;
}

.chip-btn:hover,
.chip-btn:hover span {
    background: var(--stone-soft) !important;
    border-color: var(--terracotta) !important;
    color: var(--terracotta-text) !important;
    -webkit-text-fill-color: var(--terracotta-text) !important;
}

.prompt-caption {
    margin: 8px 0 4px;
    font-size: 0.82rem;
    font-weight: 600;
    color: var(--ink-muted) !important;
    -webkit-text-fill-color: var(--ink-muted) !important;
}

/* Tabs */
.neu-panel .tab-nav,
.neu-panel .tab-wrapper,
.neu-panel [role="tablist"] {
    border-bottom: 1.5px solid var(--stone-border) !important;
    margin-bottom: 16px !important;
    gap: 8px !important;
    background: transparent !important;
}

.neu-panel .tab-nav button,
.neu-panel .tab-wrapper button,
.neu-panel button[role="tab"] {
    background: var(--stone-well) !important;
    color: var(--ink) !important;
    -webkit-text-fill-color: var(--ink) !important;
    border: 1px solid var(--stone-border) !important;
    border-bottom: 3px solid transparent !important;
    border-radius: 10px 10px 0 0 !important;
    padding: 10px 18px !important;
    font-weight: 600 !important;
    font-size: 0.9rem !important;
    opacity: 1 !important;
    box-shadow: none !important;
    transition: background-color 0.15s ease, color 0.15s ease !important;
}

.neu-panel .tab-nav button:hover,
.neu-panel button[role="tab"]:hover {
    background: var(--stone-soft) !important;
    color: var(--green) !important;
    -webkit-text-fill-color: var(--green) !important;
}

.neu-panel .tab-nav button.selected,
.neu-panel button[role="tab"][aria-selected="true"] {
    background: var(--stone) !important;
    color: var(--terracotta-text) !important;
    -webkit-text-fill-color: var(--terracotta-text) !important;
    border-bottom: 3px solid var(--terracotta) !important;
    box-shadow: 0 -3px 8px rgba(196, 191, 180, 0.45) !important;
    font-weight: 700 !important;
}

/* Recessed report preview frame + guaranteed dark text even if <style> is stripped */
.report-frame {
    background: var(--stone-well) !important;
    color: var(--ink) !important;
    border: 1px solid var(--stone-border) !important;
    border-radius: var(--radius-md) !important;
    box-shadow: var(--neu-inset) !important;
    padding: 12px !important;
    min-height: 180px;
    opacity: 1 !important;
}

.report-frame .report-wrapper {
    background: var(--stone) !important;
    color: var(--ink) !important;
    padding: 24px !important;
    border-radius: 14px !important;
    border: 1px solid var(--stone-border) !important;
}

.report-frame .report-wrapper .report-header {
    background: var(--green) !important;
    color: var(--on-accent) !important;
    padding: 22px 24px !important;
    border-radius: 12px !important;
    border-bottom: 4px solid var(--terracotta) !important;
    margin-bottom: 20px !important;
}

.report-frame .report-wrapper .report-title {
    color: var(--on-accent) !important;
    -webkit-text-fill-color: var(--on-accent) !important;
}

.report-frame .report-wrapper .report-subtitle {
    color: #ebe8e0 !important;
    -webkit-text-fill-color: #ebe8e0 !important;
}

.report-frame .report-wrapper h2 {
    color: var(--ink) !important;
    -webkit-text-fill-color: var(--ink) !important;
    border-bottom: 1.5px solid var(--stone-border) !important;
}

.report-frame .report-wrapper .metric-card {
    background: var(--stone) !important;
    color: var(--ink) !important;
    border: 1px solid var(--stone-border) !important;
    box-shadow: var(--neu-raised-sm) !important;
}

.report-frame .report-wrapper .metric-label,
.report-frame .report-wrapper .note,
.report-frame .report-wrapper .report-footer {
    color: var(--ink-muted) !important;
    -webkit-text-fill-color: var(--ink-muted) !important;
}

.report-frame .report-wrapper .metric-value {
    color: var(--green) !important;
    -webkit-text-fill-color: var(--green) !important;
}

.report-frame .report-wrapper .well {
    background: var(--stone-well) !important;
    color: var(--ink) !important;
    border: 1px solid var(--stone-border) !important;
    box-shadow: var(--neu-inset) !important;
}

.report-frame .report-wrapper table,
.report-frame .report-wrapper td {
    background: transparent !important;
    color: var(--ink) !important;
    -webkit-text-fill-color: var(--ink) !important;
}

.report-frame .report-wrapper th {
    background: transparent !important;
    color: var(--green) !important;
    -webkit-text-fill-color: var(--green) !important;
    border-bottom: 2px solid var(--green) !important;
}

.report-frame .report-wrapper .findings {
    background: var(--stone) !important;
    color: var(--ink) !important;
    border: 1px solid var(--stone-border) !important;
    border-left: 5px solid var(--terracotta) !important;
    box-shadow: var(--neu-raised-sm) !important;
}

.report-frame .report-wrapper .findings h2 {
    color: var(--terracotta-text) !important;
    -webkit-text-fill-color: var(--terracotta-text) !important;
    border: none !important;
}

.report-frame .report-wrapper .findings li {
    color: var(--ink) !important;
    -webkit-text-fill-color: var(--ink) !important;
}

.report-placeholder {
    padding: 38px 22px;
    text-align: center;
    background: var(--stone) !important;
    color: var(--ink-muted) !important;
    border: 1px dashed #a9a295;
    border-radius: var(--radius-md);
}

.report-placeholder strong {
    display: block;
    color: var(--green) !important;
    font-size: 1rem;
    margin-bottom: 6px;
}

.report-placeholder em {
    color: var(--terracotta-text) !important;
    font-weight: 600;
}

/* JSON panel readability */
.neu-panel .json-holder,
.neu-panel .json-node,
.neu-panel .json-container,
.neu-panel [data-testid="json"],
.neu-panel pre,
.neu-panel code {
    background: var(--stone-well) !important;
    color: var(--ink) !important;
    -webkit-text-fill-color: var(--ink) !important;
    border-radius: var(--radius-md) !important;
}

.neu-panel .json-holder span {
    color: var(--ink) !important;
}

.neu-panel .json-holder .string {
    color: var(--green) !important;
}

.neu-panel .json-holder .number {
    color: var(--terracotta-text) !important;
}

/* Status banner */
.status-note,
.status-note p,
.status-note span,
.status-note strong {
    margin-top: 8px;
    font-size: 0.92rem;
    color: var(--ink) !important;
    -webkit-text-fill-color: var(--ink) !important;
    background: transparent !important;
}

.status-note p {
    margin: 0;
}

/* Accessibility & reduced motion */
:focus-visible {
    outline: 2px solid var(--green) !important;
    outline-offset: 2px !important;
}

@media (max-width: 720px) {
    .gradio-container {
        padding: 16px 12px 32px !important;
    }

    .hero-shell {
        padding: 22px 18px;
    }

    .neu-panel {
        padding: 18px 16px !important;
    }
}

@media (prefers-reduced-motion: reduce) {
    *, *::before, *::after {
        transition: none !important;
    }
}
"""

EMPTY_REPORT_HTML = """
<div class="report-placeholder">
    <strong>No performance report generated yet</strong>
    Upload a campaign CSV or Excel file above, then click <em>Generate Report Only</em> or <em>Process &amp; Analyze</em> to preview your report.
</div>
"""


def _section_header(step, title, hint, mark_class):
    return f"""
    <div class="section-head">
        <div class="section-head-left">
            <span class="step-mark {mark_class}">{step}</span>
            <h2 class="section-title">{title}</h2>
        </div>
        <span class="section-hint">{hint}</span>
    </div>
    """


def main():
    with gr.Blocks(title="Atlas Marketing Intelligence Assistant") as demo:
        gr.HTML("""
            <header class="hero-shell">
                <p class="hero-kicker">Northstar Systems internal marketing desk</p>
                <h1 class="hero-title">Atlas Marketing Intelligence Assistant</h1>
                <p class="hero-subtitle">
                    Upload campaign records and strategy guidelines to compute verified KPIs,
                    answer policy questions from your documents, preview HTML reports, and send them by email.
                </p>
            </header>
        """)

        # Step 1: Data & Document Uploads
        with gr.Column(elem_classes="neu-panel"):
            gr.HTML(_section_header("1", "Upload Sources", "CSV or Excel for metrics; PDF or TXT for strategy", "mark-green"))
            with gr.Row():
                csv_input = gr.File(label="Campaign Data (CSV)", file_types=[".csv"])
                excel_input = gr.File(label="Campaign Data (Excel)", file_types=[".xlsx", ".xls"])
                doc_input = gr.File(label="Strategy Document (PDF / TXT)", file_types=[".pdf", ".txt"])

        # Step 2: Ask & Analyze
        with gr.Column(elem_classes="neu-panel"):
            gr.HTML(_section_header("2", "Ask & Analyze", "Routes between pandas calculations and RAG retrieval", "mark-terracotta"))
            question_input = gr.Textbox(
                label="Your Question",
                placeholder="Ask about spend, leads, conversions, CPL, monthly trends, or strategy guidelines...",
                lines=2,
            )

            gr.HTML('<div class="prompt-caption">Try a sample question</div>')
            with gr.Row():
                q_btn_1 = gr.Button("Lowest CPL channel?", elem_classes="chip-btn", size="sm")
                q_btn_2 = gr.Button("Monthly spend trend", elem_classes="chip-btn", size="sm")
                q_btn_3 = gr.Button("Search Ads CPL benchmark", elem_classes="chip-btn", size="sm")
                q_btn_4 = gr.Button("Exceeding CPL review rule", elem_classes="chip-btn", size="sm")
                q_btn_5 = gr.Button("Future revenue forecast?", elem_classes="chip-btn", size="sm")

            with gr.Row():
                process_btn = gr.Button("Process & Analyze", variant="primary", elem_classes="btn-green", scale=2)
                report_btn = gr.Button("Generate Report Only", variant="secondary", elem_classes="btn-stone", scale=1)

        # Step 3: Insights & Report
        with gr.Column(elem_classes="neu-panel"):
            gr.HTML(_section_header("3", "Insights & Performance Report", "Verified answers and standardized HTML output", "mark-green"))
            answer_output = gr.Textbox(
                label="Assistant Answer",
                lines=5,
                interactive=False,
                placeholder="Your answer will appear here after clicking Process & Analyze...",
                elem_classes="answer-well",
            )

            with gr.Tabs():
                with gr.Tab("Performance Report"):
                    report_output = gr.HTML(
                        value=EMPTY_REPORT_HTML,
                        label="Generated Report",
                        elem_classes="report-frame",
                    )
                with gr.Tab("Structured Metrics"):
                    with gr.Row():
                        metrics_output = gr.JSON(label="Key Metrics")
                        cpl_output = gr.JSON(label="CPL by Channel")
                    comparative_output = gr.JSON(label="Comparative Analysis (Monthly & Channel)")

        # Step 4: Automated Email Delivery
        with gr.Column(elem_classes="neu-panel"):
            gr.HTML(_section_header("4", "Deliver Report via Email", "Dispatched through your configured n8n webhook", "mark-terracotta"))
            with gr.Row():
                email_input = gr.Textbox(
                    label="Recipient Email",
                    placeholder="manager@northstarsystems.com",
                    lines=1,
                    scale=3,
                )
                send_email_btn = gr.Button("Send Report Email", elem_classes="btn-terracotta", scale=1)
            email_status = gr.Markdown("", elem_classes="status-note")

        # Event handlers
        def process_with_files(csv_file, excel_file, doc_file, question):
            """Extract paths from Gradio file objects and run the analysis pipeline."""
            csv_path = extract_file_path(csv_file)
            excel_path = extract_file_path(excel_file)
            doc_path = extract_file_path(doc_file)
            report_html, answer, metrics, cpl, comparative = process(csv_path, excel_path, doc_path, question)
            return report_html or EMPTY_REPORT_HTML, answer, metrics, cpl, comparative

        def generate_standalone_report(csv_file, excel_file):
            """Generate fixed-format HTML report independently of any chat question (FR-08)."""
            csv_path = extract_file_path(csv_file)
            excel_path = extract_file_path(excel_file)
            report_html, status, metrics, cpl, comparative = generate_report(csv_path, excel_path)
            return report_html or EMPTY_REPORT_HTML, status, metrics, cpl, comparative

        def send_report_email(recipient_email, report_html):
            """Send the generated report to the specified email address."""
            if not report_html or "report-placeholder" in str(report_html):
                return "❌ Error: No report to send. Please generate a report first."
            return send_report(recipient_email, report_html)

        # Quick-example click bindings
        q_btn_1.click(lambda: "Which advertising channel has the lowest cost per lead?", outputs=question_input)
        q_btn_2.click(lambda: "Compare total marketing spend for August, September and October.", outputs=question_input)
        q_btn_3.click(lambda: "What is Northstar's internal CPL benchmark for Search Ads?", outputs=question_input)
        q_btn_4.click(lambda: "What should the marketing team investigate when a campaign exceeds its CPL benchmark for two weeks?", outputs=question_input)
        q_btn_5.click(lambda: "What is the exact future revenue forecast for next month?", outputs=question_input)

        # Main action bindings
        process_btn.click(
            fn=process_with_files,
            inputs=[csv_input, excel_input, doc_input, question_input],
            outputs=[report_output, answer_output, metrics_output, cpl_output, comparative_output],
        )

        report_btn.click(
            fn=generate_standalone_report,
            inputs=[csv_input, excel_input],
            outputs=[report_output, answer_output, metrics_output, cpl_output, comparative_output],
        )

        send_email_btn.click(
            fn=send_report_email,
            inputs=[email_input, report_output],
            outputs=email_status,
        )

    return demo


if __name__ == "__main__":
    demo = main()
    demo.launch(css=CUSTOM_CSS)
