# Commit Examples

Use these as patterns, adapting the scope and detail to the repository.

## Features and Fixes

```text
feat(validation): add domain whitelist to URL validator

Accept only approved domains and reject unsafe schemes:
- Domain whitelist enforcement
- Dangerous-scheme blocking
- URL parsing with embedded credentials handling

Fixes #31
```

```text
fix(auth): use constant-time API key comparison

Replace direct string equality to avoid timing attacks during API-key
validation.
```

```text
fix(download): retry transient video fetch failures

Retry transient network failures with exponential backoff:
- At most three attempts, delayed by 2, 4, and 8 seconds
- Retry timeouts, connection failures, and 5xx responses

Fixes #82
```

## Refactoring, Tests, and Performance

```text
refactor(template): consolidate filename sanitization logic

Move shared sanitization into helper methods:
- Path-traversal prevention
- Special-character removal
- Windows reserved-name handling
```

```text
test(validation): add parametrized URL validation cases

Cover valid URL formats, invalid domains, malformed URLs, and edge
cases.
```

```text
perf(cache): implement LRU eviction for metadata cache

Replace the dictionary cache with LRU eviction to prevent unbounded
memory growth in long-running workers.
```

## Repository-Specific Types

```text
security(cookie): verify cookie file integrity before use

Verify cookie-file checksums before use to prevent loading tampered
files.
```

```text
deps: update yt-dlp to 2024.12.06

Update yt-dlp to pick up throttling detection fixes and new platform
support.
```

```text
ci(github): add security scanning to pull request workflow

Run Bandit on Python files and fail on high-severity findings.
```

## Trailers, Breaking Changes, and Reverts

```text
fix(auth): resolve session and token refresh races

Fix expiry handling and serialize token refreshes.

Fixes #101
Fixes #103
Co-authored-by: Bob <bob@example.com>
```

```text
feat(api)!: remove deprecated v1 endpoints

BREAKING CHANGE: Clients must use /api/v2 endpoints.
```

```text
revert: feat(api): add video metadata endpoint

This reverts commit abc123def456.
Reason: Caused a production performance regression.
```
