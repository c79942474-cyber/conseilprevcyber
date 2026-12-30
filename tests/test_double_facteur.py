# -*- coding: utf-8 -*-
"""Le second facteur, et la fermeture des sessions au changement de mot de passe.

CE QUE CES RÈGLES GARDENT, DANS LES DEUX SENS : qui n'a que le mot de passe
n'entre pas ; qui a les deux facteurs entre ; et le titulaire qui a tout perdu
garde un chemin, tenu par l'hébergeur et par lui seul.
"""
import json
import os
import sys
import time

import pytest
from werkzeug.security import generate_password_hash

ICI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ICI)

import app as A  # noqa: E402
import auth  # noqa: E402
import double_facteur as DF  # noqa: E402

MDP = "MotDePasse!2026"
H = {"Origin": "http://localhost"}
CHEF = "chef.essai@example.test"


@pytest.fixture
def chef(monkeypatch):
    monkeypatch.setenv("FLASK_SECRET_KEY", "cle-d-essai-stable")
    monkeypatch.setattr(auth, "ADMIN_GATE_PASSWORD", "")
    monkeypatch.setattr(auth, "MFA_OBLIGATOIRE", False)
    auth.guard._fails.clear()
    A._ip_rate._hits.clear()
    auth.store.delete(CHEF)
    auth.store.create({"email": CHEF, "name": "Chef", "org": "Essai",
                       "password_hash": generate_password_hash(MDP),
                       "email_verified": True, "approved": True, "role": "admin"})
    yield CHEF
    auth.store.delete(CHEF)
    auth.guard._fails.clear()


def _entrer(mdp=MDP):
    c = A.app.test_client()
    return c, c.post("/api/auth/login", headers=H, json={"email": CHEF, "password": mdp})


