import json
import os
import re
import urllib.error
import urllib.request
from dotenv import load_dotenv

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
DEFAULT_REPORT_TITLE = "Atlas Marketing Performance Report"


def is_valid_email(email):
    """Check whether the provided email address has a valid basic format."""
    if not email or not isinstance(email, str):
        return False
    return bool(EMAIL_REGEX.match(email.strip()))


def _get_webhook_url():
    """Get n8n webhook URL from environment or return None."""
    load_dotenv()
    url = os.getenv("N8N_WEBHOOK_URL", "").strip()
    return url or None


def send_report_email(recipient_email, report_html, report_title=DEFAULT_REPORT_TITLE):
    """Send the HTML report via HTTP POST to the configured n8n webhook.

    JSON payload:
        {
            "recipient": "<email>",
            "report_title": "Atlas Marketing Performance Report",
            "html_report": "<html>...</html>"
        }
    """
    if not recipient_email or not str(recipient_email).strip():
        return "❌ Error: Please enter a recipient email address."

    recipient = str(recipient_email).strip()
    if not is_valid_email(recipient):
        return f"❌ Error: Invalid email address '{recipient}'. Please enter a valid email address."

    if not report_html or not str(report_html).strip():
        return "❌ Error: No report to send. Please generate a report first."

    webhook_url = _get_webhook_url()
    if not webhook_url:
        return (
            "❌ Error: N8N_WEBHOOK_URL is not configured. "
            "Set N8N_WEBHOOK_URL in your .env file to enable automated email delivery."
        )

    payload = {
        "recipient": recipient,
        "report_title": report_title or DEFAULT_REPORT_TITLE,
        "html_report": str(report_html),
    }

    try:
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            webhook_url,
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=15) as response:
            status_code = response.getcode()
            body = response.read().decode("utf-8", errors="replace").strip()

            # Attempt to parse structured feedback from n8n Respond to Webhook node
            message = body
            try:
                parsed = json.loads(body) if body else {}
                if isinstance(parsed, dict):
                    message = parsed.get("message") or parsed.get("status") or parsed.get("error") or body
                    if parsed.get("success") is False or parsed.get("status") == "error":
                        return f"❌ Email delivery failed: {message}"
            except json.JSONDecodeError:
                pass

            if 200 <= status_code < 300:
                detail = f" ({message})" if message else ""
                return f"✅ Report sent successfully to {recipient}{detail}"
            return f"❌ Error: n8n webhook returned status {status_code}: {message or 'Unknown error'}"

    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", errors="replace").strip()
        try:
            parsed = json.loads(err_body) if err_body else {}
            if isinstance(parsed, dict):
                err_body = parsed.get("message") or parsed.get("error") or err_body
        except json.JSONDecodeError:
            pass
        return f"❌ Error from n8n webhook (HTTP {e.code}): {err_body or e.reason}"
    except urllib.error.URLError as e:
        return f"❌ Error connecting to n8n webhook: {e.reason}"
    except Exception as e:
        return f"❌ Error sending report via webhook: {str(e)}"
