---
name: "Site blocked / CAPTCHA"
about: "403/429 blocks, CAPTCHAs, bot checks, access denial."
title: "[Blocked]: "
labels: bug, blocked, scraper
assignees: ""
---

## Target / Source

## Affected URL(s)

## Symptom
- [ ] CAPTCHA shown
- [ ] HTTP 403 Forbidden
- [ ] HTTP 429 Too Many Requests
- [ ] Other 4xx
- [ ] Redirect to bot-check page
- [ ] Content replaced / empty response
- [ ] IP blocked / banned message
- [ ] Other: <!-- fill in -->

## What request triggers it?
<!-- Command(s), frequency, concurrency, endpoint/page type -->
- Command:
- Concurrency:
- Approx request rate:
- Endpoint/page type:

## Evidence (sanitized)
<!-- Status codes, response headers (NO cookies), snippets, screenshot (no personal data) -->

## Mitigations tried (optional)
- [ ] Reduced concurrency
- [ ] Added retries/backoff
- [ ] Slower rate limit
- [ ] Rotated user-agent
- [ ] Proxy/VPN changes (describe)
- [ ] Other: <!-- fill in -->

## Environment
- OS:
- Python:
- Commit:
- Where running (local/CI/server):
- IP type (home/cloud/VPN) (optional):

> Do not include secrets (cookies, auth headers, credentials).