import smtplib
from email.mime.text import MIMEText

def send_email(smtp_server, smtp_port, sender, password, receiver, subject, body):
    """Send basic test result email"""
    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = receiver

    try:
        with smtplib.SMTP(smtp_server, smtp_port) as server:
            server.starttls()  # Enable TLS encryption
            server.login(sender, password)
            server.send_message(msg)
        print(f"Email sent to {receiver}")
    except Exception as e:
        print(f"Email send failed: {str(e)}")

def send_failure_email(config, test_result):
    """Send enhanced email for failed tests (with LLM analysis and retry info)"""
    # Get email config from config.ini
    smtp_server = config.get("EMAIL", "smtp_server")
    smtp_port = config.get("EMAIL", "smtp_port")
    sender = config.get("EMAIL", "sender")
    password = config.get("EMAIL", "password")
    receiver = config.get("EMAIL", "receiver")

    # Email subject (highlight failure and retries)
    subject = f"URGENT: {test_result['test_type']} Test FAILED (Retries: {test_result.get('retries_used', 0)})"

    # Email body (include RRU info, test details, and LLM analysis)
    body = f"""
RF Test Failure Alert
=====================
Test Type: {test_result['test_type']}
Status: {test_result['status']}
Retries Used: {test_result.get('retries_used', 0)}/{config.get('RETRY', 'max_retries', fallback='2')}

RRU Information:
- Serial No: {test_result.get('serial_no', 'N/A')}
- Product Type: {test_result.get('product_type', 'N/A')}
- Fronthaul Type: {test_result.get('fronthaul_type', 'N/A')}
- Order No: {test_result.get('order_no', 'N/A')}

Test Details:
{test_result}

EVM Image Path (if TX test):
{test_result.get('evm_image_path', 'N/A')}

LLM Failure Analysis:
{test_result.get('llm_analysis', 'No analysis available (LLM disabled or failed)')}

Timestamp: {test_result.get('timestamp', 'N/A')}
"""

    # Send the failure email
    send_email(
        smtp_server=smtp_server,
        smtp_port=smtp_port,
        sender=sender,
        password=password,
        receiver=receiver,
        subject=subject,
        body=body
    )