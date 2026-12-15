"""Pre-check of a dApp request issue (CRITERIA.md §6).

Reads the issue from the GitHub event file, runs the same checks as the weekly scan and writes:
  - a comment for the issue (markdown),
  - outputs for the workflow (result, action, number),
  - when the request passes: the proposed change to list.json in the working tree, plus the
    commit message and pull request title and body.
Nothing here is trusted: the issue text is parsed, validated and only quoted in code spans.

Usage: python tools/request_check.py <event.json> <outdir>
"""
import json
import os
import re
import sys
import unicodedata
from datetime import datetime, timedelta, timezone
from urllib.parse import urlsplit

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scan as SC  # noqa: E402
import validate_list as V  # noqa: E402

FIELDS = {
    "Request": "action",
    "dApp definition address": "address",
    "Website verified with radix.json": "website",
    "dAppCategory": "category",
    "Tags": "tags",
    "Anything else": "notes",
    "Submitted by": "submitted_by",
    "Source": "source",
    "Confirmation": "confirmation",
}
ON_BEHALF = "A maintainer on behalf of the team"
MAINTAINERS = {"OWNER", "MEMBER", "COLLABORATOR"}  # GitHub author_association of the issue author
MAX_SOURCE = 200
ACTIONS = {"Add", "Change", "Remove"}
CATEGORY_NAMES = {"defi": "DeFi", "utility": "Utility", "dao": "DAO", "nft": "NFT", "meme": "Meme"}
MAX_NAME, MAX_TAGS, MAX_TAG = 60, 5, 24
# Names and tags end up in list.json, a commit and a pull request title: letters, digits and plain
# punctuation only, so no markup, mentions or quotes.
SAFE_TEXT = re.compile(r"^[^\W_]([\w .,:&!+()/-]*[\w.!)])?$")


def parse_form(body):
    """Issue forms render as '### <label>' followed by the answer."""
    out, label, lines = {}, None, []
    for line in (body or "").replace("\r\n", "\n").split("\n"):
        if line.startswith("### "):
            if label in FIELDS:
                out[FIELDS[label]] = "\n".join(lines).strip()
            label, lines = line[4:].strip(), []
        else:
            lines.append(line)
    if label in FIELDS:
        out[FIELDS[label]] = "\n".join(lines).strip()
    return {k: ("" if v == "_No response_" else v) for k, v in out.items()}


def clean(text):
    """One line, no control or format characters."""
    text = "".join(c for c in text if unicodedata.category(c)[0] != "C")
    return re.sub(r"\s+", " ", text).strip()


def code(text):
    """Quote untrusted text so it cannot render as markdown, HTML or a mention."""
    return "`" + clean(str(text)).replace("`", "'") + "`"


def origin(url):
    try:
        p = urlsplit(url.strip())
    except ValueError:
        return None
    if p.scheme != "https" or not p.hostname:
        return None
    return "https://" + p.hostname.lower() + (f":{p.port}" if p.port else "")


def read_request(form):
    """Returns (request, problems)."""
    problems = []
    action = form.get("action", "")
    if action not in ACTIONS:
        problems.append("the request type must be Add, Change or Remove")
    address = clean(form.get("address", ""))
    if not (V.ADDRESS.match(address) and V.valid_bech32m(address)):
        problems.append("the dApp definition address is not a valid mainnet account address")
    category = CATEGORY_NAMES.get(clean(form.get("category", "")).lower())
    if action != "Remove" and not category:
        problems.append("dAppCategory must be one of DeFi, Utility, DAO, NFT, Meme")
    tags = [clean(t) for t in form.get("tags", "").split(",")]
    tags = [t for t in tags if t]
    if len(tags) > MAX_TAGS or any(len(t) > MAX_TAG or not SAFE_TEXT.match(t) for t in tags):
        problems.append(f"at most {MAX_TAGS} tags of up to {MAX_TAG} characters each, letters, digits and plain punctuation")
    website = origin(form.get("website", ""))
    if action != "Remove" and not website:
        problems.append("the website must be an https URL")
    if "- [X]" not in form.get("confirmation", "") and "- [x]" not in form.get("confirmation", ""):
        problems.append("the confirmation box is not ticked")
    on_behalf = clean(form.get("submitted_by", "")) == ON_BEHALF
    source = clean(form.get("source", ""))
    if on_behalf and not source:
        problems.append("a maintainer submitting on behalf of the team must name the source (CRITERIA.md §8.2)")
    if len(source) > MAX_SOURCE:
        problems.append(f"the source can have at most {MAX_SOURCE} characters")
    return {"action": action, "name": "", "address": address, "category": category,
            "tags": tags, "website": website, "on_behalf": on_behalf, "source": source}, problems


