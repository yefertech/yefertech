"""Generate public-only GitHub metrics as a local SVG."""
import json, os, urllib.request
from collections import Counter
from datetime import datetime, timedelta, timezone
from html import escape
from pathlib import Path
from xml.etree import ElementTree

USER = "yefertech"
def api(path):
    req = urllib.request.Request("https://api.github.com" + path, headers={
        "Authorization": "Bearer " + os.environ["GH_TOKEN"],
        "Accept": "application/vnd.github+json", "User-Agent": "YeferTech-profile",
        "X-GitHub-Api-Version": "2022-11-28"})
    with urllib.request.urlopen(req, timeout=30) as response:
        return json.load(response)

repos = []
for page in range(1, 101):
    batch = api(f"/users/{USER}/repos?type=owner&per_page=100&page={page}")
    repos.extend(r for r in batch if not r["private"] and r["owner"]["login"].lower() == USER)
    if len(batch) < 100:
        break
else:
    raise RuntimeError("Pagination limit reached")
sources = [r for r in repos if not r["fork"] and r["name"].lower() != USER]
languages = Counter()
for r in sources:
    languages.update(api(f"/repos/{USER}/{r['name']}/languages"))
total = sum(languages.values())
top = languages.most_common(5)
colors = ["#00B5E1", "#388BFF", "#73D6A5", "#B49AFF", "#F2C76E"]
now = datetime.now(timezone.utc)
date = now.strftime("%Y-%m-%d")
days = [(now.date() - timedelta(days=i)).isoformat() for i in range(29, -1, -1)]
events = {}
for page in range(1, 4):
    batch = api(f"/users/{USER}/events/public?per_page=100&page={page}")
    for event in batch:
        if event.get("public") is True and event.get("created_at", "")[:10] in days:
            events[event["id"]] = event
    if len(batch) < 100:
        break
daily = Counter(event["created_at"][:10] for event in events.values())
peak = max(daily.values(), default=0)

parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="900" height="550" viewBox="0 0 900 550" role="img"><title>Estadísticas públicas de YeferTech</title><rect x="1" y="1" width="898" height="548" rx="14" fill="#07182C" stroke="#29465F"/><g font-family="system-ui,Segoe UI,Arial,sans-serif">']
def text(x,y,value,size=16,color="#F5F8FC",weight=400):
    parts.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{weight}">{escape(str(value))}</text>')
text(24,34,"GitHub / actividad pública",20,weight=700)
for i,(label,value) in enumerate([("Repositorios públicos",len(repos)),("Estrellas recibidas",sum(r["stargazers_count"] for r in sources)),("Forks recibidos",sum(r["forks_count"] for r in sources)),("Lenguajes detectados",len(languages))]):
    x=24+i*215
    parts.append(f'<rect x="{x}" y="50" width="205" height="77" rx="9" fill="#10243A"/>')
    text(x+12,80,value,28,"#7CDDF2",700)
    text(x+12,109,label,14,"#B6CEE2")
text(24,155,"Lenguajes por bytes de código detectados",17,weight=600)
for i,(name,count) in enumerate(top):
    y=180+i*27
    text(24,y+12,name,14)
    parts.append(f'<rect x="190" y="{y}" width="570" height="12" rx="6" fill="#17334B"/>')
    pct=100*count/total if total else 0
    parts.append(f'<rect x="190" y="{y}" width="{570*pct/100:.2f}" height="12" rx="6" fill="{colors[i]}"/>')
    text(775,y+12,f"{pct:.1f}%",14,"#B6CEE2")
if not top: text(24,200,"Sin datos de lenguajes disponibles.",14,"#B6CEE2")
text(24,337,"Lenguajes: repositorios propios sin forks ni README de perfil.",12,"#B6CEE2")
parts.append('<path d="M24 354H876" stroke="#29465F"/>')
text(24,382,"Eventos públicos recientes · últimos 30 días",17,weight=600)
text(24,407,f"{len(events)} eventos disponibles en la API",14,"#B6CEE2")
for i,day in enumerate(days):
    x = 25 + i * 28
    count = daily[day]
    height = 65 * count / peak if peak else 0
    parts.append(f'<rect x="{x}" y="425" width="20" height="65" rx="3" fill="#17334B"/>')
    if count:
        parts.append(f'<rect x="{x}" y="{490-height:.2f}" width="20" height="{height:.2f}" rx="3" fill="#00B5E1"><title>{day}: {count} eventos públicos</title></rect>')
text(25,508,days[0],12,"#B6CEE2")
text(790,508,days[-1],12,"#B6CEE2")
text(24,528,"Eventos disponibles (hasta 300); no equivalen al calendario de contribuciones.",12,"#B6CEE2")
text(24,543,f"Fuente: API de GitHub · Actualizado {date} UTC",12,"#B6CEE2")
parts.append("</g></svg>")
out=Path("assets/stats/public.svg")
out.parent.mkdir(parents=True,exist_ok=True)
svg = "".join(parts)
ElementTree.fromstring(svg)
out.write_text(svg,encoding="utf-8")
