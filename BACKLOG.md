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

- [ ] Wallet change, proposed to the wallet maintainers: for directory entries, show the icon from
  the served list's `iconUrl` (the pinned icon on the Worker) and fall back to the on-ledger
  `icon_url` when it is missing. The served list already carries `iconUrl`; the change is additive and
  backward compatible.
- [ ] Production: free of charge. A Worker that serves static files only costs nothing, also on the
  free plan. Run it in the account that holds the `radixdlt.com` zone, with `dapps-list.radixdlt.com`
  attached as a custom domain, or redirect that hostname to it. Moving there changes the two
  Cloudflare secrets and `PUBLIC_BASE_URL`. Check whether the wallet's token price
  service (`token-price-service.radixdlt.com`) already runs that way.
- [ ] Migrate this project to the RadixDAO GitHub organisation once it is set up: move the repository,
  then update the links in `dashboard/template.html` (incl. the request button), `tools/request_check.py`, `CRITERIA.md`, `README.md` and the issue form, the Pages URL and the two
  Cloudflare secrets.
- [ ] Usage figure for aggregators: Astrolescent routes its orders through DEX pools, so the census
  counts most of its volume at the DEXs, and its own figure stops at the 1000 cap. Find where its
  swap fees go on the ledger and measure those as an indication of use (CRITERIA.md §3); its
  on-ramp from other chains to native XRD charges no fee and stays unmeasured. Consider a higher cap
  for the ranking on the dashboard.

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
- [x] 14 Dec 2026: pinned icons at 256x256 served by the Worker; served list carries `iconUrl`.
- [x] 14 Dec 2026: Cloudflare test environment live at
  https://radix-dapp-directory.dazligth.workers.dev (first pin `v2026.12.14.1`). `/list` is served as
  `application/json`, matches `list.json`, and its 15 `iconUrl` icons load and match their hashes.
  Pin `v2026.12.14` was not deployed: the action's default Wrangler 3.90 cannot deploy an
  assets-only Worker, so Wrangler is now pinned to 4.173.1.
- [x] 14 Dec 2026: request button on the review page; requests are pre-checked automatically and, when
  they pass, become a pull request proposing the change for the next pin.
- [x] 14 Dec 2026: weekly scan comments only when its findings change and closes its issue when all pass;
  Dependabot for the pinned Actions and npm packages.
- [x] 14 Dec 2026: the Pages site is now the curation dashboard (live pin, diff to the next pin, open
  proposals); the review of 12 Dec 2026 moved to `review/2026-12-12.html`.
