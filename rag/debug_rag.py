
import json

from rag.rag_pipeline import RAGPipeline


def debug_question(pipeline, question):

    print("\n" + "=" * 70)
    print(f"QUESTION: {question}")
    print("=" * 70)

    results = pipeline.retrieve_context(question)

    print(f"\nRetrieved chunks: {len(results)}")

    if not results:

        print("No relevant context found.")
        return

    for number, result in enumerate(
        results,
        start=1
    ):

        print("\n" + "-" * 60)

        print(f"Source ID: {number}")
        print(f"Document: {result['source']}")
        print(f"Chunk ID: {result['chunk_id']}")
        print(f"Page: {result['page']}")

        print(
            f"Similarity: "
            f"{result['similarity_score']:.4f}"
        )

        print("\nRetrieved content:")
        print(result["text"])

    context = pipeline.prepare_context(results)

    prompt = pipeline.build_prompt(
        question,
        context
    )

    print("\nGenerating structured JSON response...")

    llm_result = pipeline.llm.generate(
        prompt,
        max_tokens=512,
        json_format=True
    )

    structured = llm_result["structured_output"]

    print("\n" + "=" * 70)
    print("ORIGINAL STRUCTURED JSON RESPONSE")
    print("=" * 70)

    print(
        json.dumps(
            structured,
            indent=4,
            ensure_ascii=False
        )
    )

    if not isinstance(structured, dict):

        print("Invalid structured response.")
        return

    evidence = structured.get("evidence", [])

    print("\n" + "=" * 70)
    print("INDIVIDUAL EVIDENCE VALIDATION")
    print("=" * 70)

    if not isinstance(evidence, list):

        print("Evidence is not a valid list.")
        return

    if not evidence:

        print("No evidence returned by the model.")

    for number, item in enumerate(
        evidence,
        start=1
    ):

        print(f"\nEvidence item: {number}")

        if not isinstance(item, dict):

            print("FAILED: Invalid evidence object")
            continue

        source_id = item.get("source_id")
        quote = item.get("quote")

        print(f"Source ID: {source_id}")
        print(f"Generated quote: {quote}")

        if type(source_id) is not int:

            print("FAILED: Source ID is not an integer")
            continue

        if not 1 <= source_id <= len(results):

            print("FAILED: Invalid source ID")
            continue

        if not isinstance(quote, str):

            print("FAILED: Quote is not a string")
            continue

        normalized_quote = pipeline.normalize_text(
            quote
        )

        if not normalized_quote:

            print("FAILED: Empty quote")
            continue

        source = results[source_id - 1]

        normalized_source = pipeline.normalize_text(
            source["text"]
        )

        print(f"Actual document: {source['source']}")

        print("\nActual source content:")
        print(normalized_source)

        if normalized_quote in normalized_source:

            print("\nVALIDATION: PASSED")

        else:

            print("\nVALIDATION: FAILED")

            print(
                "The generated quote does not "
                "exactly match the cited source."
            )

            print("\nChecking other retrieved sources...")

            found = False

            for index, candidate in enumerate(
                results,
                start=1
            ):

                candidate_text = (
                    pipeline.normalize_text(
                        candidate["text"]
                    )
                )

                if normalized_quote in candidate_text:

                    print(
                        f"Exact quote found in "
                        f"Source {index}: "
                        f"{candidate['source']}"
                    )

                    found = True

            if not found:

                print(
                    "Exact quote was not found "
                    "in any retrieved source."
                )

    validated_sources = pipeline.validate_evidence(
        evidence,
        results
    )

    print("\n" + "=" * 70)
    print("FINAL EVIDENCE VALIDATION")
    print("=" * 70)

    print(
        json.dumps(
            validated_sources,
            indent=4,
            ensure_ascii=False
        )
    )

    print(
        f"\nValidated sources: "
        f"{len(validated_sources)}"
    )

    print(
        f"LLM response time: "
        f"{llm_result['response_time']} seconds"
    )

    print(
        f"Generated tokens: "
        f"{llm_result['generated_tokens']}"
    )

    print("=" * 70)


if __name__ == "__main__":

    pipeline = RAGPipeline()

    questions = [
        "How long does claim processing take?",
        (
            "Can a rejected insurance claim be appealed, "
            "and what is the deadline for submitting "
            "supporting documents?"
        )
    ]

    for question in questions:

        debug_question(
            pipeline,
            question
        )

    print("\nRAG evidence debugging completed.")
