from review_bot.main import BusinessConfig, ReviewBotService, SMSClient, SentimentAnalyzer


class StubSMSClient(SMSClient):
    def __init__(self):
        self.sent_messages = []

    def send_sms(self, to_phone: str, message: str) -> dict:
        self.sent_messages.append({"to": to_phone, "message": message})
        return {"status": "sent", "sid": f"stub-{len(self.sent_messages)}"}


class StubPositiveAnalyzer(SentimentAnalyzer):
    def analyze(self, message: str):
        return type("R", (), {"sentiment": "positive", "confidence": 0.9})()


class StubNegativeAnalyzer(SentimentAnalyzer):
    def analyze(self, message: str):
        return type("R", (), {"sentiment": "negative", "confidence": 0.88})()


def test_positive_feedback_requests_review_link():
    sms_client = StubSMSClient()
    service = ReviewBotService(
        BusinessConfig(owner_phone="+1", review_link="https://example.com/review"),
        analyzer=StubPositiveAnalyzer(),
        sms_client=sms_client,
    )
    result = service.handle_reply(customer_phone="+15550001111", message="Great service")

    assert result["sentiment"] == "positive"
    assert "https://example.com/review" in result["customer_reply"]
    assert result["owner_alert"] is None
    assert len(sms_client.sent_messages) == 1
    assert sms_client.sent_messages[0]["to"] == "+15550001111"


def test_negative_feedback_routes_to_owner():
    sms_client = StubSMSClient()
    service = ReviewBotService(
        BusinessConfig(owner_phone="+15559990000", review_link="https://example.com/review"),
        analyzer=StubNegativeAnalyzer(),
        sms_client=sms_client,
    )
    result = service.handle_reply(customer_phone="+15550002222", message="I am disappointed")

    assert result["sentiment"] == "negative"
    assert "make things right" in result["customer_reply"].lower()
    assert "+15550002222" in result["owner_alert"]
    assert len(sms_client.sent_messages) == 2
    assert sms_client.sent_messages[1]["to"] == "+15559990000"


def test_follow_up_sends_message_to_customer():
    sms_client = StubSMSClient()
    service = ReviewBotService(
        BusinessConfig(owner_phone="+15559990000", review_link="https://example.com/review"),
        analyzer=StubPositiveAnalyzer(),
        sms_client=sms_client,
    )

    result = service.send_initial_follow_up(customer_phone="+15551112222", customer_name="Alex")

    assert result["delivery"]["status"] == "sent"
    assert result["customer_phone"] == "+15551112222"
    assert sms_client.sent_messages[0]["to"] == "+15551112222"
    assert "Hi Alex" in sms_client.sent_messages[0]["message"]
