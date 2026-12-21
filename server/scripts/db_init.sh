#!/bin/sh
# Wait for MongoDB, run schema setup, optionally seed.
set -e

wait_for_mongo() {
    python - <<'PY'
import asyncio
import sys

from motor.motor_asyncio import AsyncIOMotorClient

from app.settings import get_settings

MAX_ATTEMPTS = 30


async def main() -> None:
    settings = get_settings()
    if not settings.enable_mongodb():
        return
    client = AsyncIOMotorClient(settings.MONGODB_URL)
    try:
        for _ in range(MAX_ATTEMPTS):
            try:
                await client.admin.command("ping")
                return
            except (OSError, Exception):
                await asyncio.sleep(1)
        print("mongodb not ready after retries", file=sys.stderr)
        sys.exit(1)
    finally:
        client.close()


asyncio.run(main())
PY
}

echo "Waiting for MongoDB..."
wait_for_mongo

echo "Running MongoDB schema setup..."
python -m app.db.mongo.migrate

if python - <<'PY'
from app.settings import get_settings

if get_settings().RUN_SEED:
    raise SystemExit(0)
raise SystemExit(1)
PY
then
    echo "Running database seed..."
    python -m app.db.seed \
        --no-reset \
        --skip-if-populated
fi
