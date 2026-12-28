import json
import unittest

from src.llm_adapter import (
    to_openai_request,
    from_openai_response
)


class TestLLMAdapter(unittest.TestCase):

    def request(self):
        return {
            "model": "qwen3:4b",
            "messages": [
                {"role": "user", "content": "Find recovery checklist"}
            ],
            "stream": False,
            "options": {"num_predict": 256}
        }

    def tool_response(self):
        return {
            "model": "gpt-6-luna",
            "choices": [{
                "finish_reason": "tool_calls",
                "message": {
                    "content": None,
                    "tool_calls": [{
                        "id": "call_demo_001",
                        "type": "function",
                        "function": {
                            "name": "search_knowledge",
                            "arguments": '{"query":"recovery checklist"}'
                        }
                    }]
                }
            }]
        }

    def test_basic_request(self):
        result = to_openai_request(self.request())
        self.assertEqual(result["model"], "gpt-6-luna")
        self.assertEqual(result["reasoning_effort"], "none")
        self.assertFalse(result["store"])

    def test_token_limit(self):
        request = self.request()
        request["options"]["num_predict"] = 10000
        result = to_openai_request(request)
        self.assertEqual(result["max_completion_tokens"], 256)

    def test_stream_rejected(self):
        request = self.request()
        request["stream"] = True
        with self.assertRaises(ValueError):
            to_openai_request(request)

    def test_tool_conversion(self):
        result = from_openai_response(self.tool_response())
        self.assertEqual(result["done_reason"], "stop")
        self.assertEqual(result["provider_finish_reason"], "tool_calls")
        call = result["message"]["tool_calls"][0]
        self.assertEqual(call["id"], "call_demo_001")
        self.assertEqual(
            call["function"]["arguments"]["query"],
            "recovery checklist"
        )

    def test_tool_response_roundtrip(self):
        request = self.request()
        reply = from_openai_response(self.tool_response())

        request["messages"].extend([
            reply["message"],
            {
                "role": "tool",
                "tool_name": "search_knowledge",
                "content": '{"status":"ok"}'
            }
        ])

        result = to_openai_request(request)

        self.assertEqual(
            result["messages"][-1]["tool_call_id"],
            "call_demo_001"
        )

        arguments = result["messages"][-2]["tool_calls"][0]
        self.assertEqual(
            json.loads(arguments["function"]["arguments"]),
            {"query": "recovery checklist"}
        )

    def test_wrong_tool_name_rejected(self):
        request = self.request()
        reply = from_openai_response(self.tool_response())
        request["messages"].extend([
            reply["message"],
            {
                "role": "tool",
                "tool_name": "unknown_tool",
                "content": "test"
            }
        ])

        with self.assertRaises(ValueError):
            to_openai_request(request)

    def test_invalid_json_rejected(self):
        response = self.tool_response()
        call = response["choices"][0]["message"]["tool_calls"][0]
        call["function"]["arguments"] = "invalid json"

        with self.assertRaises(ValueError):
            from_openai_response(response)


    def test_missing_tool_calls_rejected(self):
        response = self.tool_response()
        response["choices"][0]["message"]["tool_calls"] = []

        with self.assertRaises(ValueError):
            from_openai_response(response)

    def test_inconsistent_stop_rejected(self):
        response = self.tool_response()
        response["choices"][0]["finish_reason"] = "stop"

        with self.assertRaises(ValueError):
            from_openai_response(response)

    def test_final_answer(self):
        response = {
            "choices": [{
                "finish_reason": "stop",
                "message": {
                    "content": "Recovery checklist found."
                }
            }]
        }

        result = from_openai_response(response)
        self.assertTrue(result["done"])
        self.assertEqual(
            result["message"]["content"],
            "Recovery checklist found."
        )


if __name__ == "__main__":
    unittest.main()