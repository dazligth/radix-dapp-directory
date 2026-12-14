# Backlog

## Waiting on teams

- [ ] **rlyfun:** update the on-ledger `claimed_websites` to rlyfun.com (its `radix.json` already
  lists the dApp) and fix `icon_url` (still on rly.fun). If the update does not arrive within the
  14-day notice (CRITERIA.md §5), the entry is removed; it can be added again later.
- [ ] **WOWO:** set a working website (wowoproject.com currently serves a self-signed certificate;
  an x.com profile cannot be verified) and a working `icon_url`. If the update does not arrive within
  the 14-day notice (CRITERIA.md §5), the entry is removed; it can be added again later.

## Open

- [ ] **Shardspace** (highlighted) fails CRITERIA.md §3: no component transaction since 7 Jun 2025.
  Ask the team whether new launches run on components that are not in `claimed_entities`; otherwise
  the 14-day notice applies.
- [ ] **WOWO** fails the scope rule (CRITERIA.md §1) as a meme token without its own application,
  independent of the website update. Maintainer decision pending.
- [ ] Cloudflare test environment: own account, API token and account ID as repository secrets
  `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID`, then the first pin. Production later in the DAO
  account: only the two secrets change.
- [ ] Wallet change (proposal to both wallet teams): show name, description and icon of directory
  entries from the pinned snapshot instead of loading them live, so nothing outside the pin reaches the
  directory. Today the wallet loads them from the ledger and `image-service.radixdlt.com`.
- [ ] After the first deploy: check that `/list` is served with `Content-Type: application/json`.
- [ ] Redirect `dapps-list.radixdlt.com` to the Worker. The `radixdlt.com` zone is on Cloudflare; whoever
  holds it must add the redirect (or attach the hostname to the Worker if the zone is in the same
  account).
- [ ] Turn the review page into a dashboard that shows the live pin, `list.json` and the latest scan.

## Done

- [x] 12 Dec 2026: review of all 41 entries, decisions recorded on the review page.
- [x] 12 Dec 2026: added Wallet Agent AI and Genkipool Radix Community.
- [x] 14 Dec 2026: Hookah moved to its new dApp definition.
- [x] 14 Dec 2026: added Lemonex.
- [x] 14 Dec 2026: Radix Dashboard replaced by RadixScan (dashboard.radixdlt.com redirects there).
- [x] 14 Dec 2026: CaviarNine removed; the team has started winding it down.
- [x] 14 Dec 2026: inclusion criteria adopted ([CRITERIA.md](CRITERIA.md)).
- [x] 14 Dec 2026: `list.json` in the repository, schema check, weekly scan and deploy workflow.
- [x] 14 Dec 2026: pins with snapshot (`tools/pin.py`); the weekly scan shows the diff to the last pin.
