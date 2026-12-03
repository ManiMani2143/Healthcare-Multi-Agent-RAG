
import re
import json


class QueryDecomposer:

    MAX_SUBQUESTIONS = 10

    STATUS_PATTERN = r"\b(approved|pending|rejected)\b"

    ID_PATTERN = r"\b(POL\d+|P\d+|C\d+)\b"

    MONTH_PATTERN = (
        r"\b(january|february|march|april|may|june|"
        r"july|august|september|october|november|"
        r"december|jan|feb|mar|apr|jun|jul|aug|"
        r"sep|sept|oct|nov|dec)\b"
    )

    def __init__(self):

        print("Query Decomposer initialized successfully")

    @staticmethod
    def normalize(question):

        return " ".join(question.strip().split())

    @staticmethod
    def make_item(question, route_hint=None, reason=None):

        return {
            "question": question.strip(" ,;?"),
            "route_hint": route_hint,
            "reason": reason
        }

    def detect_unsupported_filter(self, question):

        q = question.lower()

        # Date and time filters

        date_patterns = [
            self.MONTH_PATTERN,
            r"\b20\d{2}\b",
            r"\b\d{4}-\d{2}-\d{2}\b",
            r"\blast month\b",
            r"\bthis month\b",
            r"\blast year\b",
            r"\bthis year\b",
            r"\blast week\b",
            r"\bthis week\b",
            r"\btoday\b",
            r"\byesterday\b",
            r"\bquarter\b"
        ]

        if any(
            re.search(pattern, q)
            for pattern in date_patterns
        ):

            return (
                "Specific date filters are not yet "
                "supported by the Database Agent."
            )

        # Amount filters

        amount_patterns = [
            r"\babove\s+(?:inr\s*)?[\d,]+",
            r"\bbelow\s+(?:inr\s*)?[\d,]+",
            r"\bgreater than\b",
            r"\bless than\b",
            r"\bmore than\s+(?:inr\s*)?[\d,]+",
            r"\bat least\s+(?:inr\s*)?[\d,]+",
            r"\bbetween\s+[\d,]+",
            r"[<>]\s*[\d,]+"
        ]

        if any(
            re.search(pattern, q)
            for pattern in amount_patterns
        ):

            return (
                "Custom amount or numerical filters "
                "are not yet supported."
            )

        # Demographic and location filters

        if re.search(
            r"\b(?:from|in|living in)\s+"
            r"(?:chennai|mumbai|delhi|bangalore|"
            r"bengaluru|hyderabad|pune|kolkata)\b",
            q
        ):

            return (
                "Patient location filters "
                "are not yet supported."
            )

        if re.search(
            r"\b(?:male|female|gender|aged|age above|"
            r"age below)\b",
            q
        ):

            return (
                "Patient demographic filters "
                "are not yet supported."
            )

        # Combined ranking and status filters

        has_ranking = bool(
            re.search(
                r"\b(top|highest|largest|maximum|"
                r"lowest|minimum)\b",
                q
            )
        )

        has_status = bool(
            re.search(self.STATUS_PATTERN, q)
        )

        if has_ranking and has_status:

            return (
                "Ranking claims by a specific "
                "claim status is not yet supported."
            )

        # Patient or policy ID with claim status

        has_id = bool(
            re.search(
                self.ID_PATTERN,
                question,
                re.IGNORECASE
            )
        )

        if has_id and has_status:

            return (
                "Combined ID and claim-status "
                "filters are not yet supported."
            )

        # Policy status filters

        if re.search(
            r"\b(active|expired)\s+policies\b",
            q
        ):

            return (
                "Filtering policies by status "
                "is not yet supported."
            )

        # Other unsupported aggregations

        if re.search(
            r"\b(average|median|minimum|lowest|"
            r"percentage|ratio)\b",
            q
        ):

            return (
                "This aggregation is not yet "
                "supported by the Database Agent."
            )

        return None

    def split_questions(self, question):

        pattern = (
            r";\s*|"
            r"\?\s+(?=\w)|"
            r",?\s+(?:and|also|then)\s+"
            r"(?=(?:what|how|why|when|which|"
            r"show|list|tell|can|is|are|"
            r"explain|describe|provide|give|"
            r"find|calculate)\b)"
        )

        parts = re.split(
            pattern,
            question,
            flags=re.IGNORECASE
        )

        return [
            part.strip(" ,;?")
            for part in parts
            if part.strip(" ,;?")
        ]

    def expand_status_question(self, question):

        q = question.lower()

        statuses = list(
            dict.fromkeys(
                re.findall(
                    self.STATUS_PATTERN,
                    q
                )
            )
        )

        if len(statuses) < 2:

            return None

        if not re.search(
            r"\bclaims?\b",
            q
        ):

            return None

        # Only expand simple status-list requests.

        allowed_pattern = (
            r"(?:(?:show|list|display|give me|"
            r"how many|count)\s+)?"
            r"(?:all\s+)?"
            r"(?:approved|pending|rejected)"
            r"(?:\s*(?:,|and|or|, and)\s*"
            r"(?:approved|pending|rejected))*"
            r"\s+claims?"
            r"(?:\s+are there)?"
        )

        if not re.fullmatch(
            allowed_pattern,
            q.strip(" ?")
        ):

            return None

        return [
            self.make_item(
                f"Show {status} claims",
                "database"
            )
            for status in statuses
        ]

    def expand_id_question(self, question):

        ids = list(
            dict.fromkeys(
                re.findall(
                    self.ID_PATTERN,
                    question.upper()
                )
            )
        )

        if len(ids) < 2:

            return None

        q = question.lower()

        # Avoid treating relationships or comparisons
        # as independent record lookups.

        if re.search(
            r"\b(compare|difference|between|"
            r"belongs to|associated with|"
            r"approved|pending|rejected|"
            r"highest|total|amount)\b",
            q
        ):

            return [
                self.make_item(
                    question,
                    "unsupported",
                    "Complex relationships between "
                    "multiple IDs are not yet supported."
                )
            ]

        allowed_pattern = (
            r"(?:(?:show|list|display|give me)\s+)?"
            r"(?:(?:patient|policy|claim)s?\s+)?"
            r"(?:pol\d+|p\d+|c\d+)"
            r"(?:\s*(?:,|and|, and)\s*"
            r"(?:(?:patient|policy|claim)s?\s+)?"
            r"(?:pol\d+|p\d+|c\d+))*"
        )

        if not re.fullmatch(
            allowed_pattern,
            q.strip(" ?")
        ):

            return [
                self.make_item(
                    question,
                    "unsupported",
                    "Please request each record "
                    "separately."
                )
            ]

        items = []

        for record_id in ids:

            if record_id.startswith("POL"):

                entity = "policy"

            elif record_id.startswith("P"):

                entity = "patient"

            else:

                entity = "claim"

            items.append(
                self.make_item(
                    f"Show {entity} {record_id}",
                    "database"
                )
            )

        return items

    def resolve_appeal_reference(self, question):

        pattern = (
            r"^(.*?)"
            r"\s+and\s+"
            r"(?:their|its|the)\s+"
            r"appeal\s+"
            r"(deadline|process|procedure)"
            r"\s*\??$"
        )

        match = re.search(
            pattern,
            question,
            re.IGNORECASE
        )

        if not match:

            return None

        first_question = match.group(1).strip()

        appeal_type = match.group(2).lower()

        if not re.search(
            r"\b(?:rejected\s+claims?|"
            r"claims?\s+(?:were|are)\s+rejected)\b",
            first_question,
            re.IGNORECASE
        ):

            return None

        if appeal_type == "deadline":

            document_question = (
                "What is the deadline for appealing "
                "a rejected insurance claim?"
            )

        else:

            document_question = (
                "What is the process for appealing "
                "a rejected insurance claim?"
            )

        return [
            self.make_item(
                first_question,
                "database"
            ),
            self.make_item(
                document_question,
                "document"
            )
        ]

    def expand_document_reference(self, question):

        pattern = (
            r"^(.*?)\s+and\s+"
            r"(?:the\s+)?"
            r"(?:required claim documents|"
            r"required documents for claims|"
            r"claim document requirements)"
            r"\s*\??$"
        )

        match = re.search(
            pattern,
            question,
            re.IGNORECASE
        )

        if not match:

            return None

        first_question = match.group(1).strip()

        if not re.search(
            r"\b(claims?|patients?|policies)\b",
            first_question,
            re.IGNORECASE
        ):

            return None

        return [
            self.make_item(
                first_question
            ),
            self.make_item(
                "What documents are required "
                "for insurance claims?",
                "document"
            )
        ]

    def resolve_subquestion(self, question):

        q = question.lower().strip(" ?")

        if q in {
            "what is the appeal deadline",
            "what is their appeal deadline",
            "what is the deadline for appealing them",
            "how can they appeal"
        }:

            if q == "how can they appeal":

                return (
                    "What is the process for appealing "
                    "a rejected insurance claim?"
                )

            return (
                "What is the deadline for appealing "
                "a rejected insurance claim?"
            )

        if q in {
            "explain the appeal process",
            "describe the appeal process",
            "what is the appeal process"
        }:

            return (
                "What is the process for appealing "
                "a rejected insurance claim?"
            )

        return question

    # FIX 1: Explicit document routing for
    # rewritten appeal-related questions.

    def decompose_part(self, question):

        expanded = self.expand_status_question(
            question
        )

        if expanded:

            return expanded

        expanded = self.expand_id_question(
            question
        )

        if expanded:

            return expanded

        resolved_question = self.resolve_subquestion(
            question
        )

        if resolved_question != question:

            return [
                self.make_item(
                    resolved_question,
                    route_hint="document"
                )
            ]

        return [
            self.make_item(resolved_question)
        ]

    def decompose(self, question, classifier=None):

        if not isinstance(question, str):

            raise ValueError(
                "Question must be a string"
            )

        question = self.normalize(question)

        if not question:

            raise ValueError(
                "Question cannot be empty"
            )

        # Resolve known compound references first.

        items = self.resolve_appeal_reference(
            question
        )

        if items is None:

            items = self.expand_document_reference(
                question
            )

        if items is None:

            items = []

            for part in self.split_questions(question):

                items.extend(
                    self.decompose_part(part)
                )

        if not items:

            raise ValueError(
                "No valid subquestions identified"
            )

        # Remove duplicate subquestions.

        unique_items = []

        seen = set()

        for item in items:

            key = item["question"].lower()

            if key not in seen:

                seen.add(key)

                unique_items.append(item)

        if len(unique_items) > self.MAX_SUBQUESTIONS:

            raise ValueError(
                "Too many subquestions. "
                "Please split your request."
            )

        # Use the existing Supervisor classifier
        # when no explicit route hint is available.

        for item in unique_items:

            route = item["route_hint"]

            if route is None and classifier is not None:

                route = classifier(
                    item["question"]
                )

            # Never silently ignore known filters.

            if route == "database":

                reason = self.detect_unsupported_filter(
                    item["question"]
                )

                if reason:

                    route = "unsupported"

                    item["reason"] = reason

            item["route"] = route or "unclassified"

        return unique_items


