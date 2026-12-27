#!/usr/bin/env python3
"""Build a public-only GitHub repository snapshot. Uses Python's standard library."""
import argparse
import collections
import datetime
import json
import os
from pathlib import Path
from urllib.request import Request, urlopen
from xml.sax.saxutils import escape

OWNER = "likith4sai"
COLORS = ["#57E0C3", "#7DAEFF", "#B9A1FF", "#F6B577", "#82B9D6", "#8FA8C0"]


def fetch_repositories():
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "likith4sai-profile-stats"}
    token = os.getenv("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    repos = []
    for page in range(1, 101):
        url = f"https://api.github.com/users/{OWNER}/repos?type=owner&sort=full_name&per_page=100&page={page}"
        with urlopen(Request(url, headers=headers), timeout=30) as response:
            batch = json.load(response)
        if not isinstance(batch, list):
            raise ValueError("GitHub did not return a repository list")
        repos.extend(batch)
        if len(batch) < 100:
            return repos
    raise RuntimeError("Repository pagination exceeded safety limit")


def summarize(repos):
    if not isinstance(repos, list):
        raise ValueError("Expected repository list")
    seen = set()
    public = []
    for repo in repos:
        if repo.get("private") is not False:
            continue
        full_name = repo.get("full_name", "")
        if not full_name.lower().startswith(OWNER.lower() + "/"):
            continue
        if full_name.lower() in seen:
            raise ValueError("Duplicate repository in snapshot; retry the fetch")
        if not isinstance(repo.get("fork"), bool) or not isinstance(repo.get("archived"), bool):
            raise ValueError("Incomplete repository metadata")
        seen.add(full_name.lower())
        public.append(repo)
    if not public:
        raise ValueError("No public repositories returned; retain the previous snapshot")
    originals = [r for r in public if not r["fork"] and not r["archived"]
                 and r["full_name"].lower() != f"{OWNER}/{OWNER}".lower()]
    counts = collections.Counter(r["language"] for r in originals if isinstance(r.get("language"), str) and r["language"])
    return len(public), len(originals), counts


def svg(repos, date):
    total, originals, counts = summarize(repos)
    known = sum(counts.values())
    ranked = sorted(counts.items(), key=lambda pair: (-pair[1], pair[0].casefold()))
    if len(ranked) > 6:
        ranked = ranked[:5] + [("Other", sum(value for _, value in ranked[5:]))]
    h = 290
    bars = []
    for index, (language, count) in enumerate(ranked):
        y = 90 + 30 * index
        width = 242 * count / max(known, 1)
        label = escape(language if len(language) <= 24 else language[:21] + "…")
        bars.append(f'<text x="445" y="{y+13}" font-size="15" fill="#D9E6F3">{label}</text>'
                    f'<rect x="650" y="{y}" width="242" height="15" rx="7" fill="#25364C"/>'
                    f'<rect x="650" y="{y}" width="{width:.1f}" height="15" rx="7" fill="{COLORS[index]}"/>'
                    f'<text x="925" y="{y+13}" font-size="14" fill="#D9E6F3" text-anchor="end">{count}</text>')
    if not bars:
        bars.append('<text x="445" y="105" font-size="15" fill="#A7BED4">No primary languages detected.</text>')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="960" height="{h}" viewBox="0 0 960 {h}" role="img" aria-labelledby="title desc">
<title id="title">Public GitHub repository snapshot</title><desc id="desc">{total} public repositories, {originals} active non-fork repositories excluding the profile repository; {known} with a GitHub-detected primary language. Snapshot {escape(date)}.</desc>
<rect x="1" y="1" width="958" height="{h-2}" rx="15" fill="#101C30" stroke="#294057" stroke-width="2"/>
<g font-family="Arial,Helvetica,sans-serif">
<text x="25" y="35" font-size="13" fill="#57E0C3" letter-spacing="1.6" font-weight="700">PUBLIC REPOSITORY SNAPSHOT</text>
<text x="25" y="108" font-size="49" font-weight="700" fill="#F1F6FE">{total}</text><text x="25" y="132" font-size="15" fill="#B8C8DA">Public repositories</text>
<text x="25" y="185" font-size="36" font-weight="700" fill="#7DAEFF">{originals}</text><text x="25" y="210" font-size="15" fill="#B8C8DA">Non-fork, non-archived repos</text>
<text x="25" y="259" font-size="13" fill="#8FA8C0">As of {escape(date)} UTC</text>
<path d="M415 26V267" stroke="#294057"/>
<text x="445" y="36" font-size="20" fill="#F1F6FE" font-weight="700">Primary languages</text>
<text x="445" y="58" font-size="13" fill="#A7BED4">{known} repos with a detected language · count by repository</text>
{''.join(bars)}
</g></svg>\n'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot-json", type=Path, help="Offline input for reproducible previews/tests")
    parser.add_argument("--date", default=datetime.datetime.now(datetime.timezone.utc).date().isoformat())
    parser.add_argument("--output", type=Path, default=Path("assets/profile-stats.svg"))
    args = parser.parse_args()
    date = datetime.date.fromisoformat(args.date).isoformat()
    repos = json.loads(args.snapshot_json.read_text(encoding="utf-8")) if args.snapshot_json else fetch_repositories()
    content = svg(repos, date)
    # Validate the complete result before replacing the last good snapshot.
    import xml.etree.ElementTree as ET
    ET.fromstring(content)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    tmp = args.output.with_suffix(".tmp")
    tmp.write_text(content, encoding="utf-8")
    tmp.replace(args.output)


if __name__ == "__main__":
    main()
