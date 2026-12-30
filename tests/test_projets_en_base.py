# -*- coding: utf-8 -*-
"""Les projets d'ingénierie s'écrivent en base — pour de bon.

LE DÉFAUT. `_migrer` rendait un nombre là où `MagasinResilient` déplie un
couple. La bascule vers PostgreSQL échouait à chaque essai et les projets
restaient en mémoire, perdus au redémarrage. Rien ne le montrait à l'écran :
la page répondait et la liste s'affichait.

Les premières règles tournent sans base. La dernière compare les deux magasins
opération par opération sur une VRAIE base, si TEST_DATABASE_URL en désigne une.
"""
import os
import re
import sys

import pytest

ICI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ICI)

import livrables_store  # noqa: E402
import projets_dc as P  # noqa: E402
from resilience import MagasinResilient  # noqa: E402

CHEF, INVITE, AUTRE = "chef@example.test", "invite@example.test", "autre@example.test"


def _projet(**k):
    return dict({"nom": "Projet A", "client": "A", "secteur": "energie",
                 "phase": "avp", "note": "été", "collaborateurs": [INVITE]}, **k)


# ── 1. Le contrat entre les magasins et la bascule ────────────────────────

@pytest.mark.parametrize("migrer,vide", [
    (P._migrer, P.MemoryProjetsStore),
    (livrables_store._migrer, livrables_store.MemoryLivrablesStore)])
def test_toute_reprise_rend_un_COUPLE_meme_a_vide(migrer, vide):
    assert migrer(vide(), vide()) == (0, 0)


def test_le_magasin_BASCULE_et_emporte_ce_qui_attendait():
    repli, base = P.MemoryProjetsStore(), P.MemoryProjetsStore()
    p = repli.creer(CHEF, _projet())
    m = MagasinResilient("essai", lambda: base, repli, migrer=P._migrer)
    assert m.reconnecter() is True
    assert base.obtenir(CHEF, p["id"])["nom"] == "Projet A"
    assert m.lister(CHEF)[0]["id"] == p["id"]


# ── 2. La requête de reprise suit les colonnes ────────────────────────────

class _Faux:
    def __init__(self):
        self.vus = []

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def execute(self, sql, params=()):
        self.vus.append((sql, params))


def test_autant_de_marqueurs_que_de_colonnes_et_de_valeurs():
    pg = P.PostgresProjetsStore.__new__(P.PostgresProjetsStore)
    faux = _Faux()
    pg._conn = lambda: faux
    mem = P.MemoryProjetsStore()
    mem.creer(CHEF, _projet())
    assert pg.restaurer(mem.tous()) == 1
    sql, params = faux.vus[0]
    colonnes = P._COLS.split(",")
    assert sql.count("%s") == len(colonnes) == len(params)
    assert set(re.findall(r"(\w+)=EXCLUDED", sql)) == set(colonnes) - {"id", "cree_le"}


# ── 3. Les deux magasins disent la même chose ─────────────────────────────

def _sans_dates(r):
    return r and {k: v for k, v in r.items() if k not in ("id", "cree_le", "maj_le")}


def _derouler(m):
    """La même histoire, racontée à un magasin. Rend tout ce qu'il répond."""
    a = m.creer(CHEF, _projet())
    b = m.creer(CHEF, _projet(nom="Projet B", statut="archive", collaborateurs=[]))
    vus = [_sans_dates(a), _sans_dates(m.obtenir(CHEF, a["id"])),
           _sans_dates(m.obtenir(INVITE, a["id"])), m.obtenir(AUTRE, a["id"]),
           [x["nom"] for x in m.lister(CHEF)],
           sorted(x["nom"] for x in m.lister(CHEF, True)),
           [x["nom"] for x in m.lister(INVITE)],
           m.lister(AUTRE), m.lister("nvite@example.test"),
           _sans_dates(m.modifier(INVITE, a["id"], {"note": "vu", "collaborateurs": [AUTRE]})),
           m.modifier(AUTRE, a["id"], {"note": "non"}),
           _sans_dates(m.modifier(CHEF, a["id"], {"collaborateurs": [], "phase": "pro"})),
           m.obtenir(INVITE, a["id"])]
    m.toucher(b["id"])
    vus += [m.supprimer(INVITE, a["id"]), m.supprimer(CHEF, a["id"]),
            m.obtenir(CHEF, a["id"]), len(m.tous()), m.supprimer(CHEF, b["id"])]
    return vus


@pytest.mark.skipif(not os.environ.get("TEST_DATABASE_URL"),
                    reason="TEST_DATABASE_URL ne désigne aucune base d'essai")
def test_la_vraie_base_repond_comme_la_memoire():
    dsn = os.environ["TEST_DATABASE_URL"]
    pg = P.PostgresProjetsStore(dsn)
    assert _derouler(pg) == _derouler(P.MemoryProjetsStore())
    mem = P.MemoryProjetsStore()
    p = mem.creer(CHEF, _projet())
    assert P._migrer(mem, pg) == (1, 0)
    mem.modifier(CHEF, p["id"], {"secteur": "transport", "collaborateurs": [AUTRE]})
    assert P._migrer(mem, pg) == (1, 0), "reprendre deux fois ne double rien"
    # Un magasin neuf : ce que lit le processus suivant, après un redémarrage.
    relu = P.PostgresProjetsStore(dsn).obtenir(CHEF, p["id"])
    assert relu == mem.obtenir(CHEF, p["id"])
    assert pg.supprimer(CHEF, p["id"])
