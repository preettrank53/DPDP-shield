class MockAIProvider:
    # Test provider only; stores received texts in memory for test assertions
    def __init__(self) -> None:
        self.received_messages: list[str] = []

    def generate_response(self, masked_text: str) -> str:
        self.received_messages.append(masked_text)
        return "I received your message. How can I help you?"
