# Data agent: download links that keep working when a chat is reopened

Written 2026-12-07. No secret values are written here.

## In short

- **Problem:** the "View Data" link in a sampling or similar-image answer sometimes did not open
  the file. It opened the chat page instead, and the backend logged
  `User ... does not have session link-e0a0bd739f`.
- **Cause:** the real download address was put only into the reply sent back at the end of the
  run. The copy of the answer saved in the chat history kept a short placeholder
  (`link-e0a0bd739f`). Every time the chat was drawn from history, the link was the placeholder.
- **Fix:** the backend now stores each placeholder with its real address in a new table,
  `session_links`, and puts the address back every time a chat is read.
- **Expired links:** a download address is valid for 2 hours. After that the answer shows the
  plain text `View Data (link expired)` instead of a link.
- **What changes:** backend code only. No frontend change, no Milvus MCP change, no setting, no
  manual database step. The table is created by the backend when it starts.

## Words used below

- **Presigned URL:** a download address for one file in Object Storage that carries its own
  permission. Anyone who has it can download the file until it expires. It is about 500 characters
  long and ends in a signature. One wrong character makes it useless.
- **Link ID:** a short stand-in for a presigned URL, written `link-` followed by 10 characters
  from `0-9a-f`, for example `link-e0a0bd739f`.
- **Link map:** the list that says which link ID stands for which presigned URL. The Milvus MCP
  server returns it with every result that has files to download, under the key `link_map`.
- **Run:** one question from the user and the work the agent does to answer it.
- **Session:** one chat.

## Background: why there are link IDs at all

The model writes the final answer one piece at a time. If it had to copy a 500-character presigned
URL into the answer, one wrong character would break the signature. So the Milvus MCP server puts
a link ID where the URL would be, and the model is told (the LINKS rule in
`data_agent/agents/instructions/root.py`) to write

```
[View Data](link-e0a0bd739f)
```

After the run the backend replaces each link ID with the real URL from the link map. The model
never has to reproduce a URL.

## What went wrong

The replacement was done in one place only: on the text that `POST .../run` returns. The answer
that the agent framework had already saved into the session still had the link ID in it.

| Where the frontend gets the answer from | What it contained |
|---|---|
| The reply to `POST .../run`, shown right after sending | The real URL. The link worked |
| The saved session, `GET .../sessions/{session_id}` | `[View Data](link-e0a0bd739f)`. The link did not work |

The frontend reads the saved session whenever the chat is drawn again:

- switching to another chat and back,
- reloading the page, or coming back after the DICE login was renewed,
- leaving the chat while a long run is still going, so the answer is picked up from history,
- opening the chat later.

A link whose address is just `link-e0a0bd739f` is read by the browser as a page next to the
current one. It opened `.../chat/link-e0a0bd739f` in a new tab, the frontend asked the backend for
a session with that name, and the backend answered 400.

Seen in the backend log of 2026-12-07:

| Time | Log line | Meaning |
|---|---|---|
| 09:39:34.848 | `Run agent for session d4cb... with ...` and five full S3 addresses | The reply itself was correct |
| 09:39:36.045 | `GET .../sessions/d4cb...` | The chat was drawn again from history |
| 09:39:38 to 09:39:51 | five times `GET .../sessions/link-...` answered 400 | Five clicks on the five links of the table |

Two smaller cases had the same root:

- **Asking for a link again in a later message.** The link map was built only from the tool calls
  of the current run. A link ID that the model repeated from an earlier turn had nothing to be
  replaced with.
- **A link ID the model got wrong.** It was left in the text and became the same kind of broken
  link.

---

## Part 1: The design

### 1.1 The table `session_links`

```sql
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
```

| Column | Meaning |
|---|---|
| `app_name`, `user_id`, `session_id` | The chat the link belongs to. The same three values that identify a session everywhere else |
| `link_id` | The link ID as the Milvus MCP server returned it |
| `url` | The presigned URL it stands for |
| `created_at` | When the row was first written. Set by the database |
| `expires_at` | When the presigned URL stops working |

- **One row per link per chat.** The chat is part of the key, so a link ID can only be resolved
  inside the chat it was given in. A link ID from one person's chat does nothing in another
  person's chat.
- **`expires_at` is read from the URL itself.** A presigned URL says when it was signed
  (`X-Amz-Date=20261207T093933Z`) and for how long it is valid (`X-Amz-Expires=7200`, in seconds).
  The two added give the expiry, here 11:39:33 UTC. If a URL does not carry these two values, the
  backend assumes 2 hours from the moment it is saved (`DEFAULT_LINK_LIFETIME_SECONDS` in
  `common/constants.py`).
- **Saving the same link ID again in the same chat** replaces `url` and `expires_at`. `created_at`
  keeps the time of the first save.
- **No extra index.** Every query names the chat, which is the beginning of the primary key.

**Why a table and not the session state.** The session state is the small set of values the agent
framework keeps per session (today only the chat title). Three reasons against putting the link
map there:

