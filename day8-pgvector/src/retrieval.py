"""Retrieve relevant document chunks using hybrid PostgreSQL search."""

from src.access_control import validate_access_context
from src.database import get_connection
from src.embeddings import generate_embedding


def search_similar(
    question: str,
    tenant_id: str,
    user_roles: list[str],
    limit: int = 5,
) -> list[dict[str, str | int | float]]:
    """Search using vector similarity and full-text ranking with access controls."""
    if not question or not question.strip():
        raise ValueError("Question cannot be empty")

    validate_access_context(tenant_id, user_roles)

    if limit < 1 or limit > 20:
        raise ValueError("limit must be between 1 and 20")

    query_embedding = generate_embedding(question)
    candidate_limit = 20

    with get_connection() as connection:
        rows = connection.execute(
            """
            WITH accessible_docs AS MATERIALIZED (
                SELECT id, content, source, embedding
                FROM document_chunks
                WHERE
                    (
                        tenant_id = %s
                        OR %s = ANY(shared_with_tenants)
                    )
                    AND allowed_roles && %s::text[]
            ),
            vector_candidates AS (
                SELECT
                    id,
                    distance,
                    ROW_NUMBER() OVER (ORDER BY distance) AS vector_rank
                FROM (
                    SELECT
                        id,
                        embedding <=> %s::vector AS distance
                    FROM accessible_docs
                    ORDER BY embedding <=> %s::vector
                    LIMIT %s
                ) AS vector_pool
            ),
            lexical_candidates AS (
                SELECT
                    id,
                    score,
                    ROW_NUMBER() OVER (
                        ORDER BY score DESC, id
                    ) AS lexical_rank
                FROM (
                    SELECT
                        id,
                        ts_rank_cd(
                            to_tsvector('english', content),
                            websearch_to_tsquery(
                            'english',
                            regexp_replace(%s, '\\s+', ' OR ', 'g')
                        )
                        ) AS score
                    FROM accessible_docs
                    WHERE to_tsvector('english', content)
                        @@ websearch_to_tsquery(
                            'english',
                            regexp_replace(%s, '\\s+', ' OR ', 'g')
                        )
                    ORDER BY score DESC
                    LIMIT %s
                ) AS lexical_pool
            ),
            candidate_ids AS (
                SELECT id FROM vector_candidates
                UNION
                SELECT id FROM lexical_candidates
            )
            SELECT
                d.id,
                d.content,
                d.source,
                d.embedding <=> %s::vector AS distance,
                (
                    1.0 / (60.0 + COALESCE(v.vector_rank, 100000))
                    +
                    1.0 / (60.0 + COALESCE(l.lexical_rank, 100000))
                ) AS rrf_score
            FROM candidate_ids AS c
            JOIN accessible_docs AS d ON d.id = c.id
            LEFT JOIN vector_candidates AS v ON v.id = c.id
            LEFT JOIN lexical_candidates AS l ON l.id = c.id
            ORDER BY rrf_score DESC, distance ASC
            LIMIT %s
            """,
            (
                tenant_id,
                tenant_id,
                user_roles,
                query_embedding,
                query_embedding,
                candidate_limit,
                question,
                question,
                candidate_limit,
                query_embedding,
                limit,
            ),
        ).fetchall()

    return [
        {
            "id": row[0],
            "content": row[1],
            "source": row[2],
            "distance": float(row[3]),
        }
        for row in rows
    ]
