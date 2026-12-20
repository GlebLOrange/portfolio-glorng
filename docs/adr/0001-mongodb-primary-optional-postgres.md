# ADR 0001: MongoDB-only primary datastore with single Redis

- **Status:** Accepted (updated for Mongo-only architecture)
- **Date:** 2026-07-19
- **Updated:** 2026-12-20

## Context

The platform originally kept PostgreSQL and Elasticsearch as optional secondary stores alongside MongoDB and Redis. Maintaining SQLAlchemy/Alembic models, dual-write mirrors, and a separate search cluster added operational and schema drift overhead without serving active runtime traffic.

## Decision

Use **MongoDB as the sole database** and a **single Redis instance** for ephemeral state (token blacklist, rate limits, cache, Telegram FSM, and email dispatch claims). PostgreSQL, SQLAlchemy/Alembic migrations, dual-write mirrors, Elasticsearch, and any separate cache Redis instance have been removed from the active runtime stack.

## Consequences

- Every deployment topology (lite, ultra-lite, full prod) operates with MongoDB + one Redis instance.
- Search documents, audit events, tasks, reminders, and app logs all live in MongoDB with explicit index initialization via `scripts/db_init.sh`.
- Backups and restore drills target MongoDB, Redis, and media volumes only.
- Earlier references to `POSTGRES_MIRROR_ENABLED`, Alembic migrations, or Elasticsearch profiles are retired.
