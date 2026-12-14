# Radix Wallet dApp directory review

The Radix Wallet loads its dApp directory from `https://dapps-list.radixdlt.com/list`.
This repository reviews that list and works towards a curated, openly maintained version.

**Review page:** https://dazligth.github.io/radix-dapp-directory/

## What was checked (12 Dec 2026)

For each of the 41 entries:

- **Website:** every origin in the dApp definition's `claimed_websites` was requested over HTTPS,
  including `/.well-known/radix.json`. "Verified" means the site answers and its `radix.json`
  lists exactly this dApp definition.
- **Component transactions 2026:** distinct user transactions since 1 Jan 2026 touching one of the
  claimed components (`claimed_entities`).
- **Operator activity:** transactions with an owner method call on the dApp definition account.
- **Definition account total:** every transaction touching the account (includes airdrops and spam).

Counts are capped (500 per component, 2,000 per definition account, 100 for operator transactions);
a "+" means "at least". All data comes from the public mainnet Gateway API.

## Proposed new entries

| Name | dApp definition |
|---|---|
| Wallet Agent AI | `account_rdx12x0tunkp3gw94cfer06a067sf87xzrntdnzsxtkfk4hkz6xwj0jh98` |
| Genkipool Radix Community | `account_rdx1283533slsjtx5r5efdj8c9864vsrg3p3vrw9cr25qyq8f0adlvvuc7` |
| Lemonex | `account_rdx128q5mxhe3tj8zg2d2wzkpgavnq03z50swfar3vqjss3aaw57lvjd80` |

All are verified both ways (`radix.json` and `claimed_websites`).

## Contents

| Path | What it is |
|---|---|
| `index.html` | The review page: evidence and a suggestion per entry, plus the resulting `list.json` |
| `list.json` | The curated list: the single source for what goes live |
| `CRITERIA.md` | Inclusion criteria (adopted 14 Dec 2026) |
| `BACKLOG.md` | Open tasks for this project |
| `data/list-2026-12-12.json` | Snapshot of the list served by the endpoint on 12 Dec 2026 |
| `data/audit-2026-12-12.json` | Raw measurement results |
| `data/new-dapps-2026-12-12.json` | Measurement results for the two proposed new dApps |
| `data/hookah-2026-12-14.json` | Measurement results for Hookah's new dApp definition (replaces the old address) |
| `data/lemonex-2026-12-14.json` | Measurement results for Lemonex |
| `data/radixscan-2026-12-14.json` | Measurement results for RadixScan, which replaces Radix Dashboard |
| `tools/audit.py` | Metadata, website and activity checks against the Gateway API |
| `tools/repair.py` | Re-runs failed Gateway queries and merges the results |
| `tools/owner.py` | Adds operator activity (owner method calls) |
| `tools/icon_check.py` | Checks each `icon_url` through the wallet's image service |
| `tools/validate_list.py` | Rejects a `list.json` the wallets cannot decode |
| `tools/scan.py` | Weekly check of every entry against the inclusion criteria |
| `.github/workflows/` | Validation, weekly scan and deployment of a pin |
| `wrangler.jsonc`, `worker/_headers` | Cloudflare Worker that serves the pinned list |

Run with Python 3.10+, standard library only:

```
python tools/audit.py data/list-2026-12-12.json data/audit.json
python tools/repair.py data/audit.json tools
python tools/owner.py data/audit.json tools
python tools/icon_check.py data/audit.json data/new-dapps-2026-12-12.json
python tools/validate_list.py list.json
python tools/scan.py list.json scan.json scan-report.md
```

## How the list goes live

1. **Changes only through this repository.** `list.json` is edited by a commit or pull request;
   `validate.yml` checks it on every push.
2. **Weekly scan.** Every Monday `weekly-scan.yml` checks all entries against
   [CRITERIA.md](CRITERIA.md). If an entry fails, it opens an issue labelled `scan` (or comments on
   the open one). The maintainers review the finding, give the team notice and, after 14 days,
   update `list.json`.
3. **Pin.** A tag `vYYYY.MM.DD` (`.N` for a second pin on the same day) pins the current state:
   `git tag v2026.12.14 && git push origin v2026.12.14`. `deploy.yml` validates the list and deploys
   it to the Cloudflare Worker. Only the newest pin goes live; an older tag is refused.
4. **Endpoint.** The Worker serves the list at `/list` (as the wallet requests it) and `/list.json`,
   plus `/version.json` with the live pin. `dapps-list.radixdlt.com` is to be redirected there.

Requests from dApp teams use the **dApp request** issue form.

## How the wallet reads the list

- Both apps hard-code the URL (iOS `DAppsDirectoryClient+Live.swift`, Android `DAppDirectoryRepository.kt`).
- Fields read: `name`, `address`, `tags`, `dAppCategory`. Neither wallet reads `category`.
- iOS decodes the whole list in one go: a single broken entry takes down the entire directory.
- `dAppCategory` knows defi, utility, dao, nft and meme; anything else becomes "other".
- Icons and descriptions come from the dApp definition's on-ledger metadata, not from the list. The wallet loads `icon_url` through `image-service.radixdlt.com` (SVG converted to PNG); the review page does the same, so a missing logo there means a missing logo in the wallet.