def ledger_name(md_name):
    """The name for list.json comes from the dApp definition on the ledger, never from the request."""
    name = clean(md_name or "")
    if not name or len(name) > MAX_NAME or not SAFE_TEXT.match(name):
        return None
    return name


def find(doc, address):
    for g in V.GROUPS:
        for i, e in enumerate(doc[g]):
            if e["address"] == address:
                return g, i
    return None, None


def check_ledger(req):
    """The weekly scan's checks (CRITERIA.md §2 and §3), with the maintainers' exceptions."""
    cutoff = (datetime.now(timezone.utc) - timedelta(days=SC.ACTIVE_DAYS)).strftime("%Y-%m-%dT%H:%M:%SZ")
    r = SC.scan_entry({"name": "request", "address": req["address"], "category": "others"}, cutoff)
    table, _ = SC.load_exceptions()
    SC.apply_exceptions(r, table)
    site = next((s for s in r.get("sites", []) if origin(s["origin"]) == req["website"]), None)
    if site is None:
        r["failures"].append(f"{code(req['website'])} is not in the dApp definition's claimed_websites")
    elif not site["verified"]:
        r["failures"].append(f"{code(req['website'])} does not confirm this dApp definition in its radix.json")
    return r


def submitter(req):
    if req["on_behalf"]:
        return f"a maintainer on behalf of the team; source: {code(req['source'])}"
    return "a member of the dApp's team"


