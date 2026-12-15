# Inclusion criteria

Status: **adopted on 14 Dec 2026.** These rules decide which dApps appear in the Radix Wallet
directory.

## 1. What belongs in the directory

The directory lists **services and platforms**: applications that people use with the Radix Wallet.

In scope, for example:

- DEXs, aggregators, lending, staking and other DeFi applications
- Launchpads and NFT marketplaces
- Games, prediction markets, auctions
- Dashboards, explorers and tools
- DAOs with their own governance application

Out of scope:

- Pure NFT collections. A collection belongs on a marketplace, not in the directory.
- Pure tokens and meme coins without an application of their own
- Personal pages, link lists and social media profiles
- Testnet-only projects and announcements without a live mainnet product
- Anything that imitates another project or misleads users

## 2. Technical requirements

Checked automatically every week (`tools/scan.py`) and before every release (`tools/validate_list.py`):

1. The address is a **dApp definition** on mainnet (`account_type` = `dapp definition`) with a
   `name`, a `description` and an `icon_url`.
2. At least one claimed website answers over HTTPS and is **verified both ways**: its
   `/.well-known/radix.json` lists the dApp definition, and the dApp definition lists the website in
   `claimed_websites`.
3. The `icon_url` loads through the wallet's image service (`image-service.radixdlt.com`).
   Without it the wallet shows no icon.
4. The entry has valid `name`, `address`, `tags` and a `dAppCategory` the wallet knows:
   defi, utility, dao, nft or meme. One malformed entry can break the directory on iOS.

## 3. Signs of life

- dApps with their own components: at least one component transaction in the last 12 months.
- Tools without components (dashboards, explorers): the verified website is enough, as long as it
  is maintained.

The scan cannot tell a tool from other dApps. It applies the activity check to every dApp definition
that claims components. A tool whose claimed components are not meant to see regular transactions
fails that check although it is maintained; such a case needs an exception (§7).

Use of a read-only tool leaves no trace on the ledger, so there is no on-ledger measure of whether
it is used. The dashboard shows a usage figure (user transactions on the claimed components in the
last 30 days) for dApps with their own components. The figure is an indication of use, not a
criterion.

## 4. Highlighted

"Highlighted" is reserved for a small number of maintained, widely used services that meet every
requirement above. The maintainers decide which ones.

## 5. Removal and re-admission

- An entry that stops meeting the requirements gets a notice and **14 days** to fix it, for
  example by updating its on-ledger metadata or its `radix.json`.
- If nothing changes, it is removed.
- Removal is not permanent: a dApp can be added again as soon as it meets the criteria.

## 6. How to request a change

Open an issue with the [**dApp request** form](https://github.com/dazligth/radix-dapp-directory/issues/new?template=dapp-request.yml): one request per dApp, made by its team,
with the dApp definition address. A pre-check runs on every new or edited request and comments the
result of the technical checks (§2, §3). A request that passes becomes a pull request that proposes
the change to `list.json` for the next release. The maintainers decide: they check the scope (§1) and
merge or close the pull request. Merged changes show in the weekly scan's diff to the live release and go
live with the next release (see README).

## 7. Exceptions

The checks in §2 and §3 run automatically and only see the ledger and the websites. Where a check
gives the wrong answer for a dApp, the maintainers can grant an exception from that one rule.

**When an exception is granted.** All of these must hold:

1. The dApp is in scope (§1) and meets every other requirement.
2. The finding comes from a limit of the automatic check, not from a problem the dApp's team can
   fix. Example: a tool that claims components which are not meant to see regular transactions
   fails the activity check (§3) although its website is verified and maintained.
3. The maintainers agree on the reason and can write it down in one or two sentences.

A finding the team can fix (missing metadata, an unverified website, a broken icon) gets the notice
in §5, not an exception.

**What is never excepted.** The scope rule (§1) and a list entry the wallets cannot decode (§2.4).

**How to ask for one.** The dApp's team explains the reason in its request (§6) or in a reply to a
removal notice (§5). Maintainers can also grant one on their own when they see the case in the
weekly scan.

**How it is recorded.** Every exception is an entry in [`exceptions.json`](exceptions.json) with the
dApp, the rule it covers (`metadata`, `website`, `icon` or `activity`), the reason and the date of the
decision. The entry is committed to this repository, so the decision and its date stay in the
history. The weekly scan and the request pre-check name the exceptions they applied, with their
reasons; the dashboard shows them in a collapsed note on the entry.

**When it ends.** An exception has no expiry date: the weekly scan checks every entry against all
other rules anyway. If an entry with an exception fails another rule, the scan report and the
dashboard name that finding and propose to withdraw the exception. The maintainers decide; a
withdrawn exception is removed from `exceptions.json` and the entry is handled like any other
failing entry (§5). An exception also ends when the reason no longer holds.
