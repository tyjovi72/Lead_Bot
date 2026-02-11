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
- `TWILIO_ACCOUNT_SID`: Twilio account SID for SMS sending.
- `TWILIO_AUTH_TOKEN`: Twilio auth token.
- `TWILIO_FROM_PHONE`: Twilio number used to send outbound SMS.

If Twilio variables are missing, the app runs in safe no-op mode and logs "Would send ..." instead of sending text messages.

## Endpoints

### `POST /webhooks/follow-up`
Sends the first message after service through Twilio.

Form fields:
- `customer_phone` (required)
- `customer_name` (optional)

### `POST /webhooks/inbound-reply`
Processes customer replies, sends customer response via Twilio, and sends owner alert via Twilio when feedback is neutral/negative.

Form fields:
- `from_phone` (required)
- `body` (required)

Example response:

```json
{
  "sentiment": "negative",
  "confidence": 0.82,
  "customer_reply": "Thanks for sharing this. We take feedback seriously and will follow up to make things right.",
  "owner_alert": "Action needed: customer +1555... reported negative feedback. Message: ...",
  "customer_delivery": {"status": "sent", "sid": "SM..."},
  "owner_delivery": {"status": "sent", "sid": "SM..."}
}
```

## Twilio setup

1. Create/buy a Twilio phone number with SMS enabled.
2. Set the three Twilio env vars in `.env`.
3. In Twilio Console, configure your incoming SMS webhook to:
   - `POST https://YOUR_DOMAIN/webhooks/inbound-reply`
4. Trigger outbound follow-up from your POS/CRM flow by calling:
   - `POST https://YOUR_DOMAIN/webhooks/follow-up`

## Sales packaging idea

Offer this as a monthly service:
- Setup fee (brand voice, link setup, Twilio provisioning)
- Monthly bot fee (hosting + monitoring + optimization)
- Optional premium analytics dashboard
