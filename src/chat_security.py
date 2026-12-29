"""Text security boundary for the LLM gateway."""

from .guardrails import detect_prompt_injection
from .sensitive_data import redact_sensitive_data


class UnsafePrompt(ValueError):
    pass


class UnsupportedChatContent(ValueError):
    pass


def secure_chat_request(payload):
    messages = payload.get("messages")

    if not isinstance(messages, list):
        raise UnsupportedChatContent()

    checked = []

    for message in messages:
        if not isinstance(message, dict):
            raise UnsupportedChatContent()

        content = message.get("content")

        if not isinstance(content, str):
            raise UnsupportedChatContent()

        if detect_prompt_injection(content):
            raise UnsafePrompt()

        checked.append({
            **message,
            "content": redact_sensitive_data(content).text,
        })

    return {**payload, "messages": checked}


def secure_provider_response(response):
    if not isinstance(response, dict):
        raise UnsupportedChatContent()

    choices = response.get("choices")

    if not isinstance(choices, list) or not choices:
        raise UnsupportedChatContent()

    checked = []

    for choice in choices:
        if not isinstance(choice, dict):
            raise UnsupportedChatContent()

        message = choice.get("message")

        if not isinstance(message, dict):
            raise UnsupportedChatContent()

        content = message.get("content")

        if not isinstance(content, str):
            raise UnsupportedChatContent()

        checked.append({
            **choice,
            "message": {
                **message,
                "content": redact_sensitive_data(content).text,
            },
        })

    return {**response, "choices": checked}