def main(event_path, outdir):
    with open(event_path, encoding="utf-8") as f:
        issue = json.load(f)["issue"]
    number = int(issue["number"])
    form = parse_form(issue.get("body"))
    req, problems = read_request(form)
    if req["on_behalf"] and issue.get("author_association") not in MAINTAINERS:
        problems.append("only a maintainer of this repository can submit on behalf of a team")

    with open("list.json", encoding="utf-8") as f:
        doc = json.load(f)
    group, index = find(doc, req["address"]) if not problems else (None, None)
    if not problems:
        if req["action"] == "Add" and group:
            problems.append(f"this dApp is already listed under {group}; use a Change request")
        if req["action"] in ("Change", "Remove") and not group:
            problems.append("this dApp is not listed; use an Add request")

    lines = [f"## Pre-check of this request", ""]
    result, scan = "invalid", None
    if problems:
        lines += ["The request could not be checked:", ""] + [f"- {p}" for p in problems]
        lines += ["", "Please edit the issue; the check runs again on every edit."]
    elif req["action"] == "Remove":
        result = "pass"
        req["name"] = doc[group][index]["name"]
        lines += [f"Removal of {code(doc[group][index]['name'])} (`{req['address']}`, {group}) is proposed for "
                  "the next release. The maintainers decide by merging the pull request."]
    else:
        scan = check_ledger(req)
        md_name = scan.get("md_name")
        req["name"] = ledger_name(md_name) or ""
        if md_name and not req["name"]:
            scan["failures"].append(f"the on-ledger name {code(md_name)} cannot be used in the list: 1 to "
                                    f"{MAX_NAME} characters, letters, digits and plain punctuation")
        result = "fail" if scan["failures"] else "pass"
        lines += [f"| | |", "|---|---|",
                  f"| Request | {req['action']} |",
                  f"| Name (from the ledger) | {code(md_name) if md_name else 'none'} |",
                  f"| Address | `{req['address']}` |",
                  f"| dAppCategory | {req['category']} |",
                  f"| Tags | {', '.join(code(t) for t in req['tags']) or 'none'} |",
                  f"| Submitted by | {submitter(req)} |", ""]
        lines += ["**Websites claimed by the dApp definition**", ""]
        for s in scan.get("sites", []):
            lines.append(f"- {code(s['origin'])}: {'verified both ways' if s['verified'] else 'not verified'} "
                         f"({code(s['status'])})")
        if not scan.get("sites"):
            lines.append("- none")
        lines += ["", f"**Icon:** {code(scan.get('icon', 'no icon_url'))}  ",
                  f"**Components verified both ways:** {scan.get('components', 0)} "
                  f"of {scan.get('components_claimed', 0)} claimed"
                  + (f", last transaction {code((scan.get('component_last_tx') or 'none')[:10])}"
                     if scan.get("components") else ""), ""]
        if scan["failures"]:
            lines += ["**Not met yet** ([criteria](../blob/main/CRITERIA.md)):", ""]
            lines += [f"- {m}" for m in scan["failures"]]
            lines += ["", "Fix these in the dApp definition or on the website, then edit this issue to run "
                      "the check again."]
            if "activity" in scan.get("rules", []):
                lines += ["", "If your dApp is a tool without on-ledger activity of its own (a dashboard, "
                          "explorer or other read-only service), say so in this issue: the maintainers can "
                          "grant an exception from the activity rule (CRITERIA.md §7)."]
        else:
            lines += ["**All technical criteria are met.** The change is proposed for the next release as a pull "
                      "request. Whether a dApp fits the scope (CRITERIA.md §1: services and platforms) is "
                      "decided by the maintainers when they review it."]
        if scan.get("excepted"):
            lines.append("")
        for m in scan.get("excepted", []):
            lines.append(f"- covered by an exception: {m}")

    if result == "pass":
        if req["action"] == "Add":
            doc["others"].append({"name": req["name"], "address": req["address"], "tags": req["tags"],
                                  "category": "others", "dAppCategory": req["category"]})
        elif req["action"] == "Change":
            e = doc[group][index]
            e.update(name=req["name"], dAppCategory=req["category"])
            if req["tags"]:
                e["tags"] = req["tags"]
        else:
            del doc[group][index]
        errors = V.validate(doc)
        if errors:
            result = "invalid"
            lines += ["", "The proposed list would not be valid:", ""] + [f"- {x}" for x in errors]
        else:
            with open("list.json", "w", encoding="utf-8", newline="\n") as f:
                f.write(json.dumps(doc, indent=2, ensure_ascii=False) + "\n")
            title = f"Proposal for the next release: {req['action'].lower()} {clean(req['name'])}"
            with open(os.path.join(outdir, "pr-title.txt"), "w", encoding="utf-8") as f:
                f.write(title)
            with open(os.path.join(outdir, "commit-msg.txt"), "w", encoding="utf-8") as f:
                f.write(f"{title}\n\nFrom request #{number}, pre-check passed.\n")
            with open(os.path.join(outdir, "pr-body.md"), "w", encoding="utf-8") as f:
                f.write(f"Proposed by request #{number}; the pre-check passed (see the issue).\n"
                        f"Submitted by {submitter(req)}.\n\n"
                        "Merge to accept: the change then shows in the weekly scan's diff to the live release "
                        "and goes live with the next release. Close to decline.\n\n"
                        f"Closes #{number}\n")

    lines += ["", "<!-- request-check -->"]
    with open(os.path.join(outdir, "comment.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    with open(os.environ.get("GITHUB_OUTPUT", os.path.join(outdir, "outputs.txt")), "a", encoding="utf-8") as f:
        f.write(f"result={result}\nnumber={number}\n")
    print(f"result={result}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1], sys.argv[2])
