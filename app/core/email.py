import logging
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Optional
import httpx
from app.core.config import settings

logger = logging.getLogger("trilho.email")

def build_reset_email_html(reset_url: str) -> str:
    """Builds an HTML email body for password reset."""
    return f"""
    <!DOCTYPE html>
    <html>
    <head>
      <meta charset="utf-8">
      <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; background-color: #020617; color: #f8fafc; margin: 0; padding: 40px 20px; }}
        .card {{ max-width: 480px; margin: 0 auto; background-color: #0f172a; border: 1px solid #1e293b; border-radius: 16px; padding: 32px; box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.5); }}
        .logo {{ font-size: 24px; font-weight: 800; color: #6366f1; text-align: center; margin-bottom: 24px; }}
        .title {{ font-size: 18px; font-weight: 700; color: #f1f5f9; margin-bottom: 12px; text-align: center; }}
        .text {{ font-size: 14px; color: #94a3b8; line-height: 1.6; margin-bottom: 24px; text-align: center; }}
        .btn-container {{ text-align: center; margin-bottom: 28px; }}
        .btn {{ display: inline-block; background-color: #4f46e5; color: #ffffff; font-size: 14px; font-weight: 600; text-decoration: none; padding: 12px 28px; border-radius: 12px; box-shadow: 0 4px 12px rgba(79, 70, 229, 0.3); }}
        .footer {{ font-size: 12px; color: #64748b; text-align: center; border-top: 1px solid #1e293b; pt: 16px; margin-top: 24px; }}
        .link-text {{ word-break: break-all; color: #818cf8; font-size: 12px; }}
      </style>
    </head>
    <body>
      <div class="card">
        <div class="logo">⚡ Trilho</div>
        <div class="title">Reset Your Password</div>
        <div class="text">We received a request to reset your password for your Trilho account. Click the button below to choose a new password:</div>
        <div class="btn-container">
          <a href="{reset_url}" class="btn" target="_blank">Reset Password</a>
        </div>
        <div class="text" style="font-size: 12px;">This link is valid for <strong>{settings.RESET_TOKEN_EXPIRE_MINUTES} minutes</strong>. If you did not request a password reset, you can safely ignore this email.</div>
        <div class="footer">
          If the button doesn't work, copy and paste this URL into your browser:<br>
          <span class="link-text">{reset_url}</span>
        </div>
      </div>
    </body>
    </html>
    """


async def send_password_reset_email(email: str, reset_url: str) -> bool:
    """Sends a password reset email via Resend API, SMTP, or console logging in development."""
    html_content = build_reset_email_html(reset_url)
    subject = "Reset Your Trilho Password"

    # Option A: Resend API (HTTP REST)
    if settings.RESEND_API_KEY:
        try:
            async with httpx.AsyncClient() as client:
                res = await client.post(
                    "https://api.resend.com/emails",
                    headers={
                        "Authorization": f"Bearer {settings.RESEND_API_KEY}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "from": f"{settings.SMTP_FROM_NAME} <{settings.SMTP_FROM_EMAIL}>",
                        "to": [email],
                        "subject": subject,
                        "html": html_content
                    },
                    timeout=10.0
                )
                if res.status_code in (200, 201):
                    logger.info(f"Password reset email sent via Resend API to {email}")
                    return True
                else:
                    logger.error(f"Resend API error ({res.status_code}): {res.text}")
        except Exception as e:
            logger.error(f"Failed sending email via Resend API: {e}")

    # Option B: SMTP Server
    if settings.SMTP_USERNAME and settings.SMTP_PASSWORD:
        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"] = f"{settings.SMTP_FROM_NAME} <{settings.SMTP_FROM_EMAIL}>"
            msg["To"] = email
            msg.attach(MIMEText(html_content, "html"))

            with smtplib.SMTP(settings.SMTP_SERVER, settings.SMTP_PORT) as server:
                server.starttls()
                server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
                server.sendmail(settings.SMTP_FROM_EMAIL, [email], msg.as_string())
            logger.info(f"Password reset email sent via SMTP to {email}")
            return True
        except Exception as e:
            logger.error(f"Failed sending email via SMTP: {e}")

    # Fallback for Development / Unconfigured Environment: Log to console!
    print("\n" + "="*80)
    print("🔑 [PASSWORD RESET DEMO LOG]")
    print(f"Target User Email: {email}")
    print(f"Password Reset URL: {reset_url}")
    print("="*80 + "\n")
    logger.info(f"Password reset link generated for {email}: {reset_url}")
    return True


