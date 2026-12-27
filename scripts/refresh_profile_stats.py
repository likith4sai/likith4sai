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


def panels(repos, date):
    total, originals, counts = summarize(repos)
    known = sum(counts.values())
    ranked = sorted(counts.items(), key=lambda pair: (-pair[1], pair[0].casefold()))
    if len(ranked) > 6:
        ranked = ranked[:5] + [("Other", sum(value for _, value in ranked[5:]))]
    bars = []
    for index, (language, count) in enumerate(ranked):
        y = 76 + 26 * index
        width = 132 * count / max(known, 1)
        label = escape(language if len(language) <= 22 else language[:19] + "…")
        bars.append(f'<text x="20" y="{y+12}" font-size="15" fill="#D9E6F3">{label}</text>'
                    f'<rect x="255" y="{y}" width="132" height="14" rx="7" fill="#25364C"/>'
                    f'<rect x="255" y="{y}" width="{width:.1f}" height="14" rx="7" fill="{COLORS[index]}"/>'
                    f'<text x="435" y="{y+12}" font-size="15" fill="#D9E6F3" text-anchor="end">{count}</text>')
    if not bars:
        bars.append('<text x="20" y="95" font-size="15" fill="#A7BED4">No primary languages detected.</text>')
    def panel(title, desc, body):
        return f'''<svg xmlns="http://www.w3.org/2000/svg" width="460" height="252" viewBox="0 0 460 252" role="img" aria-labelledby="title desc">
<title id="title">{escape(title)}</title><desc id="desc">{escape(desc)}</desc>
<rect x="1" y="1" width="458" height="250" rx="15" fill="#101C30" stroke="#294057" stroke-width="2"/>
<g font-family="Arial,Helvetica,sans-serif">{body}</g></svg>\n'''
    summary = panel("Public GitHub repository snapshot",
        f"{total} public repositories, {originals} non-fork non-archived repositories excluding this profile. Snapshot {date}.",
        f'''<text x="20" y="33" font-size="19" fill="#F1F6FE" font-weight="700">Public repository snapshot</text>
<text x="20" y="57" font-size="14" fill="#A7BED4">As of {escape(date)} UTC</text>
<text x="20" y="112" font-size="44" fill="#57E0C3" font-weight="700">{total}</text><text x="20" y="136" font-size="16" fill="#D9E6F3">Public repositories</text>
<path d="M20 154H440" stroke="#294057"/>
<text x="20" y="204" font-size="36" fill="#7DAEFF" font-weight="700">{originals}</text><text x="20" y="228" font-size="16" fill="#D9E6F3">Non-fork, non-archived repos</text>''')
    language_desc = ", ".join(f"{language}: {count}" for language, count in ranked)
    languages = panel("Primary languages",
        f"{known} repositories with a detected language. {language_desc}. Counts by repository, not proficiency.",
        f'''<text x="20" y="33" font-size="19" fill="#F1F6FE" font-weight="700">Primary languages</text>
<text x="20" y="57" font-size="14" fill="#A7BED4">{known} repositories with a detected language</text>
{''.join(bars)}''')
    return summary, languages


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot-json", type=Path, help="Offline input for reproducible previews/tests")
    parser.add_argument("--date", default=datetime.datetime.now(datetime.timezone.utc).date().isoformat())
    parser.add_argument("--output", type=Path, default=Path("assets/profile-summary.svg"))
    parser.add_argument("--languages-output", type=Path, default=Path("assets/profile-languages.svg"))
    args = parser.parse_args()
    date = datetime.date.fromisoformat(args.date).isoformat()
    repos = json.loads(args.snapshot_json.read_text(encoding="utf-8")) if args.snapshot_json else fetch_repositories()
    contents = panels(repos, date)
    # Validate both panels before replacing either file; a failing run never commits.
    import xml.etree.ElementTree as ET
    for content in contents:
        ET.fromstring(content)
    for output, content in zip((args.output, args.languages_output), contents):
        output.parent.mkdir(parents=True, exist_ok=True)
        tmp = output.with_suffix(".tmp")
        tmp.write_text(content, encoding="utf-8")
        tmp.replace(output)


if __name__ == "__main__":
    main()
