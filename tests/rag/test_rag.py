"""
Test suite for the RAG pipeline: all 6 primitives (verified against
TensorTonic's own test cases) plus integration tests on the combined
ingest/query pipeline.

Includes a regression test for a real bug found during development:
chunk ids built from filenames like "dsa-notes.txt" broke citation
validation because periods aren't allowed in citation-id characters.
"""
import pytest
from app.rag.chunking import chunk_document
from app.rag.embeddings import embed_chunks
from app.rag.retrieval import retrieve_top_k
from app.rag.context import build_grounded_context
from app.rag.citation import validate_citations
from app.rag.evaluation import recall_at_k
from app.rag.pipeline import ingest_document, query, reset_store


@pytest.fixture(autouse=True)
def clean_store():
    """Reset the in-memory document store before every test so tests
    don't leak state into each other."""
    reset_store()
    yield
    reset_store()


class TestChunking:
    def test_matches_tensortonic_case_1(self):
        result = chunk_document("Refunds are accepted within thirty days of delivery.", 5, 2)
        assert result == ["Refunds are accepted within thirty", "within thirty days of delivery."]

    def test_matches_tensortonic_case_2(self):
        result = chunk_document("small complete thought", 5, 2)
        assert result == ["small complete thought"]

    def test_empty_text(self):
        assert chunk_document("", 5, 2) == []


class TestEmbeddings:
    def test_masked_mean_pooling(self):
        chunks = [{"id": "a", "text": "x", "source": "s"}]
        token_embeddings = [[[3, 0], [0, 4], [9, 9]]]
        masks = [[1, 1, 0]]
        result = embed_chunks(chunks, token_embeddings, masks)
        assert result[0]["embedding"] == [0.6, 0.8]

    def test_zero_vector_when_fully_masked(self):
        chunks = [{"id": "b", "text": "y", "source": "s"}]
        token_embeddings = [[[1, 0], [-1, 0]]]
        masks = [[1, 1]]
        result = embed_chunks(chunks, token_embeddings, masks)
        assert result[0]["embedding"] == [0.0, 0.0]


class TestRetrieval:
    def test_ranks_by_cosine_similarity(self):
        chunks = [
            {"id": "a", "text": "Returns", "source": "p.md", "embedding": [1, 0]},
            {"id": "b", "text": "Shipping", "source": "s.md", "embedding": [0, 1]},
        ]
        result = retrieve_top_k([1, 0], chunks, 1)
        assert result[0]["id"] == "a"
        assert result[0]["score"] == 1.0


class TestContext:
    def test_stops_at_word_budget(self):
        chunks = [
            {"id": "returns-01", "text": "Returns are accepted within thirty days."},
            {"id": "shipping-02", "text": "Standard shipping takes five days."},
            {"id": "warranty-01", "text": "Warranty coverage lasts one year."},
        ]
        result = build_grounded_context(chunks, 11)
        assert "returns-01" in result
        assert "shipping-02" in result
        assert "warranty-01" not in result


class TestCitation:
    def test_valid_citation_accepted(self):
        result = validate_citations("Fact stated [a1].", ["a1", "b2"])
        assert result["citations"] == ["a1"]

    def test_hallucinated_citation_rejected(self):
        result = validate_citations("Fact stated [zzz].", ["a1"])
        assert result["answer"] == "I don't know based on the provided context."


class TestEvaluation:
    def test_recall_at_k(self):
        assert recall_at_k(["a", "b", "c"], ["a", "c"], 2) == 0.5


class TestPipelineIntegration:
    def test_ingest_and_query_returns_grounded_answer(self):
        ingest_document(
            "Binary search runs in O(log n) time. The STAR method covers "
            "Situation Task Action Result for behavioral interviews.",
            source="notes",
            chunk_size=15,
            overlap=3,
        )
        result = query("What is the time complexity of binary search?")
        assert result["citations"], "expected a real citation, got none"
        assert result["answer"] != "No documents have been ingested yet."

    def test_out_of_scope_question_abstains(self):
        ingest_document("Binary search runs in O(log n) time.", source="notes")
        result = query("What is the capital of France?")
        assert result["answer"] == "I don't know based on the provided context."

    def test_citation_id_with_dots_in_source_regression(self):
        """
        Regression test for a real bug: source names containing periods
        (e.g. real filenames like 'dsa-notes.txt') produced chunk ids like
        'dsa-notes.txt-1'. The citation regex only allows letters, digits,
        underscore, and hyphen, so it partially matched the id and every
        in-scope answer was incorrectly rejected as ungrounded.
        Fixed by sanitizing the source name before building the id.
        """
        ingest_document("Hash maps give O(1) average lookup time.", source="dsa-notes.txt")
        result = query("What is the average lookup time of a hash map?")
        assert result["answer"] != "I don't know based on the provided context.", (
            "citation validation incorrectly rejected a valid in-scope answer "
            "— likely the dotted-filename id bug regressed"
        )
        assert result["citations"], "expected the answer to carry a valid citation"
