import unittest

from src.sensitive_data import redact_sensitive_data


class SensitiveDataTests(unittest.TestCase):

    def test_email(self):
        result = redact_sensitive_data(
            "Contact demo@example.com"
        )
        self.assertEqual(
            result.text, "Contact [REDACTED_EMAIL]"
        )
        self.assertIn("email", result.categories)

    def test_password(self):
        result = redact_sensitive_data(
            "password=demo123"
        )
        self.assertEqual(
            result.text, "[REDACTED_CREDENTIAL]"
        )

    def test_quoted_password(self):
        result = redact_sensitive_data(
            'password="synthetic test password"'
        )
        self.assertEqual(
            result.text, "[REDACTED_CREDENTIAL]"
        )

    def test_bearer_token(self):
        result = redact_sensitive_data(
            "Bearer synthetic_demo_token"
        )
        self.assertEqual(
            result.text, "[REDACTED_TOKEN]"
        )

    def test_authorization(self):
        result = redact_sensitive_data(
            "Authorization: Bearer synthetic_demo_token"
        )
        self.assertEqual(
            result.text, "[REDACTED_CREDENTIAL]"
        )

    def test_api_key(self):
        result = redact_sensitive_data(
            "sk-demo-not-a-real-key-0000"
        )
        self.assertEqual(
            result.text, "[REDACTED_API_KEY]"
        )

    def test_international_phone(self):
        result = redact_sensitive_data(
            "+1 202 555 0100"
        )
        self.assertEqual(
            result.text, "[REDACTED_PHONE]"
        )

    def test_multiple_sensitive_types(self):
        result = redact_sensitive_data(
            "demo@example.com password=demo123"
        )
        self.assertNotIn("demo123", result.text)
        self.assertNotIn("demo@example.com", result.text)
        self.assertEqual(len(result.categories), 2)

    def test_normal_query_unchanged(self):
        text = "What is the recovery checklist?"
        result = redact_sensitive_data(text)
        self.assertEqual(result.text, text)
        self.assertEqual(result.categories, ())

    def test_redaction_idempotence(self):
        first = redact_sensitive_data(
            "demo@example.com password=demo123"
        )
        second = redact_sensitive_data(first.text)
        self.assertEqual(first.text, second.text)
        self.assertEqual(second.categories, ())
