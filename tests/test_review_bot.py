from review_bot.main import BusinessConfig, ReviewBotService, SentimentAnalyzer


class StubPositiveAnalyzer(SentimentAnalyzer):
    def analyze(self, message: str):
        return type("R", (), {"sentiment": "positive", "confidence": 0.9})()


class StubNegativeAnalyzer(SentimentAnalyzer):
    def analyze(self, message: str):
        return type("R", (), {"sentiment": "negative", "confidence": 0.88})()


def test_positive_feedback_requests_review_link():
    service = ReviewBotService(
        BusinessConfig(owner_phone="+1", review_link="https://example.com/review"),
        analyzer=StubPositiveAnalyzer(),
    )
    result = service.handle_reply(customer_phone="+15550001111", message="Great service")

    assert result["sentiment"] == "positive"
    assert "https://example.com/review" in result["customer_reply"]
    assert result["owner_alert"] is None


def test_negative_feedback_routes_to_owner():
    service = ReviewBotService(
        BusinessConfig(owner_phone="+1", review_link="https://example.com/review"),
        analyzer=StubNegativeAnalyzer(),
    )
    result = service.handle_reply(customer_phone="+15550002222", message="I am disappointed")

    assert result["sentiment"] == "negative"
    assert "make things right" in result["customer_reply"].lower()
    assert "+15550002222" in result["owner_alert"]
