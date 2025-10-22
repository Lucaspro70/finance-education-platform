# ai_assistant.py

class SmallBusinessAIAssistant:
    def __init__(self, business_name, features=None):
        self.business_name = business_name
        self.features = features or [
            "Customer Support",
            "Appointment Scheduling",
            "Order Management",
            "FAQ Automation",
            "Personalized Recommendations"
        ]

    def greet(self):
        return f"Hello! I'm your AI assistant for {self.business_name}. How can I help you today?"

    def list_features(self):
        return f"I offer the following features: {', '.join(self.features)}"

# Example usage
if __name__ == "__main__":
    assistant = SmallBusinessAIAssistant("Acme Bakery")
    print(assistant.greet())
    print(assistant.list_features())