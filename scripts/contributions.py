"""Dessine l'année de contributions GitHub : chaque jour actif prend la couleur
d'un film sorti à cette date (catalogue CineChroma). Bibliothèque standard seule."""
import datetime as dt, html, json, os, sys, urllib.request
from pathlib import Path

ICI = Path(__file__).parent
FILMS = json.loads((ICI / "films_du_jour.json").read_text(encoding="utf-8"))
POLICES = (ICI / "polices.css").read_text(encoding="utf-8")
MOIS = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()
COURT = "janv. févr. mars avr. mai juin juil. août sept. oct. nov. déc.".split()
THEMES = {
    "light": dict(bg="#f7f5f0", ink="#1d1c1a", mut="#6d6960", vide="#d9d4c7", halo="#ffffff"),
    "dark": dict(bg="#14161b", ink="#f1eee6", mut="#a19d93", vide="#343a45", halo="#8fb4ea"),
}
L, H, X0, Y0, PAS = 846, 262, 27, 100, 14.95


def calendrier(login, jeton):
    q = """query($l:String!){user(login:$l){contributionsCollection{contributionCalendar{
    totalContributions weeks{contributionDays{date contributionCount weekday}}}}}}"""
    r = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": q, "variables": {"l": login}}).encode(),
        {"Authorization": f"bearer {jeton}", "Content-Type": "application/json"},
    )
    rep = json.load(urllib.request.urlopen(r, timeout=30))
    if rep.get("errors"):
        sys.exit(str(rep["errors"]))
    return rep["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def jour_fr(d):
    return f"{'1er' if d.day == 1 else d.day} {MOIS[d.month - 1]}"


def dessin(cal, theme):
    c, e, cases, mois = THEMES[theme], html.escape, [], []
    semaines = cal["weeks"][-53:]
    dernier_x = -99
    for i, s in enumerate(semaines):
        x = X0 + i * PAS + PAS / 2
        premier = dt.date.fromisoformat(s["contributionDays"][0]["date"])
        if premier.day <= 7 and x - dernier_x > 40 and x < L - 45:
            mois.append(f'<text class="s" x="{x - 5:.1f}" y="{Y0 - 12}">{COURT[premier.month - 1]}</text>')
            dernier_x = x
        for j in s["contributionDays"]:
            d, n = dt.date.fromisoformat(j["date"]), j["contributionCount"]
            y = Y0 + j["weekday"] * PAS + PAS / 2
            if not n:
                cases.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="1.7" fill="{c["vide"]}"/>')
                continue
            f = FILMS[d.strftime("%m-%d")]
            t = 8 if n < 3 else 10 if n < 8 else 12 if n < 15 else 14
            bulle = f"{jour_fr(d)} {d.year} · {n} contribution{'s' if n > 1 else ''} · {f['titre']} ({f['annee']})"
            cases.append(
                f'<rect class="j" x="{x - t / 2:.1f}" y="{y - t / 2:.1f}" width="{t}" height="{t}" rx="3" '
                f'fill="{f["couleur"]}" style="animation-delay:{i * 0.075:.2f}s"><title>{e(bulle)}</title></rect>')
    fin = dt.date.fromisoformat(semaines[-1]["contributionDays"][-1]["date"])
    film = FILMS[fin.strftime("%m-%d")]
    pal = "".join(f'<rect x="{X0 + k * 17}" y="222" width="17.3" height="14" fill="{h}"/>' for k, h in enumerate(film["palette"][:5]))
    xf = X0 + 17 * len(film["palette"][:5]) + 12
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {L} {H}" width="{L}" height="{H}" role="img" aria-label="{cal['totalContributions']} contributions en un an">
<style>{POLICES}
.h{{font:400 26px N,Georgia,serif;fill:{c['ink']}}}.s{{font:500 13px I,system-ui,sans-serif;fill:{c['mut']}}}.f{{fill:{c['ink']}}}
.j{{transform-box:fill-box;transform-origin:center;animation:p 11s ease-out infinite}}
@keyframes p{{0%{{transform:scale(1)}}2.5%{{transform:scale(1.55)}}9%,100%{{transform:scale(1)}}}}
.b{{animation:b 11s linear infinite}}
@keyframes b{{0%{{transform:translateX(-60px);opacity:0}}2%{{opacity:1}}34%{{opacity:1}}36.5%{{transform:translateX({L - 20}px);opacity:0}}100%{{transform:translateX({L - 20}px);opacity:0}}}}
@media(prefers-reduced-motion:reduce){{.j{{animation:none}}.b{{display:none}}}}</style>
<defs><linearGradient id="g"><stop offset="0" stop-color="{c['halo']}" stop-opacity="0"/><stop offset=".75" stop-color="{c['halo']}" stop-opacity=".28"/><stop offset="1" stop-color="{c['halo']}" stop-opacity="0"/></linearGradient>
<clipPath id="r"><rect width="{L}" height="{H}" rx="12"/></clipPath></defs>
<g clip-path="url(#r)"><rect width="{L}" height="{H}" fill="{c['bg']}"/>
<text class="h" x="{X0 - 1}" y="44">{cal['totalContributions']} contributions en un an</text>
<text class="s" x="{L - 28}" y="42" text-anchor="end">Un jour de code, un film sorti à cette date, sa couleur</text>
{''.join(mois)}<rect class="b" x="-40" y="{Y0 - 6}" width="70" height="{7 * PAS + 12:.0f}" fill="url(#g)"/>
{''.join(cases)}
<clipPath id="c"><rect x="{X0}" y="222" width="{17 * len(film['palette'][:5])}" height="14" rx="3"/></clipPath><g clip-path="url(#c)">{pal}</g>
<text class="s" x="{xf}" y="234">Le film du {jour_fr(fin)} : <tspan class="f">{e(film['titre'])}</tspan> ({film['annee']})</text></g></svg>"""


if __name__ == "__main__":
    if len(sys.argv) > 1:  # essai local avec un calendrier enregistré
        cal = json.loads(Path(sys.argv[1]).read_text())
    else:
        cal = calendrier(os.environ["LOGIN"], os.environ["GITHUB_TOKEN"])
    for t in THEMES:
        (ICI.parent / "assets" / f"contributions-{t}.svg").write_text(dessin(cal, t), encoding="utf-8")
