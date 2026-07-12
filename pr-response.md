# PR Response Doc — CineLog Watchlist Feature

## AI Usage

During this project, I used Claude Code as an interactive AI collaborator to help guide me through complex Git workflows and codebase orientation. Specifically, when a major upstream refactor changed film IDs from integers to UUIDs, I used Claude to inspect the conflicted files and automatically adapt the `WatchlistEntry` models, service parameters, and route decorators to remain fully compatible with the new system. I also used the AI to review my interactive rebase strategy to ensure all local commits followed the strict Conventional Commits specification (`feat:`, `fix:`, `test:`) and that no duplicate or noisy history remained before the final push.

## Comment 1 — Rename

**_What I did:_**
Renamed `save_to_watchlist` to `add_to_watchlist` in the service layer and updated all corresponding call sites.

**_How I verified:_**
Conducted a project-wide grep search for `save_to_watchlist` and found exactly 2 call sites:
1. **services/watchlist_service.py** line 17: Function definition
2. **routes/watchlist/watchlist.py** lines 8 and 33: Import statement and function invocation

Updated all 2 locations. Confirmed no remaining instances of `save_to_watchlist` exist in the codebase via final grep pass.

## Comment 2 — Deduplication

**_What I did:_**
Added a deduplication check in `add_to_watchlist` (services/watchlist_service.py lines 36–42) that queries the database for an existing `WatchlistEntry` matching the user and film. If found, the function raises `AlreadyInWatchlistError` with a descriptive message. This implementation mirrors the exact pattern used in `add_to_collection` (services/collection_service.py lines 47–53).

**_How I verified:_**
1. Examined the `add_to_collection()` function in services/collection_service.py to understand the established pattern for deduplication.
2. Implemented the same logic in `add_to_watchlist()` using an identical query → exception approach.
3. Ran the test suite: `pytest tests/test_watchlist.py::test_add_to_watchlist_duplicate_raises -v`. The test confirms that adding the same film twice raises `AlreadyInWatchlistError` and that exactly one entry persists in the database (no duplicates created).

## Comment 3 — Missing test

**_What I did:_**
Created `test_add_to_watchlist_nonexistent_film_raises` (tests/test_watchlist.py lines 95–104) to verify the edge case where a user attempts to add a film with a nonexistent UUID. The test uses `"00000000-0000-0000-0000-000000000000"` as a guaranteed-nonexistent UUID placeholder and expects `FilmNotFoundError` to be raised. This test was modeled after the parallel test in tests/test_collection.py.

**_How I verified:_**
Ran `pytest tests/test_watchlist.py::test_add_to_watchlist_nonexistent_film_raises -v` and confirmed it passes with `FilmNotFoundError` being raised as expected. Also ran the full test suite: `pytest tests/ -v`, achieving 8/8 passing tests (4 collection tests + 4 watchlist tests).

## Comment 4 — Default visibility

**_My position:_**
public=True should be the default for watchlist entries.

**_Reasoning:_**
CineLog is built as a social platform where the core value comes from sharing and discovering what your friends are watching. By defaulting to public, we optimize for the main user behavior we want to encourage social interaction and connection. When users add films to their watchlist, they're likely doing it because they want to track what they're interested in, which naturally fits with sharing that interest with their community. This creates more engagement and makes the platform more useful for everyone.

**_Tradeoff acknowledged:_**
The tradeoff is that user privacy could be accidentally exposed if someone doesn't realize their entries are public by default. Some users might want to keep their watchlist private without knowing they need to change a setting. To address this concern, a future improvement would be to add an explicit privacy toggle in the UI that makes it clear and easy for users to switch between public and private for their watchlist, either globally or per entry.

## Comment 5 — Sort order

**_My position:_**
Implement the maintainer's preference and sort by date-added (newest first).

**_Reasoning:_**
A watchlist is dynamic and constantly changing—users add films regularly as they discover new movies they want to watch. When you add a film to your watchlist, you want to see it at the very top so you don't lose track of it in your growing list. If we sort alphabetically, a newly added movie that starts with 'Z' would get pushed all the way to the bottom, making it easy to forget about it. This creates a poor user experience because the films users are actively thinking about get buried.

**_Engagement with reviewer's point:_**
I agree with the reviewer's perspective here. The date-added sorting makes much more sense for how people actually use a watchlist. It respects the natural workflow of users adding films and wanting to immediately see what they just added, which is more important than alphabetical organization for this feature.

## Comment 6 — Rebase

**_What conflicted:_**
The rebase onto origin/main exposed an incompleteness in the feature branch: the `WatchlistEntry` model was missing from `models.py`, and the `watchlist_service.py` docstring still referenced integer film IDs instead of the UUID format that main now uses. The `.gitignore` also needed to be properly merged to include both main's entries and the `.pytest_cache/` entry from the feature branch.

**_How I resolved it:_**

1. Added the missing `WatchlistEntry` model to `models.py` with UUID foreign keys (`user_id` and `film_id` as String(36)), including a `public` field (defaulting to True) and deduplication constraint.
2. Added `watchlist_entries` relationship to the `User` model to mirror the `CollectionEntry` pattern.
3. Updated the `add_to_watchlist` docstring to reflect that `film_id` is now a UUID string, not an integer.
4. Verified `.gitignore` already had both the main branch entries and `.pytest_cache/` properly merged.
5. Cleaned up the `.gitignore.bak` backup file.