# --------------------------------------------------
# Automated tests
# --------------------------------------------------

# FIX 2: Corrected classifier to recognize
# appeal, appeals, appealing, appealed and deadline.

def test_classifier(question):

    q = question.lower()

    if re.search(
        r"\b(appeal\w*|documents?|waiting period|"
        r"premium|guidelines|deadline|processing time|"
        r"cashless|reimbursement)\b",
        q
    ):

        return "document"

    if re.search(
        r"\b(claims?|patients?|policies|policy|"
        r"pol\d+|p\d+|c\d+)\b",
        q
    ):

        return "database"

    return "unsupported"


def run_tests():

    decomposer = QueryDecomposer()

    test_cases = [
        (
            "Simple database question",
            "Show approved claims",
            ["database"],
            ["Show approved claims"]
        ),
        (
            "Simple document question",
            "What documents are required for claims?",
            ["document"],
            ["What documents are required for claims"]
        ),
        (
            "Two claim statuses",
            "Show approved and rejected claims",
            ["database", "database"],
            [
                "Show approved claims",
                "Show rejected claims"
            ]
        ),
        (
            "Three claim statuses",
            "Show approved, pending and rejected claims",
            ["database", "database", "database"],
            [
                "Show approved claims",
                "Show pending claims",
                "Show rejected claims"
            ]
        ),
        (
            "Multiple patient IDs",
            "Show patient P101 and P105",
            ["database", "database"],
            [
                "Show patient P101",
                "Show patient P105"
            ]
        ),
        (
            "Multiple claim IDs",
            "Show claim C301 and C304",
            ["database", "database"],
            [
                "Show claim C301",
                "Show claim C304"
            ]
        ),
        (
            "Multiple policy IDs",
            "Show policy POL201 and POL204",
            ["database", "database"],
            [
                "Show policy POL201",
                "Show policy POL204"
            ]
        ),
        (
            "Mixed record IDs",
            "Show patient P101 and policy POL201",
            ["database", "database"],
            [
                "Show patient P101",
                "Show policy POL201"
            ]
        ),
        (
            "Appeal deadline reference",
            "Show rejected claims and their appeal deadline",
            ["database", "document"],
            [
                "Show rejected claims",
                "What is the deadline for appealing "
                "a rejected insurance claim"
            ]
        ),
        (
            "Appeal process reference",
            "Show rejected claims and explain the appeal process",
            ["database", "document"],
            [
                "Show rejected claims",
                "What is the process for appealing "
                "a rejected insurance claim"
            ]
        ),
        (
            "Implicit document question",
            "Show highest claim and required claim documents",
            ["database", "document"],
            [
                "Show highest claim",
                "What documents are required "
                "for insurance claims"
            ]
        ),
        (
            "Explicit compound question",
            "How many claims were rejected, "
            "and what is the appeal deadline?",
            ["database", "document"],
            [
                "How many claims were rejected",
                "What is the deadline for appealing "
                "a rejected insurance claim"
            ]
        ),
        (
            "Date filter detection",
            "Show approved claims in March",
            ["unsupported"],
            ["Show approved claims in March"]
        ),
        (
            "Amount filter detection",
            "Show claims above 50000",
            ["unsupported"],
            ["Show claims above 50000"]
        ),
        (
            "Ranking with status filter",
            "Show highest rejected claim",
            ["unsupported"],
            ["Show highest rejected claim"]
        ),
        (
            "Patient ID with status filter",
            "Show approved claims for patient P101",
            ["unsupported"],
            ["Show approved claims for patient P101"]
        ),
        (
            "Unsupported demographic filter",
            "Show female patients",
            ["unsupported"],
            ["Show female patients"]
        ),
        (
            "Unsupported policy filter",
            "Show expired policies",
            ["unsupported"],
            ["Show expired policies"]
        ),
        (
            "Monthly trends remain supported",
            "Show monthly claim trends",
            ["database"],
            ["Show monthly claim trends"]
        ),
        (
            "Duplicate removal",
            "Show approved claims and show approved claims",
            ["database"],
            ["Show approved claims"]
        ),
        (
            "Unsupported general question",
            "How do I install Kubernetes?",
            ["unsupported"],
            ["How do I install Kubernetes"]
        ),
        (
            "Preserve supported part",
            "Show approved claims in March "
            "and what is the appeal deadline?",
            ["unsupported", "document"],
            [
                "Show approved claims in March",
                "What is the deadline for appealing "
                "a rejected insurance claim"
            ]
        ),
        (
            "Unsupported comparison",
            "Compare patient P101 and P105",
            ["unsupported"],
            ["Compare patient P101 and P105"]
        )
    ]

    passed = 0

    for number, test in enumerate(
        test_cases,
        start=1
    ):

        name, question, routes, questions = test

        print("\n" + "=" * 70)

        print(f"TEST {number}: {name}")

        print(f"Original question: {question}")

        try:

            result = decomposer.decompose(
                question,
                classifier=test_classifier
            )

            print(
                json.dumps(
                    result,
                    indent=4
                )
            )

            actual_routes = [
                item["route"]
                for item in result
            ]

            actual_questions = [
                item["question"].lower()
                for item in result
            ]

            expected_questions = [
                item.lower()
                for item in questions
            ]

            success = (
                actual_routes == routes
                and actual_questions == expected_questions
            )

            if success:

                passed += 1

                print("TEST RESULT: PASSED")

            else:

                print("TEST RESULT: FAILED")

                print("Expected routes:", routes)

                print("Actual routes:", actual_routes)

        except Exception as error:

            print("TEST ERROR:", error)

    # Additional input validation tests

    invalid_inputs = [
        "",
        None,
        "   "
    ]

    for question in invalid_inputs:

        try:

            decomposer.decompose(
                question,
                classifier=test_classifier
            )

            print("Invalid input test: FAILED")

        except ValueError:

            passed += 1

            print("Invalid input test: PASSED")

    total = len(test_cases) + len(invalid_inputs)

    print("\n" + "=" * 70)

    print("QUERY DECOMPOSER TEST SUMMARY")

    print("=" * 70)

    print(f"Total tests: {total}")

    print(f"Passed tests: {passed}")

    print(f"Failed tests: {total - passed}")

    print(
        f"Test pass rate: "
        f"{passed / total * 100:.2f}%"
    )

    if passed == total:

        print(
            "All Query Decomposer tests "
            "passed successfully!"
        )

    else:

        print(
            "Some Query Decomposer tests "
            "require further review."
        )

        raise SystemExit(1)


if __name__ == "__main__":

    run_tests()
