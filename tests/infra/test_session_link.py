import json
import pytest
from datetime import datetime, timezone

from data_agent.infra.session_link import SessionLinkRepository
from data_agent.schemas import SessionLinkInfo

_EXPIRES_AT = datetime(2026, 12, 7, 11, 39, 33, tzinfo=timezone.utc)


class TestSessionLinkRepository:
    @pytest.fixture
    def db_client(self, mocker):
        db_client = mocker.MagicMock()
        db_client.execute = mocker.AsyncMock()
        db_client.fetch_all = mocker.AsyncMock(return_value=[])
        return db_client

    @pytest.fixture
    def session_link(self, db_client):
        return SessionLinkRepository(db_client=db_client)

    @pytest.mark.asyncio
    async def test_initialize(self, db_client, session_link):
        await session_link.initialize()

        db_client.execute.assert_awaited_once()

        query = db_client.execute.await_args.args[0]

        assert "CREATE TABLE IF NOT EXISTS session_links" in query
        assert "url        TEXT NOT NULL" in query
        assert "created_at TIMESTAMPTZ NOT NULL DEFAULT now()" in query
        assert "expires_at TIMESTAMPTZ NOT NULL" in query
        assert "PRIMARY KEY (app_name, user_id, session_id, link_id)" in query

    @pytest.mark.asyncio
    async def test_save(self, db_client, session_link):
        await session_link.save("app", "user-1", "session-1", [])

        db_client.execute.assert_not_awaited()

        links = [
            SessionLinkInfo(link_id="link-e0a0bd739f", url="https://storage.example/a.jpg", expires_at=_EXPIRES_AT),
            SessionLinkInfo(link_id="link-de5ccf5a33", url="https://storage.example/b.jpg", expires_at=_EXPIRES_AT)
        ]
        await session_link.save("app", "user-1", "session-1", links)

        query, params = db_client.execute.await_args.args

        assert "INSERT INTO session_links (app_name, user_id, session_id, link_id, url, expires_at)" in query
        assert "FROM jsonb_to_recordset(CAST(:links AS JSONB))" in query
        assert "ON CONFLICT (app_name, user_id, session_id, link_id) DO UPDATE" in query
        assert "SET url = EXCLUDED.url" in query
        assert "expires_at = EXCLUDED.expires_at" in query

        # The creation time is set once, by the table, and not touched again.
        assert "created_at" not in query

        assert params["app"] == "app"
        assert params["uid"] == "user-1"
        assert params["sid"] == "session-1"
        assert json.loads(params["links"]) == [
            {
                "link_id": "link-e0a0bd739f",
                "url": "https://storage.example/a.jpg",
                "expires_at": "2026-12-07T11:39:33Z"
            },
            {
                "link_id": "link-de5ccf5a33",
                "url": "https://storage.example/b.jpg",
                "expires_at": "2026-12-07T11:39:33Z"
            }
        ]

    @pytest.mark.asyncio
    async def test_get_links(self, mocker, db_client, session_link):
        result = await session_link.get_links("app", "user-1", "session-1")

        assert result == {}

        db_client.fetch_all = mocker.AsyncMock(return_value=[
            {"link_id": "link-e0a0bd739f", "url": "https://storage.example/a.jpg"},
            {"link_id": "link-de5ccf5a33", "url": "https://storage.example/b.jpg"}
        ])
        result = await session_link.get_links("app", "user-1", "session-1")

        assert result == {
            "link-e0a0bd739f": "https://storage.example/a.jpg",
            "link-de5ccf5a33": "https://storage.example/b.jpg"
        }

        query, params = db_client.fetch_all.await_args.args

        assert "SELECT link_id, url" in query
        assert "FROM session_links" in query
        assert "WHERE app_name = :app AND user_id = :uid AND session_id = :sid" in query
        assert "AND expires_at > now()" in query
        assert params == {"app": "app", "uid": "user-1", "sid": "session-1"}

    @pytest.mark.asyncio
    async def test_delete_expired(self, db_client, session_link):
        await session_link.delete_expired("app", "user-1", "session-1")
        query, params = db_client.execute.await_args.args

        assert "DELETE FROM session_links" in query

        # The cleanup never reaches beyond the one session it was asked for.
        assert "WHERE app_name = :app AND user_id = :uid AND session_id = :sid" in query
        assert "AND expires_at <= now()" in query
        assert params == {"app": "app", "uid": "user-1", "sid": "session-1"}

    @pytest.mark.asyncio
    async def test_delete(self, db_client, session_link):
        await session_link.delete("app", "user-1", "session-1")
        query, params = db_client.execute.await_args.args

        assert "DELETE FROM session_links" in query
        assert "WHERE app_name = :app AND user_id = :uid AND session_id = :sid" in query
        assert "expires_at" not in query
        assert params == {"app": "app", "uid": "user-1", "sid": "session-1"}
