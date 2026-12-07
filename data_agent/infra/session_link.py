import json
import logging

from data_agent.infra.postgresql_client import PostgreSQLClient
from data_agent.schemas import SessionLinkInfo

logger = logging.getLogger(__name__)


class SessionLinkRepository:
    def __init__(self, db_client: PostgreSQLClient):
        self._db = db_client

    async def initialize(self):
        await self._db.execute("""
            CREATE TABLE IF NOT EXISTS session_links (
                app_name   TEXT NOT NULL,
                user_id    TEXT NOT NULL,
                session_id TEXT NOT NULL,
                link_id    TEXT NOT NULL,
                url        TEXT NOT NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                expires_at TIMESTAMPTZ NOT NULL,
                PRIMARY KEY (app_name, user_id, session_id, link_id)
            )
        """)

        logger.info("Session link table is ready: session_links")

    async def save(self, app_name: str, user_id: str, session_id: str, links: list[SessionLinkInfo]):
        if not links:
            return

        await self._db.execute(
            """
            INSERT INTO session_links (app_name, user_id, session_id, link_id, url, expires_at)
            SELECT CAST(:app AS TEXT), CAST(:uid AS TEXT), CAST(:sid AS TEXT),
                   link.link_id, link.url, link.expires_at
            FROM jsonb_to_recordset(CAST(:links AS JSONB))
                 AS link(link_id TEXT, url TEXT, expires_at TIMESTAMPTZ)
            ON CONFLICT (app_name, user_id, session_id, link_id) DO UPDATE
                SET url = EXCLUDED.url,
                    expires_at = EXCLUDED.expires_at
            """,
            self._get_params(
                app_name, user_id, session_id,
                links=json.dumps([link.model_dump(mode="json") for link in links])
            )
        )
        logger.info(f"Saved {len(links)} link(s) for session {session_id} of user {user_id}")

    async def get_links(self, app_name: str, user_id: str, session_id: str) -> dict[str, str]:
        rows = await self._db.fetch_all(
            """
            SELECT link_id, url
            FROM session_links
            WHERE app_name = :app AND user_id = :uid AND session_id = :sid
              AND expires_at > now()
            """,
            self._get_params(app_name, user_id, session_id)
        )

        return {row["link_id"]: row["url"] for row in rows}

    async def delete_expired(self, app_name: str, user_id: str, session_id: str):
        # Only the links of this one session are cleaned up. Other sessions are left alone.
        await self._db.execute(
            """
            DELETE FROM session_links
            WHERE app_name = :app AND user_id = :uid AND session_id = :sid
              AND expires_at <= now()
            """,
            self._get_params(app_name, user_id, session_id)
        )
        logger.info(f"Deleted expired links of session {session_id} of user {user_id}")

    async def delete(self, app_name: str, user_id: str, session_id: str):
        await self._db.execute(
            """
            DELETE FROM session_links
            WHERE app_name = :app AND user_id = :uid AND session_id = :sid
            """,
            self._get_params(app_name, user_id, session_id)
        )
        logger.info(f"Deleted links of session {session_id} of user {user_id}")

    def _get_params(self, app_name: str, user_id: str, session_id: str, **extra) -> dict:
        return {
            "app": app_name,
            "uid": user_id,
            "sid": session_id,
            **extra
        }
