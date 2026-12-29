from enum import StrEnum


class SearchSourceType(StrEnum):
    NEWS = "news"
    TASK = "task"
    FEEDBACK = "feedback"
    URL = "url"
    RESUME = "resume"
