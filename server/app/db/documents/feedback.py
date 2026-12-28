from app.db.documents.base import TimestampedDocument


class Feedback(TimestampedDocument):
    email: str
    theme: str
    message: str
    author_name: str = ""
    rating: int | None = None
    is_public: bool = False
    status: str = "unread"