def build_verification_email_html(verify_url: str) -> str:
    """Builds an HTML email body for account verification."""
    return f"""
    <!DOCTYPE html>
    <html>
    <head>
      <meta charset="utf-8">
      <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; background-color: #020617; color: #f8fafc; margin: 0; padding: 40px 20px; }}
        .card {{ max-width: 480px; margin: 0 auto; background-color: #0f172a; border: 1px solid #1e293b; border-radius: 16px; padding: 32px; box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.5); }}
        .logo {{ font-size: 24px; font-weight: 800; color: #6366f1; text-align: center; margin-bottom: 24px; }}
        .title {{ font-size: 18px; font-weight: 700; color: #f1f5f9; margin-bottom: 12px; text-align: center; }}
        .text {{ font-size: 14px; color: #94a3b8; line-height: 1.6; margin-bottom: 24px; text-align: center; }}
        .btn-container {{ text-align: center; margin-bottom: 28px; }}
        .btn {{ display: inline-block; background-color: #4f46e5; color: #ffffff; font-size: 14px; font-weight: 600; text-decoration: none; padding: 12px 28px; border-radius: 12px; box-shadow: 0 4px 12px rgba(79, 70, 229, 0.3); }}
        .footer {{ font-size: 12px; color: #64748b; text-align: center; border-top: 1px solid #1e293b; pt: 16px; margin-top: 24px; }}
        .link-text {{ word-break: break-all; color: #818cf8; font-size: 12px; }}
      </style>
    </head>
    <body>
      <div class="card">
        <div class="logo">⚡ Trilho</div>
        <div class="title">Verify Your Email Address</div>
        <div class="text">Welcome to Trilho! Please verify your email address to activate your account and start managing your workspace:</div>
        <div class="btn-container">
          <a href="{verify_url}" class="btn" target="_blank">Verify Email Address</a>
        </div>
        <div class="text" style="font-size: 12px;">This link is valid for <strong>24 hours</strong>. If you did not create an account on Trilho, you can safely ignore this email.</div>
        <div class="footer">
          If the button doesn't work, copy and paste this URL into your browser:<br>
          <span class="link-text">{verify_url}</span>
        </div>
      </div>
    </body>
    </html>
    """


async def send_verification_email(email: str, verify_url: str) -> bool:
    """Sends an account verification email via Resend API, SMTP, or console logging in development."""
    html_content = build_verification_email_html(verify_url)
    subject = "Verify Your Trilho Account"

    # Option A: Resend API (HTTP REST)
    if settings.RESEND_API_KEY:
        try:
            async with httpx.AsyncClient() as client:
                res = await client.post(
                    "https://api.resend.com/emails",
                    headers={
                        "Authorization": f"Bearer {settings.RESEND_API_KEY}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "from": f"{settings.SMTP_FROM_NAME} <{settings.SMTP_FROM_EMAIL}>",
                        "to": [email],
                        "subject": subject,
                        "html": html_content
                    },
                    timeout=10.0
                )
                if res.status_code in (200, 201):
                    logger.info(f"Verification email sent via Resend API to {email}")
                    return True
                else:
                    logger.error(f"Resend API error ({res.status_code}): {res.text}")
        except Exception as e:
            logger.error(f"Failed sending email via Resend API: {e}")

    # Option B: SMTP Server
    if settings.SMTP_USERNAME and settings.SMTP_PASSWORD:
        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"] = f"{settings.SMTP_FROM_NAME} <{settings.SMTP_FROM_EMAIL}>"
            msg["To"] = email
            msg.attach(MIMEText(html_content, "html"))

            with smtplib.SMTP(settings.SMTP_SERVER, settings.SMTP_PORT) as server:
                server.starttls()
                server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
                server.sendmail(settings.SMTP_FROM_EMAIL, [email], msg.as_string())
            logger.info(f"Verification email sent via SMTP to {email}")
            return True
        except Exception as e:
            logger.error(f"Failed sending email via SMTP: {e}")

    # Fallback for Development / Unconfigured Environment: Log to console!
    print("\n" + "="*80)
    print("✉️ [EMAIL VERIFICATION DEMO LOG]")
    print(f"Target User Email: {email}")
    print(f"Verification URL: {verify_url}")
    print("="*80 + "\n")
    logger.info(f"Email verification link generated for {email}: {verify_url}")
    return True