- The state is sent to the browser with every session list, and the frontend asks for that list
  every 5 seconds. Every URL would travel in each of those answers.
- The framework saves every change to the state twice: in the session row and inside the event
  that made the change. Removing old links from the state later does not shrink what is already
  stored.
- A table has a real `expires_at` column, so "is this link still alive" and "remove the dead ones"
  are one condition in SQL.

### 1.2 What happens during a run

`AgentRunner._get_agent_response` in `data_agent/services/agent_runner.py`:

```
 1. Read every event of the run
       └─ collect the link map from each tool result        (_get_link_map, as before)

 2. If the run produced links                                (_save_links)
       ├─ delete the EXPIRED links of THIS session           SessionLinkRepository.delete_expired
       └─ store the new links with their expiry              SessionLinkRepository.save

 3. Resolve the link IDs in the reply                        (_resolve_response_links)
       ├─ every ID is from this run  ─►  use the map from step 1, the table is not read
       ├─ an ID is from an earlier turn  ─►  also read the live links of this session from the table
       └─ an ID has no live URL  ─►  plain text "View Data (link expired)", and a warning in the log
```

- **Step 2 never fails the run.** If the table cannot be written, the error is logged
  (`Failed to save links for session ...`) and the reply still goes out with working links. The
  price is that this answer shows "link expired" when the chat is reopened.
- **In step 3 the links of the current run win** over saved ones with the same ID.

### 1.3 What happens when a chat is read

`AgentRunner.get_session` calls `_resolve_event_links` before it returns the events:

1. Look through the text of every event that the user did not write.
2. If none contains a link ID, stop. The table is not read.
3. Otherwise read the live links of this session (`expires_at > now()`) with one query.
4. Replace each link ID: a live one becomes the URL, any other becomes
   `View Data (link expired)`.

Nothing is written back. The saved events keep their link IDs, which is what the model sees as
its own earlier answers in the next turn. The replacement is made fresh on every read, so the
same answer shows a working link at 10:00 and "link expired" at 13:00 without anything being
changed in between.

What the user typed is left as it is, even if it contains a link ID.

### 1.4 Expired links

A link counts as expired when it has no row in the table with `expires_at` in the future. That
covers three situations with one rule:

| Situation | Row in the table |
|---|---|
| The 2 hours are over | Still there, `expires_at` in the past |
| The row was cleaned up | Gone |
| The model wrote an ID that never existed | Never there |

In all three the user sees plain text in place of the link:

| The model wrote | Link is live | Link is expired |
|---|---|---|
| `[View Data](link-e0a0bd739f)` | `[View Data](https://s3...)` | `View Data (link expired)` |
| `link-e0a0bd739f` on its own | `https://s3...` | `(link expired)` |

The text `link expired` is the constant `EXPIRED_LINK_LABEL` in `common/constants.py`.

A link ID is only recognised as the target of a markdown link or standing on its own. A piece of
a longer name that happens to look like one, for example inside a file name or inside another
URL, is left alone.

### 1.5 Cleaning up

Rows leave the table in two ways.

- **When a run saves new links,** the expired links of *that session* are deleted first
  (`SessionLinkRepository.delete_expired`). The statement names the session:

  ```sql
  DELETE FROM session_links
  WHERE app_name = :app AND user_id = :uid AND session_id = :sid
    AND expires_at <= now()
  ```

  The links of other sessions are never touched by a run.
- **When a session is deleted,** all of its links are deleted with it
  (`SessionLinkRepository.delete`, called from `AgentRunner.delete_session`).

What this means for the size of the table:

- A session that keeps producing links holds only its links of about the last 2 hours.
- A session that is never used again keeps the links of its last link-producing runs, already
  expired, until the session is deleted. These rows are harmless. They are not shown as links,
  because every read checks `expires_at`.
- One row is about 0.6 KB. An image search adds at most 10 rows, a sampling run adds 1.

---

## Part 2: What was created and changed

### New files

| File | What it holds |
|---|---|
| `data_agent/infra/session_link.py` | `SessionLinkRepository`: creates the table, and `save`, `get_links`, `delete_expired`, `delete` |
| `data_agent/utils/link.py` | `find_link_ids`, `resolve_link_ids`, `get_link_expiry`. No database, text only |
| `tests/infra/test_session_link.py` | Tests of the repository |
| `tests/utils/test_link.py` | Tests of the three helpers |
| `docs/data-agent-session-links-2026-12-07.md` | This document |

### Changed files

| File | Change |
|---|---|
| `common/constants.py` | Two constants: `DEFAULT_LINK_LIFETIME_SECONDS = 7200`, `EXPIRED_LINK_LABEL = "link expired"` |
| `data_agent/schemas/agent.py`, `data_agent/schemas/__init__.py` | New model `SessionLinkInfo` (`link_id`, `url`, `expires_at`): one link on its way into the table |
| `data_agent/infra/__init__.py` | Exports `SessionLinkRepository` |
| `data_agent/utils/__init__.py` | Exports the three helpers |
| `data_agent/app.py` | Builds `SessionLinkRepository` at startup, calls `initialize()`, hands it to `AgentRunner` |
| `data_agent/services/agent_runner.py` | See the next table |
| `tests/services/test_agent_runner.py` | Tests for the functions below |
| `tests/test_app.py` | The startup test knows the new repository |

