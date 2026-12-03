
import re


class GroundingValidator:

    NUMBER_PATTERN = re.compile(
        r"\b\d+(?:,\d{3})*(?:\.\d+)?\b"
    )

    DURATION_PATTERN = re.compile(
        r"\b(\d+(?:\.\d+)?)"
        r"(?:\s*(?:to|[-–])\s*"
        r"(\d+(?:\.\d+)?))?"
        r"\s+(working\s+days?|"
        r"business\s+days?|days?|"
        r"months?|years?|hours?|"
        r"minutes?|weeks?)\b",
        re.IGNORECASE
    )

    @staticmethod
    def remove_citations(text):

        return re.sub(
            r"\[\d+\]",
            "",
            text
        )

    @staticmethod
    def normalize_unit(unit):

        unit = " ".join(
            unit.lower().split()
        )

        return unit.rstrip("s")

    def extract_numbers(self, text):

        text = self.remove_citations(text)

        return {
            number.replace(",", "")
            for number in self.NUMBER_PATTERN.findall(
                text
            )
        }

    def extract_durations(self, text):

        text = self.remove_citations(text)

        durations = set()

        for match in self.DURATION_PATTERN.finditer(
            text
        ):

            first, second, unit = match.groups()

            unit = self.normalize_unit(unit)

            durations.add(
                (first, second or "", unit)
            )

        return durations

    def validate(self, answer, sources):

        if not answer or not answer.strip():

            return {
                "valid": False,
                "reason": "Answer is empty"
            }

        if not sources:

            return {
                "valid": False,
                "reason": "No supporting sources"
            }

        evidence_quotes = [
            quote
            for source in sources
            for quote in source.get(
                "evidence", []
            )
            if isinstance(quote, str)
            and quote.strip()
        ]

        if not evidence_quotes:

            return {
                "valid": False,
                "reason": "No supporting evidence"
            }

        evidence_numbers = set()

        evidence_durations = set()

        for quote in evidence_quotes:

            evidence_numbers.update(
                self.extract_numbers(quote)
            )

            evidence_durations.update(
                self.extract_durations(quote)
            )

        answer_numbers = self.extract_numbers(
            answer
        )

        answer_durations = self.extract_durations(
            answer
        )

        missing_numbers = (
            answer_numbers - evidence_numbers
        )

        missing_durations = (
            answer_durations - evidence_durations
        )

        if missing_numbers:

            return {
                "valid": False,
                "reason": (
                    "Unsupported numerical facts"
                ),
                "missing_numbers": sorted(
                    missing_numbers
                )
            }

        if missing_durations:

            return {
                "valid": False,
                "reason": (
                    "Unsupported duration or unit"
                ),
                "missing_durations": sorted(
                    missing_durations
                )
            }

        return {
            "valid": True,
            "reason": (
                "Numerical grounding checks passed"
            ),
            "validated_numbers": sorted(
                answer_numbers
            ),
            "validated_durations": sorted(
                answer_durations
            )
        }


def run_tests():

    validator = GroundingValidator()

    test_cases = [
        {
            "name": "Correct appeal deadline",
            "answer": "30 days [2]",
            "evidence": [
                "Supporting documents must be "
                "submitted within 30 days of "
                "the rejection notification."
            ],
            "expected": True
        },
        {
            "name": "Incorrect supporting evidence",
            "answer": "30 days [3]",
            "evidence": [
                "A rejected claim can be reviewed.",
                "Processing time is "
                "7 to 15 working days."
            ],
            "expected": False
        },
        {
            "name": "Correct waiting period",
            "answer": "24 months [1]",
            "evidence": [
                "The waiting period is 24 months."
            ],
            "expected": True
        },
        {
            "name": "Incorrect duration unit",
            "answer": "24 days [1]",
            "evidence": [
                "The waiting period is 24 months."
            ],
            "expected": False
        },
        {
            "name": "Correct processing time",
            "answer": "7 to 15 working days [1]",
            "evidence": [
                "Processing time is "
                "7 to 15 working days."
            ],
            "expected": True
        },
        {
            "name": "Incorrect processing time",
            "answer": "7 to 20 working days [1]",
            "evidence": [
                "Processing time is "
                "7 to 15 working days."
            ],
            "expected": False
        },
        {
            "name": "Answer without numbers",
            "answer": "Hospital bills are required. [1]",
            "evidence": [
                "Patients must submit hospital bills."
            ],
            "expected": True
        },
        {
            "name": "Missing supporting evidence",
            "answer": "30 days",
            "evidence": [],
            "expected": False
        },
        {
            "name": "Citation numbers ignored",
            "answer": "30 days [2] [3]",
            "evidence": [
                "The deadline is 30 days."
            ],
            "expected": True
        },
        {
            "name": "Incorrect duration range",
            "answer": "7 to 15 months [1]",
            "evidence": [
                "Processing time is "
                "7 to 15 working days."
            ],
            "expected": False
        }
    ]

    passed = 0

    for number, test in enumerate(
        test_cases,
        start=1
    ):

        sources = [
            {
                "evidence": test["evidence"]
            }
        ]

        result = validator.validate(
            test["answer"],
            sources
        )

        success = (
            result["valid"] == test["expected"]
        )

        print("\n" + "=" * 60)

        print(
            f"TEST {number}: {test['name']}"
        )

        print(f"Answer: {test['answer']}")

        print(f"Expected: {test['expected']}")

        print(f"Actual: {result['valid']}")

        print(f"Reason: {result['reason']}")

        if success:

            passed += 1

            print("TEST RESULT: PASSED")

        else:

            print("TEST RESULT: FAILED")

    print("\n" + "=" * 60)

    print("GROUNDING VALIDATOR TEST SUMMARY")

    print("=" * 60)

    print(f"Total tests: {len(test_cases)}")

    print(f"Passed tests: {passed}")

    print(
        f"Failed tests: "
        f"{len(test_cases) - passed}"
    )

    print(
        f"Test pass rate: "
        f"{passed / len(test_cases) * 100:.2f}%"
    )

    assert passed == len(test_cases), (
        "Some grounding validation tests failed"
    )

    print(
        "All grounding validator tests "
        "passed successfully!"
    )


if __name__ == "__main__":

    run_tests()
