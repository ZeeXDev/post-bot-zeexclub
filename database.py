"""
database.py — Stockage local persistant (JSON) pour le bot Telegram.
Les données ne s'effacent PAS automatiquement (sauf si tu appelles delete).
"""

import json
import os
import time
import random
import string
import logging

logger = logging.getLogger(__name__)

DB_FILE = "bot_database.json"

# ==============================================================================
# STRUCTURE DE LA BASE DE DONNÉES
# {
#   "posts": {
#     "817XcG": {
#       "caption": "...",
#       "photo_url": "...",
#       "buttons": [ {"text": "...", "url": "...", "style": "primary", "row": 0} ],
#       "title": "...",
#       "user_id": 123,
#       "created_at": 1700000000.0
#     }
#   }
# }
# ==============================================================================

def _load() -> dict:
    """Charge la base de données depuis le fichier JSON."""
    if not os.path.exists(DB_FILE):
        return {"posts": {}}
    try:
        with open(DB_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"[DB] Erreur lecture: {e}")
        return {"posts": {}}

def _save(data: dict):
    """Sauvegarde la base de données dans le fichier JSON."""
    try:
        with open(DB_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        logger.error(f"[DB] Erreur écriture: {e}")

def _generate_post_id(existing_ids: set) -> str:
    """Génère un ID unique de 6 caractères alphanumériques (ex: 817XcG)."""
    chars = string.ascii_letters + string.digits
    while True:
        post_id = "".join(random.choices(chars, k=6))
        if post_id not in existing_ids:
            return post_id

# ==============================================================================
# API PUBLIQUE
# ==============================================================================

def save_post(post_data: dict) -> str:
    """
    Sauvegarde un post. Retourne l'ID unique généré.

    post_data doit contenir :
    - caption (str)
    - photo_url (str|None)
    - buttons (list[dict]) — voir format ci-dessous
    - title (str)
    - user_id (int)

    Format d'un bouton :
    {
      "text": "Télécharger",
      "url": "https://...",
      "style": "primary",   # primary | success | danger | default
      "row": 0              # indice de ligne (pour la disposition)
    }
    """
    db = _load()
    post_id = _generate_post_id(set(db["posts"].keys()))
    db["posts"][post_id] = {
        **post_data,
        "created_at": time.time()
    }
    _save(db)
    logger.info(f"[DB] Post sauvegardé: {post_id}")
    return post_id

def get_post(post_id: str) -> dict | None:
    """Récupère un post par son ID. Retourne None si introuvable."""
    db = _load()
    return db["posts"].get(post_id)

def delete_post(post_id: str) -> bool:
    """Supprime un post. Retourne True si supprimé, False si introuvable."""
    db = _load()
    if post_id in db["posts"]:
        del db["posts"][post_id]
        _save(db)
        logger.info(f"[DB] Post supprimé: {post_id}")
        return True
    return False

def get_user_posts(user_id: int) -> dict:
    """Retourne tous les posts d'un utilisateur {post_id: post_data}."""
    db = _load()
    return {
        pid: pdata
        for pid, pdata in db["posts"].items()
        if pdata.get("user_id") == user_id
    }

def list_all_posts() -> dict:
    """Retourne tous les posts."""
    db = _load()
    return db["posts"]

def update_post(post_id: str, updates: dict) -> bool:
    """Met à jour un post existant. Retourne True si succès."""
    db = _load()
    if post_id not in db["posts"]:
        return False
    db["posts"][post_id].update(updates)
    _save(db)
    return True
