from __future__ import annotations

import json
import logging
import os
from dataclasses import dataclass
from typing import Literal

from fastapi import FastAPI, Form, HTTPException
from pydantic import BaseModel

try:
    from openai import OpenAI
except ImportError:  # pragma: no cover
    OpenAI = None  # type: ignore

try:
    from twilio.base.exceptions import TwilioRestException
    from twilio.rest import Client as TwilioClient
except ImportError:  # pragma: no cover
    TwilioClient = None  # type: ignore
    TwilioRestException = Exception  # type: ignore


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


Sentiment = Literal["positive", "neutral", "negative"]


@dataclass
class BusinessConfig:
    owner_phone: str
    review_link: str


class SentimentResult(BaseModel):
    sentiment: Sentiment
    confidence: float
    reasoning: str


class SentimentAnalyzer:
    """Analyze customer sentiment with OpenAI and return structured output."""

    def __init__(self, model: str = "gpt-4.1-mini") -> None:
        self.model = model
        self.client = OpenAI() if OpenAI and os.getenv("OPENAI_API_KEY") else None

    def analyze(self, message: str) -> SentimentResult:
        if not message.strip():
            return SentimentResult(
                sentiment="neutral",
                confidence=0.2,
                reasoning="Empty message",
            )

        if not self.client:
            lowered = message.lower()
            if any(word in lowered for word in ["great", "awesome", "love", "perfect", "thanks"]):
                return SentimentResult(sentiment="positive", confidence=0.75, reasoning="Heuristic positive")
            if any(word in lowered for word in ["bad", "awful", "upset", "angry", "terrible", "disappointed"]):
                return SentimentResult(sentiment="negative", confidence=0.8, reasoning="Heuristic negative")
            return SentimentResult(sentiment="neutral", confidence=0.5, reasoning="Heuristic neutral")

        response = self.client.responses.create(
            model=self.model,
            input=[
                {
                    "role": "system",
                    "content": (
                        "Classify customer feedback sentiment as positive, neutral, or negative. "
                        "Return strict JSON: {sentiment, confidence, reasoning}."
                    ),
                },
                {"role": "user", "content": message},
            ],
            temperature=0,
        )

        raw_text = response.output_text
        try:
            payload = json.loads(raw_text)
            return SentimentResult(**payload)
        except Exception as exc:  # pragma: no cover
            logger.exception("Failed to parse OpenAI response: %s", exc)
            return SentimentResult(
                sentiment="neutral",
                confidence=0.3,
                reasoning="Unparseable model output",
            )


class SMSClient:
    """Twilio sender with no-op fallback for local development."""

    def __init__(self) -> None:
        self.from_phone = os.getenv("TWILIO_FROM_PHONE", "")
        account_sid = os.getenv("TWILIO_ACCOUNT_SID")
        auth_token = os.getenv("TWILIO_AUTH_TOKEN")
        has_twilio = bool(TwilioClient and account_sid and auth_token and self.from_phone)
        self.client = TwilioClient(account_sid, auth_token) if has_twilio else None

    def send_sms(self, to_phone: str, message: str) -> dict:
        if not self.client:
            logger.info("Twilio not configured. Would send to %s: %s", to_phone, message)
            return {"status": "skipped", "sid": None}

        try:
            sms = self.client.messages.create(
                body=message,
                from_=self.from_phone,
                to=to_phone,
            )
            logger.info("Twilio SMS sent to %s with sid=%s", to_phone, sms.sid)
            return {"status": "sent", "sid": sms.sid}
        except TwilioRestException as exc:  # pragma: no cover
            logger.exception("Twilio send failed: %s", exc)
            return {"status": "error", "sid": None, "error": str(exc)}


class ReviewBotService:
    def __init__(
        self,
        config: BusinessConfig,
        analyzer: SentimentAnalyzer | None = None,
        sms_client: SMSClient | None = None,
    ) -> None:
        self.config = config
        self.analyzer = analyzer or SentimentAnalyzer()
        self.sms_client = sms_client or SMSClient()

    def first_follow_up_message(self, customer_name: str | None = None) -> str:
        greeting = f"Hi {customer_name}, " if customer_name else "Hi, "
        return (
            f"{greeting}thanks for visiting us today! We'd love to hear how your experience was. "
            "Just reply with a quick note."
        )

    def send_initial_follow_up(self, customer_phone: str, customer_name: str | None = None) -> dict:
        text = self.first_follow_up_message(customer_name=customer_name)
        delivery = self.sms_client.send_sms(to_phone=customer_phone, message=text)
        return {"customer_phone": customer_phone, "outbound_text": text, "delivery": delivery}

    def handle_reply(self, customer_phone: str, message: str) -> dict:
        result = self.analyzer.analyze(message)

        if result.sentiment == "positive":
            customer_reply = (
                "Thank you so much for the kind words! If you have 30 seconds, "
                f"would you mind leaving us a review? {self.config.review_link}"
            )
            owner_alert = None
        else:
            customer_reply = (
                "Thanks for sharing this. We take feedback seriously and will follow up to make things right."
            )
            owner_alert = (
                f"Action needed: customer {customer_phone} reported {result.sentiment} feedback. "
                f"Message: {message}"
            )

        customer_delivery = self.sms_client.send_sms(to_phone=customer_phone, message=customer_reply)
        owner_delivery = None
        if owner_alert:
            owner_delivery = self.sms_client.send_sms(to_phone=self.config.owner_phone, message=owner_alert)

        return {
            "sentiment": result.sentiment,
            "confidence": result.confidence,
            "customer_reply": customer_reply,
            "owner_alert": owner_alert,
            "customer_delivery": customer_delivery,
            "owner_delivery": owner_delivery,
        }


app = FastAPI(title="Small Business Review Bot")

service = ReviewBotService(
    BusinessConfig(
        owner_phone=os.getenv("OWNER_PHONE", "+15555550123"),
        review_link=os.getenv("REVIEW_LINK", "https://g.page/r/YOUR_LINK/review"),
    )
)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/webhooks/follow-up")
def send_follow_up(customer_phone: str = Form(...), customer_name: str | None = Form(default=None)) -> dict:
    return service.send_initial_follow_up(customer_phone=customer_phone, customer_name=customer_name)


@app.post("/webhooks/inbound-reply")
def inbound_reply(from_phone: str = Form(...), body: str = Form(...)) -> dict:
    if not from_phone or not body:
        raise HTTPException(status_code=400, detail="from_phone and body are required")

    return service.handle_reply(customer_phone=from_phone, message=body)
