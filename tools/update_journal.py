"""Met à jour le bloc « Journal » du README : dernières versions publiées et derniers articles.

Sources :
- les releases des dépôts publics (ni forks, ni archivés), via l'API GitHub ;
- la liste des articles du portfolio (posts/index.json).

Le bloc est réécrit entre les repères <!-- journal starts --> et <!-- journal ends -->.
En cas d'erreur réseau, le README n'est pas modifié.
"""
import html
import json
import os
import re
import subprocess
import sys
import urllib.request
from datetime import datetime
from pathlib import Path

OWNER = "ernestjesutinafaton-maker"
SITE = "https://ernestjesutinafaton-maker.github.io"
POSTS_URL = (f"https://raw.githubusercontent.com/{OWNER}/{OWNER}.github.io/main/"
             "src/ErnestWorld/wwwroot/posts/index.json")
README = Path(__file__).resolve().parent.parent / "README.md"
MAX_RELEASES = 5
MAX_POSTS = 3


def token():
    """Jeton GitHub : variable d'environnement, sinon la commande gh en local."""
    for var in ("GH_TOKEN", "GITHUB_TOKEN"):
        if os.environ.get(var):
            return os.environ[var]
    try:
        return subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        return None


def get_json(url, tok=None):
    headers = {"User-Agent": "profil-journal", "Accept": "application/vnd.github+json"}
    if tok:
        headers["Authorization"] = f"Bearer {tok}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as response:
        return json.load(response)


def french_date(iso):
    return datetime.fromisoformat(iso.replace("Z", "+00:00")).strftime("%d.%m.%Y")


def latest_releases(tok):
    """Les dernières releases publiées, tous dépôts publics confondus."""
    repos = get_json(f"https://api.github.com/users/{OWNER}/repos?per_page=100&type=owner", tok)
    found = []
    for repo in repos:
        if repo["fork"] or repo["archived"] or repo["private"]:
            continue
        for rel in get_json(f"https://api.github.com/repos/{OWNER}/{repo['name']}/releases?per_page=2", tok):
            if rel["draft"] or rel["prerelease"] or not rel.get("published_at"):
                continue
            # « Boutik-presentation » s'affiche simplement « Boutik »
            name = re.sub(r"-presentation$", "", repo["name"], flags=re.I)
            found.append((rel["published_at"], name, rel["tag_name"], rel["html_url"]))
    found.sort(reverse=True)
    return found[:MAX_RELEASES]


def latest_posts():
    posts = [p for p in get_json(POSTS_URL) if not p.get("draft")]
    posts.sort(key=lambda p: p["date"], reverse=True)
    return posts[:MAX_POSTS]


def build_block(releases, posts):
    versions = "<br/>\n".join(
        f'<a href="{html.escape(url)}"><b>{html.escape(name, quote=False)}</b> {html.escape(tag, quote=False)}</a> · {french_date(date)}'
        for date, name, tag, url in releases) or "Aucune version publiée pour l'instant."
    articles = "<br/>\n".join(
        f'<a href="{SITE}/journal/{html.escape(p["slug"])}"><b>{html.escape(p["title"], quote=False)}</b></a>'
        f' · {french_date(p["date"])}<br/>\n<sub>{html.escape(p["summary"], quote=False)}</sub>'
        for p in posts) or "Aucun article pour l'instant."
    return (
        '<table>\n<tr>\n<td valign="top" width="44%">\n\n<b>Dernières versions</b><br/><br/>\n'
        f'{versions}\n\n</td>\n<td valign="top" width="56%">\n\n<b>Derniers articles du Journal</b><br/><br/>\n'
        f'{articles}\n\n</td>\n</tr>\n</table>'
    )


def main():
    tok = token()
    try:
        block = build_block(latest_releases(tok), latest_posts())
    except Exception as error:  # réseau, quota… : on laisse le README tel quel
        print("Journal non mis à jour :", error)
        return 0
    text = README.read_text(encoding="utf-8")
    crlf = "\r\n" in text
    text = text.replace("\r\n", "\n")
    pattern = re.compile(r"(<!-- journal starts -->).*?(<!-- journal ends -->)", re.S)
    if not pattern.search(text):
        print("Repères <!-- journal starts --> / <!-- journal ends --> introuvables dans le README")
        return 1
    new = pattern.sub(lambda m: m.group(1) + "\n" + block + "\n" + m.group(2), text)
    if new != text:
        README.write_text(new.replace("\n", "\r\n") if crlf else new, encoding="utf-8", newline="")
        print("Journal mis à jour")
    else:
        print("Journal déjà à jour")
    return 0


if __name__ == "__main__":
    sys.exit(main())
