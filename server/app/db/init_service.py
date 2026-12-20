"""Centralized database initialization for MongoDB."""

from app.db.mongo.client import connect_mongodb, disconnect_mongodb
from app.db.mongo.migrate import ensure_mongo_schema
from app.db.registry import DatabaseRegistry
from app.settings import Settings


class DatabaseInitService:
    """Initialize and tear down configured database backends."""

    def __init__(self, registry: DatabaseRegistry, settings: Settings) -> None:
        self.registry = registry
        self.settings = settings

    async def startup(self) -> None:
        if self.settings.enable_mongodb():
            await self._init_mongo()
        if self.registry.mongo_db is not None:
            self.registry.init_repositories()

    async def shutdown(self) -> None:
        await disconnect_mongodb(self.registry.mongo_client)
        self.registry.mongo_client = None
        self.registry.mongo_db = None

    async def _init_mongo(self) -> None:
        client, database = await connect_mongodb(
            self.settings.MONGODB_URL,
            self.settings.MONGODB_DB,
            **self.settings.mongodb_client_kwargs(),
        )
        self.registry.mongo_client = client
        self.registry.mongo_db = database
        await ensure_mongo_schema(database)
