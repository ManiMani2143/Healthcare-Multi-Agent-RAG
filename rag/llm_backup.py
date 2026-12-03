
import json
import os
import subprocess
import urllib.request
import urllib.error


MODEL_NAME = os.getenv("OLLAMA_MODEL", "qwen2.5:3b")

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
            OLLAMA_URL.rstrip("/") + "/api/generate"
        )

        print("Initializing local LLM...")
        print(f"Model: {self.model_name}")
        print(f"API URL: {self.api_url}")
        print(f"Transport: {OLLAMA_TRANSPORT}")

    def generate(self, prompt, max_tokens=256):

        if not prompt.strip():
            raise ValueError("Prompt cannot be empty")

        if max_tokens <= 0:
            raise ValueError("max_tokens must be positive")

        payload = {
            "model": self.model_name,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": 0.1,
                "num_predict": max_tokens,
                "num_ctx": 4096
            }
        }

        try:

            if OLLAMA_TRANSPORT == "windows_curl":

                response_data = self._windows_request(
                    payload
                )

            elif OLLAMA_TRANSPORT == "http":

                response_data = self._http_request(
                    payload
                )

            else:

                raise ValueError(
                    "Unsupported Ollama transport"
                )

            if "error" in response_data:

                raise RuntimeError(
                    response_data["error"]
                )

            if not response_data.get("done", False):

                raise RuntimeError(
                    "LLM response was not completed"
                )

            answer = response_data.get(
                "response", ""
            ).strip()

            if not answer:

                raise RuntimeError(
                    "LLM returned an empty response"
                )

            duration = response_data.get(
                "total_duration", 0
            ) / 1e9

            return {
                "answer": answer,
                "model": self.model_name,
                "response_time": round(duration, 2),
                "generated_tokens": response_data.get(
                    "eval_count", 0
                ),
                "done_reason": response_data.get(
                    "done_reason", "unknown"
                ),
                "success": True
            }

        except subprocess.TimeoutExpired as error:

            raise RuntimeError(
                "Ollama request timed out"
            ) from error

        except subprocess.CalledProcessError as error:

            raise RuntimeError(
                f"Ollama API request failed: {error.stderr}"
            ) from error

        except FileNotFoundError as error:

            raise RuntimeError(
                "curl.exe was not found"
            ) from error

        except urllib.error.URLError as error:

            raise RuntimeError(
                f"Ollama connection failed: {error}"
            ) from error

        except TimeoutError as error:

            raise RuntimeError(
                "Ollama HTTP request timed out"
            ) from error

        except json.JSONDecodeError as error:

            raise RuntimeError(
                "Invalid JSON response from Ollama"
            ) from error

    def _windows_request(self, payload):

        command = [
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
        ]

        result = subprocess.run(
            command,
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

    test_questions = [
        "What is healthcare insurance? Answer in one sentence.",
        "What is an insurance claim? Answer in one sentence.",
        "What is a rejected insurance claim? Answer in one sentence."
    ]

    for question in test_questions:

        print("\n" + "=" * 60)

        print(f"Question: {question}")

        print("Generating answer...")

        result = llm.generate(
            question,
            max_tokens=80
        )

        print(f"\nAnswer: {result['answer']}")

        print(f"Model: {result['model']}")

        print(
            f"Response time: "
            f"{result['response_time']} seconds"
        )

        print(
            f"Generated tokens: "
            f"{result['generated_tokens']}"
        )

        print(f"Done reason: {result['done_reason']}")

        print(f"Success: {result['success']}")

        assert result["success"]

        assert result["answer"]

    print("\n" + "=" * 60)

    print("LLM INTEGRATION SUMMARY")

    print("=" * 60)

    print(f"Model: {MODEL_NAME}")

    print(f"Transport: {OLLAMA_TRANSPORT}")

    print(f"Total test questions: {len(test_questions)}")

    print("LLM validation successful!")

    print("Local LLM integration completed successfully!")
