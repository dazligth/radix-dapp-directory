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

Checked automatically every week (`tools/scan.py`) and before every pin (`tools/validate_list.py`):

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
the change to `list.json` for the next pin. The maintainers decide: they check the scope (§1) and
merge or close the pull request. Merged changes show in the weekly scan's diff to the last pin and go
live with the next pin (see README).

## 7. Exceptions

Where a rule does not fit a dApp, the maintainers can grant an exception. Every exception is recorded
in [`exceptions.json`](exceptions.json) with the dApp, the rule it covers (`metadata`, `website`,
`icon` or `activity`), the reason, the date of the decision and a review date at most one year
later. The weekly scan lists applied exceptions in its report; once the review date has passed, the
finding counts again. Exceptions never cover the scope rule (§1) or a list entry the wallets cannot
decode (§2.4).
