# Review Bot for Local Small Businesses

This project gives you a **ready-to-sell review follow-up bot**:

1. Sends a post-visit SMS asking for feedback.
2. Uses an OpenAI model to classify the feedback as positive, neutral, or negative.
3. If positive: asks for a public review with your review link.
4. If neutral/negative: routes the concern to the owner for a personal follow-up.

## Why this is valuable to small businesses

- Captures more 4-5 star reviews automatically.
- Catches unhappy customers before they post a bad public review.
- Gives owners a simple "inbox" of customers who need personal outreach.

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn review_bot.main:app --reload
```

## Environment variables

- `OPENAI_API_KEY`: required for LLM sentiment analysis.
- `OWNER_PHONE`: where neutral/negative alerts should be sent.
- `REVIEW_LINK`: link to Google/Yelp/Facebook review page.

## Endpoints

### `POST /webhooks/follow-up`
Sends the first message after service.

Form fields:
- `customer_phone` (required)
- `customer_name` (optional)

### `POST /webhooks/inbound-reply`
Processes customer replies.

Form fields:
- `from_phone` (required)
- `body` (required)

Example response:

```json
{
  "sentiment": "negative",
  "confidence": 0.82,
  "customer_reply": "Thanks for sharing this. We take feedback seriously and will follow up to make things right.",
  "owner_alert": "Action needed: customer +1555... reported negative feedback. Message: ..."
}
```

## Twilio integration points

The project logs outbound messages where Twilio API calls should go:
- In `/webhooks/follow-up`: send the initial SMS.
- In `/webhooks/inbound-reply`: send customer follow-up and owner alert.

This makes it easy to plug in your Twilio credentials and go live.

## Sales packaging idea

Offer this as a monthly service:
- Setup fee (brand voice, link setup, phone number provisioning)
- Monthly bot fee (hosting + monitoring + optimization)
- Optional premium analytics dashboard
