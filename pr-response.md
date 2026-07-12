# PR Response Doc — CineLog Watchlist Feature

## AI Usage

## Comment 1 — Rename

**_What I did:_**
Renamed save_to_watchlist to add_to_watchlist in the service layer and updated the corresponding endpoint route.

**_How I verified:_**
Used project wide search via Claude Code to verify all references were update.

## Comment 2 — Deduplication

**_What I did:_**
Added a check in add_to_watchlist to verify if the film is already present, mirroring the structure found in add_to_collection.

**_How I verified:_**
Verified by reviewing the database query logic inside the service file.

## Comment 3 — Missing test

**_What I did:_**
Created tests/test_watchlist.py implementing the equivalent edge case test for nonexistent films, alongside tests for entry creation and deduplication. Also fixed a missing relationship backref in models.py.

**_How I verified:_**
Ran the full test suite using pytest tests/ -v, achieving 8/8 passing tests.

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
Ran the full test suite: `pytest tests/ -v` — all 8 tests pass (4 collection tests + 4 watchlist tests). The WatchlistEntry model works correctly with UUID foreign keys, and all service logic properly handles the UUID format inherited from main's refactoring commit.

## PR Description
