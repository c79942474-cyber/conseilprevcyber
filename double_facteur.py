# -*- coding: utf-8 -*-
"""Le second facteur des comptes — codes à usage unique (TOTP, RFC 6238).

CE QUE CE MODULE AJOUTE. Le mot de passe administrateur ouvrait à lui seul les
comptes, les fiches clients et la base de connaissance. Volé, réutilisé ou
deviné, il suffisait. Il faut désormais aussi le téléphone du titulaire.

RIEN ICI NE DÉCIDE QUI ENTRE : ce module calcule et compare, `auth.py` décide.

LE SECRET EST CHIFFRÉ AVANT D'ÊTRE ÉCRIT. Un secret TOTP en clair dans la base
rendrait le second facteur inutile face à la fuite qu'il est censé rattraper —
celle de la base. La clé dérive de FLASK_SECRET_KEY, qui vit hors de la base.
Conséquence assumée : changer cette clé rend les secrets illisibles, et le
second facteur doit être réactivé (voir ADMIN_MFA_RESET dans auth.py). Sans clé
stable, on refuse d'activer plutôt que d'enfermer le titulaire au redémarrage.

LES CODES DE SECOURS NE SONT GARDÉS QUE PAR LEUR EMPREINTE. Cinquante bits
d'aléa chacun : une empreinte simple suffit, il n'y a rien à deviner.
"""
import base64
import hashlib
import hmac
import json
import os
import secrets
import struct
import time
from urllib.parse import quote

PAS = 30            # secondes : la valeur que toutes les applications supposent
CHIFFRES = 6
TOLERANCE = 1       # un pas avant, un pas après : l'horloge du téléphone dérive
NB_SECOURS = 10
EMETTEUR = "CONSEILPREV Cyber"


class SecondFacteurIndisponible(RuntimeError):
    """Le secret ne peut être ni protégé ni relu : on refuse, on n'ouvre pas."""


def _coffre():
    cle = os.environ.get("FLASK_SECRET_KEY", "").strip()
    if not cle:
        raise SecondFacteurIndisponible(
            "FLASK_SECRET_KEY n'est pas définie : le secret ne peut pas être "
            "protégé, et il serait perdu au redémarrage.")
    from cryptography.fernet import Fernet
    brute = hashlib.sha256(b"cpc-second-facteur-v1:" + cle.encode("utf-8")).digest()
    return Fernet(base64.urlsafe_b64encode(brute))


def chiffrer(secret):
    return _coffre().encrypt(secret.encode("ascii")).decode("ascii")


def dechiffrer(jeton):
    from cryptography.fernet import InvalidToken
    try:
        return _coffre().decrypt((jeton or "").encode("ascii")).decode("ascii")
    except (InvalidToken, UnicodeError):
        raise SecondFacteurIndisponible(
            "Le secret enregistré ne se relit plus : FLASK_SECRET_KEY a changé.")


def nouveau_secret():
    """160 bits, en base32 : la taille que la RFC 4226 recommande."""
    return base64.b32encode(secrets.token_bytes(20)).decode("ascii")


def code_au_pas(secret, pas):
    empreinte = hmac.new(base64.b32decode(secret), struct.pack(">Q", pas),
                         hashlib.sha1).digest()
    d = empreinte[-1] & 0x0F
    n = struct.unpack(">I", empreinte[d:d + 4])[0] & 0x7FFFFFFF
    return str(n % 10 ** CHIFFRES).zfill(CHIFFRES)


def verifier(secret, code, dernier_pas=0, maintenant=None):
    """Le pas auquel le code correspond, ou None.

    UN CODE NE SERT QU'UNE FOIS. Tout pas inférieur ou égal au dernier accepté
    est refusé : sans cela, un code lu par-dessus l'épaule resterait bon une
    minute et demie."""
    code = "".join((code or "").split())
    if len(code) != CHIFFRES or not (code.isascii() and code.isdigit()):
        return None
    courant = int((time.time() if maintenant is None else maintenant) // PAS)
    trouve = None
    for pas in range(courant - TOLERANCE, courant + TOLERANCE + 1):
        # Pas de sortie anticipée : la durée ne dit pas quel pas a convenu.
        if hmac.compare_digest(code_au_pas(secret, pas), code) and pas > (dernier_pas or 0):
            trouve = pas
    return trouve


def _normaliser_secours(code):
    return "".join(c for c in (code or "").upper() if c.isalnum())


def _empreinte_secours(code):
    return hashlib.sha256(_normaliser_secours(code).encode("utf-8")).hexdigest()


def nouveaux_codes_secours():
    """(les codes à montrer UNE fois, ce qu'on enregistre)."""
    codes = []
    for _ in range(NB_SECOURS):
        c = base64.b32encode(secrets.token_bytes(7)).decode("ascii")[:10]
        codes.append(c[:5] + "-" + c[5:])
    return codes, json.dumps([_empreinte_secours(c) for c in codes])


def codes_restants(enregistres):
    try:
        return len(json.loads(enregistres or "[]"))
    except ValueError:
        return 0


def consommer_secours(enregistres, code):
    """La liste privée du code employé, ou None s'il n'y figure pas."""
    if len(_normaliser_secours(code)) != 10:
        return None
    try:
        liste = json.loads(enregistres or "[]")
    except ValueError:
        return None
    voulu = _empreinte_secours(code)
    reste = [e for e in liste if not hmac.compare_digest(e, voulu)]
    return json.dumps(reste) if len(reste) < len(liste) else None


def uri(secret, email):
    return "otpauth://totp/%s:%s?secret=%s&issuer=%s&algorithm=SHA1&digits=%d&period=%d" % (
        quote(EMETTEUR), quote(email), secret, quote(EMETTEUR), CHIFFRES, PAS)


def qr_svg(texte):
    """Le QR code en image intégrée, ou "" : la clé se saisit aussi à la main."""
    try:
        import segno
        return segno.make(texte, error="m").svg_data_uri(scale=5, border=3, light="#fff")
    except Exception:
        return ""
