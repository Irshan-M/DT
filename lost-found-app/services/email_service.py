import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

EMAIL_USER = os.getenv("EMAIL_USER")
EMAIL_PASS = os.getenv("EMAIL_PASS")


def send_match_email(to_email, item_name, matched_item, score):
    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = "Match found on Refound"
        msg["From"] = EMAIL_USER
        msg["To"] = to_email

        html = f"""
        <html>
        <body style="font-family: Arial, sans-serif; background:#f6f8fb; color:#17212f; padding:20px;">
            <h2 style="color:#136f63;">Refound</h2>
            <p>We found a potential match for your item:</p>

            <div style="background:#ffffff; border:1px solid #dce3ec; padding:15px; border-radius:8px;">
                <b>Your Item:</b> {item_name}<br>
                <b>Matched With:</b> {matched_item}<br>
                <b>Confidence:</b> {score}%
            </div>

            <p style="margin-top:15px;">Check your dashboard to take action.</p>
        </body>
        </html>
        """

        msg.attach(MIMEText(html, "html"))

        with smtplib.SMTP("smtp.gmail.com", 587) as server:
            server.starttls()
            server.login(EMAIL_USER, EMAIL_PASS)
            server.sendmail(EMAIL_USER, to_email, msg.as_string())

        print("Email sent to", to_email)

    except Exception as e:
        print("Email error:", e)
