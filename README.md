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
| `dashboard/template.html` | The curation dashboard (GitHub Pages): live release and the diff to the next release |
| `review/2026-12-12.html` | The review of 12 Dec 2026: evidence and a decision per entry (archived) |
| `list.json` | The curated list: the single source for what goes live |
| `CRITERIA.md` | Inclusion criteria (adopted 14 Dec 2026) |
| `exceptions.json` | Exceptions to single rules, with reason and date of the decision (CRITERIA.md §7) |
| `highlights.json` | The reason and evidence for every highlighted entry (CRITERIA.md §4, §8) |
| `notices.json` | Risk notices: special risks with evidence, shown on the dashboard (CRITERIA.md §9) |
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
| `tools/scan.py` | Weekly check against the inclusion criteria and the live release |
| `tools/snapshot.py` | Records the on-ledger state, icons and website verification of every entry |
| `tools/pin.py` | Creates a release: snapshot, commit and tag |
| `tools/request_check.py` | Pre-check of a dApp request issue; prepares the proposal |
| `tools/build_dashboard.py` | Builds the dashboard from the live release, the scan and the open proposals |
| `tools/build_public.py` | Builds the Worker assets for a release, including `iconUrl` |
| `snapshots/<tag>/` | Snapshot taken with each release (`manifest.json`, icons as the wallet shows them) |
| `.github/workflows/` | Validation, weekly scan and deployment of a release |
| `.github/dependabot.yml` | Weekly update proposals for the pinned Actions and npm packages |
| `wrangler.jsonc`, `worker/_headers` | Cloudflare Worker that serves the pinned list |
| `package.json`, `package-lock.json` | Deploy tooling: Wrangler at an exact version, locked with hashes |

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
2. **Release.** A release is a git tag `vYYYY.MM.DD` (internally also called a pin).
   `python tools/pin.py v2026.12.14` validates `list.json`, takes a snapshot into
   `snapshots/v2026.12.14/`, commits it and sets the tag. `git push origin main v2026.12.14`
   deploys it: `deploy.yml` refuses the release unless its snapshot matches `list.json` and it is the
   newest release. Only the newest release is live.
3. **Endpoint.** The Worker serves the released list at `/list` (as the wallet requests it) and
   `/list.json`, the pinned icons at `/icons/<sha256>.<ext>`, the snapshot at
   `/snapshot/manifest.json` and the live release at `/version.json`. It serves static files only, which
   Cloudflare does not charge for, also on the free plan. `dapps-list.radixdlt.com` is to point there.
4. **Weekly scan.** Every Monday `weekly-scan.yml` checks all entries against
   [CRITERIA.md](CRITERIA.md) and compares with the live release: changes to `list.json` since the release,
   and drift of on-ledger metadata, icon bytes and website verification against the release's snapshot.
   The report is always shown in the run summary. On a failing entry or any drift it opens an issue
   labelled `scan`. There is only ever one open: later runs comment on it only when the findings
   differ from the last report (a fingerprint of failing entries and rules, list changes and drift,
   kept as a hidden marker in the report), and the issue is closed once everything passes again.
   The maintainers review it, give notice where needed and create a new release.
5. **Dashboard.** [The GitHub Pages site](https://dazligth.github.io/radix-dapp-directory/) shows
   the live release and, marked in the same view, what would change with the next release: changes merged
   into `list.json`, entries failing the criteria (they would be removed), on-ledger drift and open
   proposals. A toggle shows the live release alone. `dashboard.yml` rebuilds it on every push to `main`,
   daily, after each request and when a pull request is closed.
6. **Requests.** dApp teams use the [**dApp request** form](https://github.com/dazligth/radix-dapp-directory/issues/new?template=dapp-request.yml)
   (also linked from the dashboard). `request.yml` pre-checks every new or edited request with the weekly scan's checks and
   comments the result. When it passes, it opens a pull request labelled `proposal` that changes
   `list.json`: the proposal for the next release. When it fails, the issue is labelled `needs-work` and an
   open proposal is closed. The maintainers decide by merging or closing; the weekly scan report lists
   the open proposals. The name for `list.json` always comes from the ledger. A maintainer can
   submit on behalf of a team (with the source); the pre-check accepts that only from a maintainer
   of this repository. A tool that fails only the activity rule needs an exception first: add it to
   `exceptions.json` in a commit, then edit the issue to run the pre-check again.

### Served list format

The served list is `list.json` plus one optional field per entry:

```json
{ "name": "...", "address": "account_rdx1...", "tags": ["..."], "category": "others",
  "dAppCategory": "Utility",
  "iconUrl": "https://<worker>/icons/<sha256>.png" }
```

`iconUrl` points to the icon recorded with the release: fetched through the wallet's image service at
256x256 (the size Android requests; the service does not upscale smaller images). Entries whose icon
does not load at release time have no `iconUrl`. The field is backward compatible: the iOS wallet decodes
only `name`, `address`, `tags` and `dAppCategory`, and the Android wallet parses with
`ignoreUnknownKeys = true`. The base URL comes from the repository variable `PUBLIC_BASE_URL`.

### What a release controls, and what it does not

The wallet reads only the addresses (plus name, tags and category) from the list. For every address
it loads name, description and `icon_url` live from the ledger, and the icon through the image
service `image-service.radixdlt.com`, which converts SVG to PNG. A dApp team can therefore change what
the wallet shows at any time, without a new release. The snapshot does not prevent that: it records the
state at release time so that every later change is detected by the weekly scan and can be answered by
removing the entry. Once the wallets read `iconUrl`, the directory shows the pinned icon instead of
the live one (see BACKLOG.md).

## Pinned dependencies

Everything the workflows pull from outside this repository is pinned to an exact version, so a run
never picks up a release nobody has looked at:

- GitHub Actions by full commit SHA, with the release tag as a comment.
- Runner image `ubuntu-24.04`, Python `3.12.16`, Node.js `24.24.0`.
- Wrangler `4.173.1` and all its dependencies through `package-lock.json`, installed with `npm ci`.
- The Worker's `compatibility_date` in `wrangler.jsonc`.
- The Python tools use the standard library only.

Updating a dependency is a deliberate change: bump the pin in a commit of its own, then create a new
release of the list so the deploy runs with it. Dependabot (`.github/dependabot.yml`) proposes updates for
the Actions and npm as weekly pull requests, at least seven days after a release; it merges nothing.
The runner image, the Python and Node.js versions and the `compatibility_date` are bumped by hand.

## How the wallet reads the list

- Both apps hard-code the URL (iOS `DAppsDirectoryClient+Live.swift`, Android `DAppDirectoryRepository.kt`).
- Fields read: `name`, `address`, `tags`, `dAppCategory`. Neither wallet reads `category`.
- iOS decodes the whole list in one go: a single broken entry takes down the entire directory.
- `dAppCategory` knows defi, utility, dao, nft and meme; anything else becomes "other".
- Icons and descriptions come from the dApp definition's on-ledger metadata, not from the list. The wallet loads `icon_url` through `image-service.radixdlt.com` (SVG converted to PNG); the review page does the same, so a missing logo there means a missing logo in the wallet.
