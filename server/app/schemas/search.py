from pydantic import BaseModel


class SearchSource(BaseModel):
    id: int
    title: str
    url: str
    source_type: str
    snippet: str


class SearchHit(BaseModel):
    id: int
    title: str
    url: str
    source_type: str
    snippet: str
    visibility: str


class SearchQueryResponse(BaseModel):
    query: str
    hits: list[SearchHit]


class SearchConfigResponse(BaseModel):
    enabled: bool
    configured: bool
