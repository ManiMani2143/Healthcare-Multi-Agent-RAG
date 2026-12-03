
import json
import os
import subprocess
import urllib.request
import urllib.error


MODEL_NAME = os.getenv(
    "OLLAMA_MODEL",
    "qwen2.5:3b"
)

OLLAMA_URL = os.getenv(
    "OLLAMA_URL",
    "http://localhost:11434"
)

OLLAMA_TRANSPORT = os.getenv(
    "OLLAMA_TRANSPORT",
    "windows_curl"
)

REQUEST_TIMEOUT = 180


class LocalLLM:

    def __init__(self, model_name=MODEL_NAME):

        self.model_name = model_name

        self.api_url = (
            OLLAMA_URL.rstrip("/")
            + "/api/generate"
        )

        print("Initializing local LLM...")
        print(f"Model: {self.model_name}")
        print(f"API URL: {self.api_url}")
        print(f"Transport: {OLLAMA_TRANSPORT}")

    def generate(
        self,
        prompt,
        max_tokens=256,
        json_format=False
    ):

        if not prompt.strip():
            raise ValueError("Prompt cannot be empty")

        if max_tokens <= 0:
            raise ValueError("max_tokens must be positive")

        payload = {
            "model": self.model_name,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": 0,
                "num_predict": max_tokens,
                "num_ctx": 4096
            }
        }

        if json_format:

            payload["format"] = {
                "type": "object",
                "properties": {
                    "answer": {
                        "type": "string"
                    },
                    "evidence": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "source_id": {
                                    "type": "integer"
                                },
                                "quote": {
                                    "type": "string"
                                }
                            },
                            "required": [
                                "source_id",
                                "quote"
                            ]
                        }
                    }
                },
                "required": [
                    "answer",
                    "evidence"
                ]
            }

        try:

            if OLLAMA_TRANSPORT == "windows_curl":

                data = self._windows_request(payload)

            elif OLLAMA_TRANSPORT == "http":

                data = self._http_request(payload)

            else:

                raise ValueError(
                    "Unsupported Ollama transport"
                )

            if data.get("error"):
                raise RuntimeError(data["error"])

            if not data.get("done"):
                raise RuntimeError(
                    "LLM generation did not complete"
                )

            if data.get("done_reason") == "length":
                raise RuntimeError(
                    "LLM response exceeded token limit"
                )

            answer = data.get("response", "").strip()

            if not answer:
                raise RuntimeError(
                    "LLM returned an empty response"
                )

            result = {
                "answer": answer,
                "model": data.get(
                    "model",
                    self.model_name
                ),
                "response_time": round(
                    data.get("total_duration", 0)
                    / 1_000_000_000,
                    2
                ),
                "generated_tokens": data.get(
                    "eval_count",
                    0
                ),
                "done_reason": data.get(
                    "done_reason"
                ),
                "success": True
            }

            if json_format:

                result["structured_output"] = (
                    json.loads(answer)
                )

            return result

        except subprocess.TimeoutExpired:

            raise RuntimeError(
                "Ollama request timed out"
            )

        except subprocess.CalledProcessError as error:

            raise RuntimeError(
                f"Ollama request failed: {error.stderr}"
            )

        except FileNotFoundError:

            raise RuntimeError(
                "Windows curl.exe was not found"
            )

        except urllib.error.URLError as error:

            raise RuntimeError(
                f"Ollama connection failed: {error}"
            )

        except TimeoutError:

            raise RuntimeError(
                "Ollama connection timed out"
            )

        except json.JSONDecodeError as error:

            raise RuntimeError(
                f"Invalid JSON response: {error}"
            )

    def _windows_request(self, payload):

        result = subprocess.run(
            [
                "curl.exe",
                "--max-time",
                str(REQUEST_TIMEOUT),
                "--fail",
                "-sS",
                self.api_url,
                "-H",
                "Content-Type: application/json",
                "-d",
                json.dumps(payload)
            ],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=REQUEST_TIMEOUT + 10,
            check=True
        )

        return json.loads(result.stdout)

    def _http_request(self, payload):

        request = urllib.request.Request(
            self.api_url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json"
            },
            method="POST"
        )

        with urllib.request.urlopen(
            request,
            timeout=REQUEST_TIMEOUT
        ) as response:

            return json.loads(
                response.read().decode("utf-8")
            )


if __name__ == "__main__":

    llm = LocalLLM()

    print("\nTEST 1: Normal text generation")

    result = llm.generate(
        "Explain insurance in one simple sentence.",
        max_tokens=100
    )

    print(json.dumps(result, indent=4))

    print("\nTEST 2: Structured JSON generation")

    prompt = """
Use only the following source.

Source 1:
The waiting period is 24 months.

Question:
What is the waiting period?

Return the answer and supporting evidence.

The source_id must be an integer.

The quote must be copied exactly from the source.
Do not paraphrase the quote.
"""

    result = llm.generate(
        prompt,
        max_tokens=256,
        json_format=True
    )

    print(
        json.dumps(
            result["structured_output"],
            indent=4
        )
    )

    structured = result["structured_output"]

    assert isinstance(structured["answer"], str)
    assert "24 months" in structured["answer"]

    assert isinstance(structured["evidence"], list)
    assert structured["evidence"]

    for item in structured["evidence"]:

        assert type(item["source_id"]) is int
        assert item["source_id"] == 1

        assert item["quote"].strip()

        assert item["quote"] in (
            "The waiting period is 24 months."
        )

    assert any(
        "24 months" in item["quote"]
        for item in structured["evidence"]
    )

    print("\nStructured JSON validation successful!")
    print("LLM testing completed successfully.")