### `data_agent/services/agent_runner.py` in detail

| Function | Change |
|---|---|
| `__init__` | New argument `session_link` |
| `_get_link_map` | Entries of a link map that are not text are skipped |
| `_save_links` | New. Step 2 of section 1.2 |
| `_resolve_response_links` | New. Step 3 of section 1.2 |
| `_resolve_event_links` | New. Section 1.3 |
| `_get_agent_response` | Calls `_save_links` and `_resolve_response_links` in place of the old one-line replacement |
| `get_session` | Calls `_resolve_event_links` |
| `delete_session` | Also deletes the links of the session |

The pattern for a link ID moved from `agent_runner.py` into `data_agent/utils/link.py`.

### Not changed

- **Frontend.** It already shows whatever text the backend returns.
- **Milvus MCP server.** It keeps returning link IDs and a link map.
- **The prompts.** The LINKS rule is the same.
- **`config.yaml` and the deployment files.** There is no new setting.
- **`docs/architecture.en.md` and `docs/architecture.kr.md`.** They do not mention the new table
  yet.

---

## Part 3: Tests

Run on 2026-12-07 with the whole suite, `python -m pytest tests -q`:

| | Passed | Failed |
|---|---|---|
| Before the change | 187 | 1 |
| After the change | 200 | 1 |

The one failure is `tests/services/test_agent_runner.py::TestAgentRunner::test_run`. It fails the
same way before and after and is not part of this work: it expects `_record_run_error` to be
called once, and the test itself makes it happen twice.

New or extended tests:

| Test file | Tests |
|---|---|
| `tests/utils/test_link.py` | `test_find_link_ids`, `test_resolve_link_ids`, `test_get_link_expiry` |
| `tests/infra/test_session_link.py` | `test_initialize`, `test_save`, `test_get_links`, `test_delete_expired`, `test_delete` |
| `tests/services/test_agent_runner.py` | New: `test_get_link_map`, `test_save_links`, `test_resolve_response_links`, `test_resolve_event_links`, `test_get_agent_response`. Extended: `test_get_session`, `test_delete_session` |
| `tests/test_app.py` | `test_lifespan` and the storage-failure test check the new repository |

The unit tests replace the database with a stand-in, so the SQL was also run once against a real
PostgreSQL 16 on the development PC. Confirmed there:

- the table is created with the seven columns above, and creating it twice is harmless,
- `get_links` returns only live links and only those of the session asked for,
- `delete_expired` for one session removes its expired row and leaves the expired rows of two
  other sessions in place,
- saving the same link ID again replaces `url` and `expires_at` and keeps `created_at`,
- the expiry read from a real-shaped presigned URL is stored as the right moment,
- the framework's own event objects accept the rewritten text and the session answer still turns
  into JSON.

---

## Part 4: Deployment

| Piece | Deployed? |
|---|---|
| Backend image | Yes: build and roll out the usual way |
| Database | No manual step. The backend creates `session_links` at startup, next to `session_run_locks` |
| Frontend, Milvus MCP server, settings | No |

After the new backend is running:

1. **The log of the start** has the line `Session link table is ready: session_links`.
2. **Ask for similar images** with an uploaded image, then click a "View Data" link in the answer.
   **You should see:** the image opens, as before.
3. **Switch to another chat and back,** or reload the page, and click the same link.
   **You should see:** the image opens. Before the change this opened the chat page.
4. **Look at the table,** for example in pgAdmin:

   ```sql
   SELECT user_id, session_id, link_id, created_at, expires_at, expires_at > now() AS live
   FROM session_links
   ORDER BY created_at DESC
   LIMIT 20;
   ```

   **You should see:** one row per link of step 2, with `live` true and `expires_at` about 2 hours
   after `created_at`.
5. **Open the same chat more than 2 hours later.**
   **You should see:** `View Data (link expired)` as plain text where the links were.

**Chats from before the deployment.** Their links were never stored, so their answers show
`View Data (link expired)`. Almost all of those links were past their 2 hours anyway.

## Limits

- **The 2 hours stay.** This work makes a link survive reopening the chat. It does not make it
  live longer. To get the file again after 2 hours the user asks the agent again.
- **The expired text is always English,** also inside an answer written in another language.
- **More than one backend process** can share the table. Nothing in it belongs to one process.
- **If the table cannot be read while a chat is opened,** opening the chat fails with an error,
  the same as when the sessions themselves cannot be read. Both live in the same database.

## Going back

Roll the backend back to the previous image. The table `session_links` can stay. The old code does
not read it. To remove it as well: `DROP TABLE session_links;`.
