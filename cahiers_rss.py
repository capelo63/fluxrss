"""Fabrique feed.xml à partir de la page d'accueil des Cahiers du football."""
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

SITE = "https://www.cahiersdufootball.net/"
AGENT = "flux-rss-personnel/1.0"
SORTIE = Path("docs/feed.xml")
MOTIF = re.compile(r".")      # à restreindre, ex. r"/article" (voir --voir)
TITRE_MIN = 20                # écarte les liens de menu, trop courts
MAX_ARTICLES = 30


def telecharger(url):
    reponse = requests.get(url, headers={"User-Agent": AGENT}, timeout=30)
    reponse.raise_for_status()
    return reponse


def autorise(url):
    """Respecte le robots.txt du site."""
    r = requests.get(urljoin(SITE, "/robots.txt"),
                     headers={"User-Agent": AGENT}, timeout=30)
    if r.status_code in (401, 403) or r.status_code >= 500:
        return False
    regles = RobotFileParser()
    regles.parse(r.text.splitlines() if r.ok else [])
    return regles.can_fetch(AGENT, url)


def articles(html):
    hote = urlparse(SITE).netloc
    vus = {}
    for a in BeautifulSoup(html, "html.parser").find_all("a", href=True):
        lien = urljoin(SITE, a["href"]).split("#")[0]
        titre = " ".join(a.get_text(" ").split())
        if (urlparse(lien).netloc == hote and lien != SITE
                and len(titre) >= TITRE_MIN and MOTIF.search(lien)):
            vus.setdefault(lien, titre)
    return list(vus.items())[:MAX_ARTICLES]


def ecrire(liste):
    rss = ET.Element("rss", version="2.0")
    canal = ET.SubElement(rss, "channel")
    ET.SubElement(canal, "title").text = "Les Cahiers du football"
    ET.SubElement(canal, "link").text = SITE
    ET.SubElement(canal, "description").text = "Flux personnel"
    for lien, titre in liste:
        item = ET.SubElement(canal, "item")
        ET.SubElement(item, "title").text = titre
        ET.SubElement(item, "link").text = lien
        ET.SubElement(item, "guid").text = lien
    SORTIE.parent.mkdir(exist_ok=True)
    ET.ElementTree(rss).write(SORTIE, encoding="utf-8", xml_declaration=True)


if __name__ == "__main__":
    if not autorise(SITE):
        sys.exit("Le robots.txt du site interdit cette lecture : arrêt.")
    liste = articles(telecharger(SITE).content)
    if not liste:
        sys.exit("Aucun article trouvé : ajustez MOTIF ou TITRE_MIN.")
    if "--voir" in sys.argv:
        for lien, titre in liste:
            print(titre, "->", lien)
    else:
        ecrire(liste)
        print(len(liste), "articles écrits dans", SORTIE)