def _code(secret, decalage=0):
    return DF.code_au_pas(secret, int(time.time() // DF.PAS) + decalage)


def _activer(c):
    r = c.post("/api/admin/mfa/preparer", headers=H, json={"password": MDP}).get_json()
    a = c.post("/api/admin/mfa/activer", headers=H, json={"code": _code(r["cle"])})
    assert a.status_code == 200, a.get_json()
    # Le code d'enrôlement est consommé : on rouvre la fenêtre pour la suite.
    auth.store.update(CHEF, mfa_pas=0)
    return r["cle"], a.get_json()["secours"]


# ── 1. Le calcul est celui de la norme ────────────────────────────────────

@pytest.mark.parametrize("instant,attendu", [
    (59, "287082"), (1111111109, "081804"), (1111111111, "050471"),
    (1234567890, "005924"), (2000000000, "279037"), (20000000000, "353130")])
def test_les_vecteurs_de_la_RFC_6238(instant, attendu):
    import base64
    secret = base64.b32encode(b"12345678901234567890").decode()
    assert DF.code_au_pas(secret, instant // 30) == attendu
    assert DF.verifier(secret, attendu, 0, instant) == instant // 30


def test_un_code_hors_fenetre_ou_mal_forme_est_refuse():
    s = DF.nouveau_secret()
    assert DF.verifier(s, DF.code_au_pas(s, 100), 0, 103 * 30) is None
    for mauvais in ("", None, "12345", "1234567", "abcdef", "１２３４５６"):
        assert DF.verifier(s, mauvais) is None


# ── 2. La porte ───────────────────────────────────────────────────────────

def test_le_mot_de_passe_SEUL_n_ouvre_plus_rien(chef):
    c, r = _entrer()
    assert r.get_json()["ok"] is True
    _activer(c)
    c2, r2 = _entrer()
    assert r2.get_json().get("mfa") is True and r2.get_json()["ok"] is False
    assert c2.get("/api/admin/users").status_code == 401
    assert c2.get("/admin/comptes").status_code == 302


def test_les_deux_facteurs_ouvrent_et_un_code_ne_sert_QU_UNE_fois(chef):
    c, _ = _entrer()
    secret, _s = _activer(c)
    code = _code(secret)
    c2, _ = _entrer()
    assert c2.post("/api/auth/mfa", headers=H, json={"code": code}).get_json()["ok"] is True
    assert c2.get("/api/admin/users").status_code == 200
    c3, _ = _entrer()
    assert c3.post("/api/auth/mfa", headers=H, json={"code": code}).status_code == 401


def test_un_code_de_secours_ne_sert_QU_UNE_fois(chef):
    c, _ = _entrer()
    _k, secours = _activer(c)
    assert len(set(secours)) == DF.NB_SECOURS
    c2, _ = _entrer()
    assert c2.post("/api/auth/mfa", headers=H,
                   json={"code": secours[0].lower()}).status_code == 200
    assert c2.get("/api/admin/mfa").get_json()["secours"] == DF.NB_SECOURS - 1
    c3, _ = _entrer()
    assert c3.post("/api/auth/mfa", headers=H, json={"code": secours[0]}).status_code == 401


def test_sans_mot_de_passe_l_etape_du_code_ne_repond_a_personne(chef):
    c, _ = _entrer()
    secret, _s = _activer(c)
    nu = A.app.test_client()
    assert nu.post("/api/auth/mfa", headers=H, json={"code": _code(secret)}).status_code == 401


def test_les_essais_de_code_sont_comptes_PAR_COMPTE(chef):
    c, _ = _entrer()
    secret, _s = _activer(c)
    for _ in range(auth.MFA_ESSAIS["limit"]):
        ci, _ = _entrer()
        assert ci.post("/api/auth/mfa", headers=H, json={"code": "000000"}).status_code == 401
    ci, _ = _entrer()
    r = ci.post("/api/auth/mfa", headers=H, json={"code": _code(secret)})
    assert r.status_code == 429 and r.headers["Retry-After"]


def test_l_attente_du_code_expire(chef):
    c, _ = _entrer()
    secret, _s = _activer(c)
    c2, _ = _entrer()
    with c2.session_transaction() as s:
        s["mfa_en_cours"] = dict(s["mfa_en_cours"], depuis=int(time.time()) - 3600)
    r = c2.post("/api/auth/mfa", headers=H, json={"code": _code(secret)})
    assert r.status_code == 401 and r.get_json()["recommencer"] is True


# ── 3. Poser et retirer demandent le mot de passe ─────────────────────────

def test_une_session_laissee_ouverte_ne_suffit_ni_a_poser_ni_a_retirer(chef):
    c, _ = _entrer()
    assert c.post("/api/admin/mfa/preparer", headers=H, json={}).status_code == 401
    secret, _s = _activer(c)
    assert c.post("/api/admin/mfa/desactiver", headers=H,
                  json={"code": _code(secret)}).status_code == 401
    assert c.post("/api/admin/mfa/desactiver", headers=H,
                  json={"password": MDP, "code": "000000"}).status_code == 401
    assert c.post("/api/admin/mfa/desactiver", headers=H,
                  json={"password": MDP, "code": _code(secret)}).status_code == 200
    assert _entrer()[1].get_json()["ok"] is True


def test_sans_cle_stable_on_REFUSE_d_activer(chef, monkeypatch):
    c, _ = _entrer()
    monkeypatch.delenv("FLASK_SECRET_KEY")
    assert c.post("/api/admin/mfa/preparer", headers=H,
                  json={"password": MDP}).status_code == 503


def test_une_cle_changee_ferme_la_porte_au_lieu_de_l_ouvrir(chef, monkeypatch):
    c, _ = _entrer()
    secret, _s = _activer(c)
    c2, _ = _entrer()
    monkeypatch.setenv("FLASK_SECRET_KEY", "une-autre")
    r = c2.post("/api/auth/mfa", headers=H, json={"code": _code(secret)})
    assert r.status_code == 503
    assert c2.get("/api/admin/users").status_code == 401


# ── 4. Rien ne fuit ───────────────────────────────────────────────────────

def test_ni_le_secret_ni_les_codes_ne_s_ecrivent_en_clair(chef):
    c, _ = _entrer()
    secret, secours = _activer(c)
    fiche = json.dumps(auth.store.get(CHEF))
    assert secret not in fiche
    assert not any(s in fiche or s.replace("-", "") in fiche for s in secours)
    for chemin in ("/api/admin/users", "/api/auth/me", "/api/auth/export", "/api/admin/mfa"):
        corps = c.get(chemin).get_data(as_text=True)
        for champ in ("mfa_secret", "mfa_attente", "mfa_secours", "password_hash"):
            assert champ not in corps, (chemin, champ)


# ── 5. Exiger, et se dépanner ─────────────────────────────────────────────

def test_exige_l_administration_n_ouvre_QUE_l_enrolement(chef, monkeypatch):
    monkeypatch.setattr(auth, "MFA_OBLIGATOIRE", True)
    c, _ = _entrer()
    assert c.get("/api/admin/users").status_code == 403
    r = c.get("/admin/comptes")
    assert r.status_code == 302 and r.headers["Location"].endswith("/admin/double-authentification")
    assert c.get("/admin/double-authentification").status_code == 200
    _activer(c)
    assert c.get("/api/admin/users").status_code == 200


def test_l_hebergeur_peut_retirer_le_second_facteur_du_proprietaire(chef, monkeypatch):
    c, _ = _entrer()
    _activer(c)
    monkeypatch.setattr(auth, "ADMIN_EMAIL", CHEF)
    auth._bootstrap_admin()
    assert auth.store.get(CHEF)["mfa_secret"], "sans la variable, rien ne bouge"
    monkeypatch.setenv("ADMIN_MFA_RESET", "1")
    auth._bootstrap_admin()
    assert not auth.store.get(CHEF)["mfa_secret"]
    assert _entrer()[1].get_json()["ok"] is True


# ── 6. Les sessions ───────────────────────────────────────────────────────

def test_changer_le_mot_de_passe_FERME_les_sessions_ouvertes(chef):
    voleur, _ = _entrer()
    assert voleur.get("/api/admin/users").status_code == 200
    auth.store.update(CHEF, reset_token="jeton-essai",
                      reset_expire=int(time.time() * 1000) + 60000)
    r = A.app.test_client().post("/api/auth/reset", headers=H,
                                 json={"token": "jeton-essai", "password": "NouveauMdp2027"})
    assert r.status_code == 200
    assert voleur.get("/api/admin/users").status_code == 401
    c, r = _entrer("NouveauMdp2027")
    assert c.get("/api/admin/users").status_code == 200


def test_reinitialiser_le_mot_de_passe_ne_retire_PAS_le_second_facteur(chef):
    c, _ = _entrer()
    _activer(c)
    auth.store.update(CHEF, password_hash=generate_password_hash("NouveauMdp2027"))
    assert _entrer("NouveauMdp2027")[1].get_json().get("mfa") is True


def test_activer_ferme_les_AUTRES_sessions_et_garde_la_sienne(chef):
    autre, _ = _entrer()
    c, _ = _entrer()
    _activer(c)
    assert c.get("/api/admin/users").status_code == 200
    assert autre.get("/api/admin/users").status_code == 401


def test_une_session_sans_empreinte_est_refusee(chef):
    c = A.app.test_client()
    with c.session_transaction() as s:
        s["user_email"] = CHEF
    assert c.get("/api/admin/users").status_code == 401