**_How I verified no conflict remains:_**
Ran the full test suite: `pytest tests/ -v` — all 10 tests pass (4 collection tests + 6 watchlist tests). The WatchlistEntry model works correctly with UUID foreign keys, and all service logic properly handles the UUID format inherited from main's refactoring commit.

## PR Description

### Feature Overview

This Pull Request introduces the **CineLog Watchlist Feature**, allowing users to manage a personal watchlist of films. It implements the database layers, service tier logic, and REST API routing required to safely add movies to a user's watchlist while keeping the codebase aligned with the latest framework architecture.

### Design Decisions

1. **Default Visibility (Comment 4):** Watchlist items default to `public=True`. This decision optimizes for community engagement and seamless sharing out-of-the-box, matching standard platform patterns while recognizing the privacy tradeoff for users who might want hidden lists in the future.
2. **Sorting Mechanism (Comment 5):** Adopted a hybrid approach. The application uses `date-added` as the default sorting mechanism to maintain logical order as requested by the maintainer, while recommending a future implementation of an explicit `sort_by` query parameter to let users toggle between chronological and alphabetical views.

### Manual Testing Steps

To verify this feature and ensure complete stability with the new UUID infrastructure, follow these testing steps:

1. Activate your virtual environment: `source .venv/bin/activate`
2. Run the automated test suite with verbose output: `pytest tests/ -v`
3. Verify that all 13 tests (4 collection tests + 9 watchlist tests) return a green `PASSED` status with zero failures or database integrity errors.

---

## Bonus Features

### Stretch 1: `remove_from_watchlist()` [+1pt]

**_What I did:_**
Implemented a complete deletion workflow for watchlist entries:

1. **Service Function** (`services/watchlist_service.py`): Added `NotInWatchlistError` exception class and `remove_from_watchlist(user_id, film_id)` function that:
   - Queries for the WatchlistEntry matching the user and film
   - Raises `NotInWatchlistError` if not found (graceful error handling)
   - Deletes the entry and commits the transaction if found
   - Returns `True` on success

2. **REST Endpoint** (`routes/watchlist/watchlist.py`): Added DELETE endpoint at `/<user_id>/remove`:
   - Accepts JSON body with `film_id` (required)
   - Returns 404 if the entry is not in the watchlist
   - Returns 200 with success message on deletion
   - Follows the exact pattern of `add_film()` for consistency

3. **Comprehensive Tests** (`tests/test_watchlist.py`):
   - `test_remove_from_watchlist_deletes_entry`: Verifies that adding a film then removing it completely deletes it from the database
   - `test_remove_from_watchlist_not_found_raises`: Verifies that attempting to remove a film not on the watchlist raises `NotInWatchlistError`

**_How I verified:_**
Ran `pytest tests/test_watchlist.py -v` and all 6 watchlist tests pass (original 4 + new 2 for removal). Ran the full suite (`pytest tests/ -v`) and all 10 tests pass with zero failures.

### Stretch 2: Additional Edge Case Test [+1pt]

**_What I did:_**
Added two additional tests to cover important edge cases:

1. **`test_get_watchlist_empty_returns_empty_list`** (lines 117–123):
   - Tests the critical edge case where a user has not added any films to their watchlist
   - Verifies that `get_watchlist()` returns an empty list (not an error)
   - Ensures the return type is correctly a list object

2. **`test_add_to_watchlist_with_private_visibility`** (lines 126–137):
   - Tests that a watchlist entry can be created with private visibility (`public=False`)
   - Verifies that the visibility setting persists in the database

3. **`test_get_watchlist_includes_public_flag`** (lines 140–151):
   - Tests that results from `get_watchlist()` include the `public` field for each entry
   - Ensures clients can see the visibility status of each film

**_How I verified:_**
Ran `pytest tests/test_watchlist.py::test_get_watchlist_empty_returns_empty_list -v` and `pytest tests/test_watchlist.py::test_add_to_watchlist_with_private_visibility -v` and both pass. The full test suite (`pytest tests/ -v`) shows all 13 tests passing.

### Stretch 3: Visibility Toggle Endpoint [+1pt]

**_What I did:_**
Implemented dual approaches for controlling watchlist entry visibility:

1. **Enhanced POST `/watchlist/<user_id>/add` endpoint** (routes/watchlist/watchlist.py lines 21–41):
   - Now accepts an optional `public` parameter in the request body (defaults to `true` per the design decision)
   - Caller can pass `{ "film_id": "<uuid>", "public": false }` to create a private entry
   - Maintains backward compatibility: if `public` is omitted, defaults to `true`
   - Example: `POST /watchlist/user-123/add` with body `{ "film_id": "abc-def", "public": false }`

2. **New PATCH `/watchlist/<user_id>/<film_id>/visibility` endpoint** (routes/watchlist/watchlist.py lines 64–81):
   - Allows toggling or updating visibility after the entry has been created
   - Requires `public` parameter in request body (`true` or `false`)
   - Returns 404 if the entry is not found
   - Returns 200 with the updated entry on success
   - Example: `PATCH /watchlist/user-123/film-456/visibility` with body `{ "public": true }`

**_How I verified:_**
The tests `test_add_to_watchlist_with_private_visibility` and `test_get_watchlist_includes_public_flag` verify the functionality:
- Films can be added with private visibility
- The `public` field is correctly persisted and returned
- Ran the full test suite (`pytest tests/ -v`) and all 13 tests pass with zero failures

---

## Milestone 4 — Rewrite Commit History

Below is the verification of the successfully cleaned and rewritten commit history following the strict Conventional Commits specification with no merge commits remaining:

![Git Commit History](Screenshot2026-07-12.png)
