# Backlog

## Waiting on teams

- [ ] **rlyfun:** update the on-ledger `claimed_websites` to rlyfun.com (its `radix.json` already
  lists the dApp) and fix `icon_url` (still on rly.fun). Notice until **28 Dec 2026** (14 days after
  the criteria were adopted); without the update the entry is removed and can be added again later.
- [ ] **WOWO:** set a working website (wowoproject.com currently serves a self-signed certificate;
  an x.com profile cannot be verified) and a working `icon_url`. Without a website it is, in its
  current state, a token without its own application (CRITERIA.md §1). Notice until **28 Dec 2026**;
  without a working application by then the entry is removed and can be added again later.

## Open

- [ ] Cloudflare test environment: own account, API token and account ID as repository secrets
  `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID`, then the first pin. Production later in the DAO
  account: only the two secrets change.
- [ ] Wallet change (proposal to both wallet teams): show name, description and icon of directory
  entries from the pinned snapshot instead of loading them live, so nothing outside the pin reaches the
  directory. Today the wallet loads them from the ledger and `image-service.radixdlt.com`.
- [ ] After the first deploy: check that `/list` is served with `Content-Type: application/json`.
- [ ] Production: run the Worker like the wallet's token price service
  (`token-price-service.radixdlt.com`, also a Cloudflare Worker): in the account that holds the
  `radixdlt.com` zone, with `dapps-list.radixdlt.com` attached to the Worker as a custom domain, or
  redirected to it.
- [ ] Migrate this project to the RadixDAO GitHub organisation once it is set up: move the repository,
  then update the links in `index.html`, `CRITERIA.md` and the issue form, the Pages URL and the two
  Cloudflare secrets.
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
- [x] 14 Dec 2026: exceptions (CRITERIA.md §7, `exceptions.json`); Shardspace treated as a tool.
