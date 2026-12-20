"""Render only the public offer directory. No account or database credentials required."""
from html import escape
from pathlib import Path
from urllib.parse import urlsplit, quote
from urllib.request import Request, urlopen
import json
import re

SITE = "https://rhinoloot.pages.dev"


def download():
    rows = {}
    for page in range(1, 101):
        url = f"{SITE}/api/catalog?kind=api&limit=100&page={page}"
        req = Request(url, headers={"User-Agent": "Rhinoloot-Directory/1.0"})
        with urlopen(req, timeout=25) as response:
            result = json.load(response)
        if not result["success"] or result["page"] != page or not result["data"]:
            raise RuntimeError("Incomplete catalog, keeping the last directory")
        for item in result["data"]:
            rows[int(item["id"])] = item
        if len(rows) == result["count"]:
            return list(rows.values())
    raise RuntimeError("Inconsistent pagination")


def text(s):
    value = " ".join(str(s or "—").split())[:125]
    return re.sub(r"([\\|*_\[\]`~])", r"\\\1", escape(value))


def official(value):
    url = urlsplit(value or "")
    if re.search(r"(?i)[?&](token|key|access_token|api_key|signature|password)=", value or "") or url.scheme not in ("http", "https") or not url.hostname or url.username or url.password:
        return ""
    return quote(value, safe=":/?&=%#@,;+-._")


def directory(rows):
    offers = [r for r in rows if r["category"]["main"] == "api" and r["status"] == "open"
              and not r["sponsor"] and official(r["claim"]["official_url"])]
    if not offers:
        raise RuntimeError("No public offers returned")
    offers.sort(key=lambda r: (r["platform"].casefold(), r["id"]))
    groups = [("No payment card required", False), ("Card required", True), ("Card policy unknown", None)]
    lines = ["# Awesome Free AI APIs", "",
             "Compare AI API trials, developer credits and hosted compute. Some offers require student status, event participation or identity checks. **Open** reflects recorded dates. Confirm eligibility and renewal costs with the provider before signing up.", "",
             f"**{len(offers)} listings** · [Search & filter]({SITE}/browse?kind=api&lang=en&utm_source=github&utm_campaign=awesome) · [中文目录]({SITE}/browse?kind=api&utm_source=github&utm_campaign=awesome) · [RSS]({SITE}/feed.xml?kind=api)", "",
             "Checked daily against [Rhinoloot](https://rhinoloot.pages.dev/?utm_source=github&utm_campaign=awesome). Only open, unsponsored API-category listings with a source link are included. Offer amounts retain their original wording. A dash means no recorded date.", ""]
    for name, card in groups:
        subset = [r for r in offers if r["need_card"] is card]
        if not subset:
            continue
        lines.extend([f"## {name} ({len(subset)})", "", "| Provider & terms | Credits or allowance | Deadline (UTC) | Last checked | Source |",
                      "| --- | --- | --- | --- | --- |"])
        for row in subset:
            link = f"{SITE}/content/{int(row['id'])}?lang=en&utm_source=github&utm_medium=referral&utm_campaign=awesome"
            date = (row["deadline_at"] or "")[:10]
            checked = (row["verified_at"] or "")[:10]
            source = official(row["claim"]["official_url"])
            lines.append(f"| [{text(row['platform'])}]({link}) | {text(row['value'])} | {text(date)} | {text(checked)} | [Source]({source}) |")
        lines.append("")
    lines.extend(["## Corrections", "", "Open an issue with the provider URL and the outdated terms. Never post API keys, tokens or personal documents.", ""])
    return "\n".join(lines)


if __name__ == "__main__":
    Path(__file__).with_name("README.md").write_text(directory(download()), encoding="utf-8", newline="\n")

