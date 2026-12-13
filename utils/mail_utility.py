
from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils import timezone

def send_email(
    subject: str,
    recipient: str,
    text_content: str,
    html_content: str | None = None
) -> bool:
    """
    Send an email using Django SMTP configuration.
    """

    email = EmailMultiAlternatives(
        subject=subject,
        body=text_content,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[recipient]
    )

    if html_content:
        email.attach_alternative(html_content, "text/html")

    return email.send(fail_silently=False) > 0



def send_forgot_password_email(
    name: str,
    recipient: str,
    reset_link: str
) -> bool:
    """Send FoodieFreak password-reset email."""

    html_content = render_to_string(
        "emails/forgot_password.html",
        {
            "name": name,
            "reset_link": reset_link,
            "year": timezone.now().year,
        }
    )

    return send_email(
        subject="FoodieFreak - Reset Your Password",
        recipient=recipient,
        text_content=(
            f"Hello {name},\n\n"
            "We received a request to reset your FoodieFreak password.\n"
            f"Reset your password using this link: {reset_link}\n\n"
            "This link expires in 5 minutes."
        ),
        html_content=html_content
    )
