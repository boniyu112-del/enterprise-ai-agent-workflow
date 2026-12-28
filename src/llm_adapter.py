import json

MODEL = "gpt-6-luna"
MAX_OUTPUT_TOKENS = 256


def to_openai_request(request):
    if request.get("stream", False):
        raise ValueError("Streaming is not supported")

    messages = []
    pending = None

    for original in request["messages"]:
        role = original["role"]
        content = original.get("content") or ""

        if not isinstance(content, str):
            raise ValueError("Only text messages are supported")

        message = {
            "role": role,
            "content": content
        }

        if pending and role != "tool":
            raise ValueError("Missing tool response")

        if role == "assistant" and original.get("tool_calls"):
            calls = original["tool_calls"]

            if len(calls) != 1:
                raise ValueError("Expected exactly one tool call")

            call = calls[0]
            function = call["function"]
            arguments = function["arguments"]

            if not isinstance(arguments, dict):
                raise ValueError("Tool arguments must be an object")

            call_id = call["id"]
            name = function["name"]
            pending = (call_id, name)

            message["tool_calls"] = [{
                "id": call_id,
                "type": "function",
                "function": {
                    "name": name,
                    "arguments": json.dumps(arguments)
                }
            }]

        elif role == "tool":
            if pending is None:
                raise ValueError("Unexpected tool response")

            call_id, name = pending

            if original.get("tool_name") != name:
                raise ValueError("Tool name mismatch")

            message["tool_call_id"] = call_id
            pending = None

        elif role not in ("system", "user", "assistant"):
            raise ValueError("Unsupported message role")

        messages.append(message)

    if pending:
        raise ValueError("Unresolved tool call")

    options = request.get("options") or {}
    requested_limit = int(
        options.get("num_predict", MAX_OUTPUT_TOKENS)
    )

    if requested_limit <= 0:
        raise ValueError("Invalid output token limit")

    payload = {
        "model": MODEL,
        "messages": messages,
        "stream": False,
        "store": False,
        "reasoning_effort": "none",
        "temperature": 0,
        "max_completion_tokens": min(
            requested_limit, MAX_OUTPUT_TOKENS
        )
    }

    if request.get("tools"):
        payload["tools"] = request["tools"]
        payload["parallel_tool_calls"] = False

    return payload


def from_openai_response(response):
    choice = response["choices"][0]
    message = choice["message"]

    finish_reason = choice.get("finish_reason")
    if finish_reason not in ("stop", "tool_calls"):
        raise ValueError("Incomplete or unsupported response")

    if message.get("refusal"):
        raise ValueError("Model refused the request")

    normalized = {
        "role": "assistant",
        "content": message.get("content") or ""
    }

    calls = message.get("tool_calls") or []

    if bool(calls) != (finish_reason == "tool_calls"):
        raise ValueError("Inconsistent tool completion status")

    if len(calls) > 1:
        raise ValueError("Multiple tool calls are not supported")

    if calls:
        call = calls[0]

        if call.get("type") != "function":
            raise ValueError("Unsupported tool type")

        arguments = json.loads(
            call["function"]["arguments"]
        )

        if not isinstance(arguments, dict):
            raise ValueError("Invalid tool arguments")

        normalized["tool_calls"] = [{
            "id": call["id"],
            "type": "function",
            "function": {
                "name": call["function"]["name"],
                "arguments": arguments
            }
        }]

    return {
        "model": response.get("model", MODEL),
        "message": normalized,
        "done": True,
        "done_reason": "stop",
        "provider_finish_reason": finish_reason,
        "usage": response.get("usage", {})
    }