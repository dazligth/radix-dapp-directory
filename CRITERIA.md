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

**Size.** The directory lists at most **50** entries, so that it stays easy to use in the wallet.
The limit is set in agreement with the wallet maintainers and can change with them. When the
directory is full, a new entry is added only when another one leaves; the maintainers decide by
these criteria and the code of honour (§8). The validation (`tools/validate_list.py`) rejects a list
with more entries.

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

The dApp has at least one component with a user transaction in the last 12 months. A component
counts only if it is **verified both ways**: the dApp definition lists it in `claimed_entities`, and
the component's own `dapp_definition` metadata points back to the dApp definition. A dApp without
such a component, or whose components saw no transaction in that time, does not meet this rule.
Tools without on-ledger activity of their own can be listed only with an exception (§7).

The dashboard shows a usage figure for every dApp with components verified both ways: user
transactions on those components in the last 30 days. The figure is an indication of use, not a
criterion.

## 4. Highlighted

"Highlighted" is reserved for a small number of maintained, widely used services that meet every
requirement above. The maintainers decide which ones. The reason for every highlight is recorded in
[`highlights.json`](highlights.json) with the evidence it rests on (§8); the dashboard shows it on
the entry. A highlighted entry without a recorded reason fails validation.

## 5. Removal and re-admission

- An entry that stops meeting the requirements gets a notice and **14 days** to fix it, for
  example by updating its on-ledger metadata or its `radix.json`.
- If nothing changes, it is removed.
- If the team announces that it shuts the dApp down, the entry is removed with the next release,
  without the 14 days.
- Removal is not permanent: a dApp can be added again as soon as it meets the criteria.

## 6. How to request a change

Open an issue with the
[**dApp request** form](https://github.com/dazligth/radix-dapp-directory/issues/new?template=dapp-request.yml):
one request per dApp, made by its team, with the dApp definition address. A maintainer can submit a
request on behalf of a team that asked elsewhere, for example in a chat; the request then names
that source (§8.2).

A pre-check runs on every new or edited request and comments the result of the technical checks
(§2, §3). The name in the directory is always taken from the dApp definition on the ledger, never
from the request; later changes on the ledger show in the weekly scan and are taken over by the
maintainers.

A request that passes becomes a pull request that proposes the change to `list.json` for the next
release. The maintainers decide: they check the scope (§1) and merge or close the pull request.
Merged changes show in the weekly scan's diff to the live release and go live with the next release
(see README).

## 7. Exceptions

The checks in §2 and §3 run automatically and only see the ledger and the websites. Where a rule
does not fit a dApp, the maintainers can grant an exception from that one rule.

**When an exception is granted.** All of these must hold:

1. The dApp is in scope (§1) and meets every other requirement.
2. The rule does not fit the kind of dApp, and its team cannot meet it by fixing something.
3. The maintainers agree on the reason and can write it down in one or two sentences.

The typical case is a **tool**: a dashboard, explorer, portal or other mostly read-only service.
Using it leaves no trace on the ledger, so it cannot show activity (§3): it claims no components,
or the components it claims are not meant to see regular transactions. A tool gets an exception
from the activity rule only explicitly, entry by entry, and is then judged by its verified and
maintained website (§2.2).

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

## 8. Code of honour for maintainers

These rules bind the maintainers in every decision about the directory: additions, removals,
highlights and exceptions. They also give dApp teams the grounds on which a decision can be asked
for or challenged.

1. **Same facts, same decision.** Before deciding a case, the maintainers look at every entry in
   the same situation and decide them alike. Where they decide differently, they write down why.
2. **Reasons in writing, with a section.** Every decision names the section of these criteria it
   rests on. A request or proposal is declined only with a comment that names the criterion it
   does not meet. Highlights (`highlights.json`) and exceptions (`exceptions.json`) keep their
   reason in this repository.
3. **The dApp, not the person.** Decisions rest on what the dApp does and how it meets these
   criteria, not on who runs it, their reputation or their role in the community.
4. **Conflicts of interest.** A maintainer with a tie to a dApp (team member, investor, paid work,
   close personal tie) says so and takes no part in the decision about it.
5. **Evidence over assumptions.** A reason states what was checked: ledger data, website, scan.
   Where it rests on an assumption that cannot be measured, it says so.
6. **Open to objections.** The list, the criteria and the decisions are presented to the community.
   Objections and additions get a written answer and can change a decision.

## 9. Disclaimer and risk notices

Being listed is not an endorsement and not a security audit. Every dApp is used at the user's own
risk: any smart contract can contain bugs, and assets can be lost when something goes wrong, in
wallets and multisig tools too. The dashboard states this once for all entries.

A risk notice on a single entry is the exception. The maintainers record one in
[`notices.json`](notices.json) only for a special risk that goes beyond these general risks and
that they have evidence for (§8.5), with its source: for example keys held by the operator that
can move users' assets, as shown by the ledger, the code or the team's own statements. A general
risk, a missing audit or a mere suspicion is not a reason for a notice.

A notice stays as long as the risk exists; it has no expiry. It is withdrawn when the evidence
shows that the risk is gone, for example when the operator key is moved to a multisig or the role
is removed. A notice is information for users, not a reason for removal; a trust assumption that
the team hides or denies is a matter for §1 (anything that misleads users).
