from app.core.logging import logger
from app.core.text import sanitize_text
from app.db.documents.search import SearchDocument, SearchVisibility
from app.db.registry import DatabaseRegistry
from app.services.search_types import SearchDocumentInput, SearchResult

SNIPPET_MAX_LEN = 600
DEFAULT_SEARCH_LIMIT = 6


def _truncate_snippet(text: str, *, max_len: int = SNIPPET_MAX_LEN) -> str:
    cleaned = " ".join(text.split())
    if len(cleaned) <= max_len:
        return cleaned
    return f"{cleaned[: max_len - 3].rstrip()}..."


def _row_to_result(row: SearchDocument) -> SearchResult:
    return SearchResult(
        id=row.id,
        title=row.title,
        body=row.body,
        url=row.url,
        source_type=row.source_type,
        visibility=row.visibility,
        source_id=row.source_id,
    )


def _input_to_document(document: SearchDocumentInput) -> SearchDocument:
    return SearchDocument(
        source_type=document.source_type,
        source_id=document.source_id,
        title=document.title,
        body=document.body,
        url=document.url,
        visibility=document.visibility.value,
    )


class SearchIndexService:
    def __init__(self, registry: DatabaseRegistry) -> None:
        self.registry = registry

    def _search_repo(self):
        if self.registry.search is None:
            msg = "Search repository is not initialized"
            raise RuntimeError(msg)
        return self.registry.search

    async def upsert(self, document: SearchDocumentInput) -> SearchDocument:
        row = await self._search_repo().upsert(_input_to_document(document))
        logger.info(
            "Search document indexed",
            context={
                "source_type": document.source_type,
                "source_id": document.source_id,
            },
        )
        return row

    async def delete_by_source(self, source_type: str, source_id: int) -> None:
        await self._search_repo().delete_by_source(
            source_type=source_type,
            source_id=source_id,
        )

    async def delete_stale_by_source(
        self,
        source_type: str,
        keep_source_ids: set[int],
    ) -> None:
        await self._search_repo().delete_stale_by_source(source_type, keep_source_ids)

    async def search(
        self,
        query: str,
        *,
        visibilities: list[SearchVisibility],
        limit: int = DEFAULT_SEARCH_LIMIT,
        source_types: list[str] | None = None,
    ) -> list[SearchResult]:
        cleaned = sanitize_text(query, max_length=500)
        if not cleaned or not visibilities:
            return []

        visibility_values = [v.value for v in visibilities]
        return await self._search_mongo(
            cleaned,
            visibility_values=visibility_values,
            limit=limit,
            source_types=source_types,
        )

    async def _search_mongo(
        self,
        query: str,
        *,
        visibility_values: list[str],
        limit: int,
        source_types: list[str] | None,
    ) -> list[SearchResult]:
        results: list[SearchResult] = []
        for visibility in visibility_values:
            rows = await self._search_repo().search_text(
                query,
                limit=limit,
                visibility=visibility,
                source_types=source_types,
            )
            for row in rows:
                results.append(_row_to_result(row))
                if len(results) >= limit:
                    return results
        return results[:limit]

    @staticmethod
    def snippet(text: str) -> str:
        return _truncate_snippet(text)

    @staticmethod
    def to_sources(results: list[SearchResult]) -> list[dict[str, object]]:
        return [
            {
                "id": index,
                "title": hit.title,
                "url": hit.url,
                "source_type": hit.source_type,
                "snippet": _truncate_snippet(hit.body),
            }
            for index, hit in enumerate(results, start=1)
        ]

    @staticmethod
    def build_context_block(results: list[SearchResult]) -> str:
        if not results:
            return "(no matching documents found)"

        blocks: list[str] = []
        for index, hit in enumerate(results, start=1):
            body = _truncate_snippet(hit.body)
            blocks.append(
                f"[{index}] Title: {hit.title}\n"
                f"Source: {hit.source_type}\n"
                f"URL: {hit.url}\n"
                f"Content: {body}",
            )
        return "\n\n".join(blocks)


async def upsert_document(
    registry: DatabaseRegistry,
    document: SearchDocumentInput,
) -> None:
    await SearchIndexService(registry).upsert(document)


async def remove_by_source(
    registry: DatabaseRegistry,
    source_type: str,
    source_id: int,
) -> None:
    await SearchIndexService(registry).delete_by_source(source_type, source_id)
