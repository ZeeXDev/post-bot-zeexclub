import os
import sys
import asyncio
import requests
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import (
    Message, InlineKeyboardMarkup, InlineKeyboardButton,
    InlineQueryResultArticle, InputTextMessageContent,
    InlineQueryResultPhoto, CallbackQuery, ReplyKeyboardMarkup,
    KeyboardButton, ReplyKeyboardRemove
)
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramBadRequest
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
import logging
from html import escape
from datetime import datetime
from flask import Flask
from threading import Thread
import time
import json
from deep_translator import GoogleTranslator
import aiohttp
import re
import random
import string
from collections import defaultdict

import database as db

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app_web = Flask(__name__)

@app_web.route('/')
def home():
    return "Bot TMDB, AniList & Manga | @Godanimes"

@app_web.route('/health')
def health():
    return {"status": "ok", "timestamp": time.time()}

def run_flask():
    port = int(os.environ.get("PORT", 8080))
    app_web.run(host='0.0.0.0', port=port, debug=False, use_reloader=False)

API_KEY = "f2bed62b5977bce26540055276d0046c"
BASE_URL = "https://api.themoviedb.org/3"
LANGUE = "fr-FR"
TIMEOUT_API = 30

ANILIST_URL = "https://graphql.anilist.co"
KITSU_URL = "https://kitsu.io/api/edge"
MANGADEX_URL = "https://api.mangadex.org"

API_ID = 25926022
API_HASH = "30db27d9e56d854fb5e943723268db32"
BOT_TOKEN = "8060384401:AAExVe0W5k0eZsyNQySrXSoXPADMRI1ctdA"

storage = MemoryStorage()
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(storage=storage)
translator = GoogleTranslator(source='auto', target='fr')

GENRES_EMOJI = {
    28: "🔫 Action", 12: "🌍 Aventure", 16: "🎨 Animation", 35: "😂 Comédie",
    80: "🔪 Crime", 99: "📽 Documentaire", 18: "🎭 Drame", 10751: "👪 Familial",
    14: "⚔ Fantaisie", 36: "📜 Historique", 27: "👻 Horreur", 10402: "🎵 Musique",
    9648: "🕵️ Mystère", 10749: "💘 Romance", 878: "👽 Science-Fiction",
    10770: "📺 Téléfilm", 53: "🎭 Thriller", 10752: "💥 Guerre", 37: "🤠 Western",
    10759: "🎬 Action & Aventure", 10762: "👶 Kids", 10763: "🌐 News",
    10764: "🏟 Reality", 10765: "🚀 Sci-Fi & Fantasy", 10766: "📺 Soap",
    10767: "🗣 Talk", 10768: "⚔ War & Politics",
    1001: "😳 Ecchi", 1002: "👨‍👩‍👧‍👦 Harem", 1003: "🌌 Isekai", 1004: "👊 Shounen",
    1005: "💝 Shoujo", 1006: "🎯 Seinen", 1007: "💄 Josei", 1008: "🤖 Mecha",
    1009: "🏫 Slice of Life", 1010: "🎤 Idol", 1011: "🧠 Psychologique",
    1012: "👻 Supernaturel", 1013: "⚔️ Dark Fantasy", 1014: "🤣 Comédie romantique",
    1015: "👮‍♂️ Policier", 1016: "🏟️ Sports", 1017: "🍳 Cuisine", 1018: "🎮 Jeu vidéo",
    1019: "🕰️ Historique", 1020: "🧊 Tranche de vie"
}

ANILIST_GENRES_EMOJI = {
    "Action": "🔫 Action", "Adventure": "🌍 Aventure", "Comedy": "😂 Comédie",
    "Drama": "🎭 Drame", "Ecchi": "😳 Ecchi", "Fantasy": "⚔ Fantaisie",
    "Hentai": "🔞 Hentai", "Horror": "👻 Horreur", "Mahou Shoujo": "✨ Magical Girl",
    "Mecha": "🤖 Mecha", "Music": "🎵 Musique", "Mystery": "🕵️ Mystère",
    "Psychological": "🧠 Psychologique", "Romance": "💘 Romance",
    "Sci-Fi": "👽 Science-Fiction", "Slice of Life": "🏫 Tranche de Vie",
    "Sports": "🏟️ Sports", "Supernatural": "👻 Supernaturel", "Thriller": "🎭 Thriller",
    "Isekai": "🌌 Isekai", "Shounen": "👊 Shounen", "Shoujo": "💝 Shoujo",
    "Seinen": "🎯 Seinen", "Josei": "💄 Josei", "Harem": "👨‍👩‍👧‍👦 Harem"
}

MANGA_GENRES_EMOJI = {
    "Action": "🔫 Action", "Adventure": "🌍 Aventure", "Comedy": "😂 Comédie",
    "Drama": "🎭 Drame", "Ecchi": "😳 Ecchi", "Fantasy": "⚔ Fantaisie",
    "Hentai": "🔞 Hentai", "Horror": "👻 Horreur", "Mahou Shoujo": "✨ Magical Girl",
    "Mecha": "🤖 Mecha", "Music": "🎵 Musique", "Mystery": "🕵️ Mystère",
    "Psychological": "🧠 Psychologique", "Romance": "💘 Romance",
    "Sci-Fi": "👽 Science-Fiction", "Slice of Life": "🏫 Tranche de Vie",
    "Sports": "🏟️ Sports", "Supernatural": "👻 Supernaturel", "Thriller": "🎭 Thriller",
    "Isekai": "🌌 Isekai", "Shounen": "👊 Shounen", "Shoujo": "💝 Shoujo",
    "Seinen": "🎯 Seinen", "Josei": "💄 Josei", "Harem": "👨‍👩‍👧‍👦 Harem",
    "Martial Arts": "🥋 Arts Martiaux", "School": "🏫 Scolaire", "Shoujo Ai": "💞 Shoujo Ai",
    "Shounen Ai": "💙 Shounen Ai", "Yaoi": "🎭 Yaoi", "Yuri": "🌸 Yuri",
    "Vampire": "🧛 Vampire", "Military": "🎖️ Militaire", "Historical": "📜 Historique",
    "Parody": "🎪 Parodie", "Samurai": "⚔️ Samouraï", "Magic": "🔮 Magie"
}

MOIS = {
    1: "janvier", 2: "février", 3: "mars", 4: "avril",
    5: "mai", 6: "juin", 7: "juillet", 8: "août",
    9: "septembre", 10: "octobre", 11: "novembre", 12: "décembre"
}

STYLES = {
    "primary": "🔵 Bleu (Primary)",
    "success": "🟢 Vert (Success)",
    "danger":  "🔴 Rouge (Danger)",
    "default": "⚪ Défaut",
}

# =============================================================================
# ÉTATS FSM
# =============================================================================

class MOStates(StatesGroup):
    waiting_for_image_url    = State()
    waiting_for_button_data  = State()
    waiting_for_button_style = State()
    waiting_for_layout       = State()

class PostStates(StatesGroup):
    waiting_for_post_text    = State()
    waiting_for_button_data  = State()
    waiting_for_button_style = State()
    waiting_for_layout       = State()

# =============================================================================
# STOCKAGE TEMPORAIRE
# =============================================================================

class TemporaryStorage:
    def __init__(self, timeout=600):
        self.timeout = timeout
        self.data = {}
        self.timestamps = {}
        self.last_cleanup = time.time()

    def _cleanup(self):
        now = time.time()
        if now - self.last_cleanup < 30:
            return
        expired = [k for k, t in self.timestamps.items() if now - t > self.timeout]
        for k in expired:
            self.data.pop(k, None)
            self.timestamps.pop(k, None)
        self.last_cleanup = now

    def set(self, user_id, key, value):
        self._cleanup()
        fk = f"{user_id}_{key}"
        self.data[fk] = value
        self.timestamps[fk] = time.time()

    def get(self, user_id, key):
        self._cleanup()
        fk = f"{user_id}_{key}"
        if fk in self.data:
            self.timestamps[fk] = time.time()
            return self.data[fk]
        return None

    def delete(self, user_id, key):
        fk = f"{user_id}_{key}"
        self.data.pop(fk, None)
        self.timestamps.pop(fk, None)

temp_storage = TemporaryStorage(timeout=600)

# =============================================================================
# CONVERSION ENTITIES → HTML (préservation formatage natif Telegram)
# =============================================================================

def entities_to_html(text: str, entities) -> str:
    """
    Convertit texte + entities Telegram en HTML valide.

    Approche : on construit une table d'index UTF-16→Python pour convertir
    correctement les offsets (les emojis hors-BMP comptent pour 2 unités UTF-16
    mais 1 caractère Python). Ensuite on insère les balises aux bons endroits
    et on gère les chevauchements en fermant/rouvrant proprement.
    """
    if not entities:
        return escape(text)

    # --- Construire la table de correspondance UTF-16 unit → index Python ---
    # Chaque caractère Python est encodé en 1 ou 2 unités UTF-16.
    # On construit: utf16_to_py[i] = index Python du caractère qui commence
    # à l'unité UTF-16 i.
    utf16_to_py = {}
    u16_pos = 0
    for py_idx, ch in enumerate(text):
        utf16_to_py[u16_pos] = py_idx
        code_point = ord(ch)
        if code_point > 0xFFFF:  # surrogate pair = 2 unités UTF-16
            u16_pos += 2
        else:
            u16_pos += 1
    # Sentinel : fin du texte
    utf16_to_py[u16_pos] = len(text)

    def u16_to_py(u16: int) -> int:
        """Convertit un offset UTF-16 en index Python, robuste aux emojis."""
        if u16 in utf16_to_py:
            return utf16_to_py[u16]
        # Si on tombe au milieu d'un surrogate pair, on prend le suivant
        while u16 not in utf16_to_py and u16 <= max(utf16_to_py):
            u16 += 1
        return utf16_to_py.get(u16, len(text))

    TAG_MAP = {
        "bold":                  ("<b>",                       "</b>"),
        "italic":                ("<i>",                       "</i>"),
        "underline":             ("<u>",                       "</u>"),
        "strikethrough":         ("<s>",                       "</s>"),
        "spoiler":               ('<span class="tg-spoiler">', "</span>"),
        "code":                  ("<code>",                    "</code>"),
        "pre":                   ("<pre>",                     "</pre>"),
        "blockquote":            ("<blockquote>",              "</blockquote>"),
        "expandable_blockquote": ("<blockquote expandable>",   "</blockquote>"),
    }

    # Construire la liste des entités avec leur span Python et leurs balises
    parsed = []
    for entity in entities:
        etype = entity.type.value if hasattr(entity.type, "value") else str(entity.type)
        start_u16 = entity.offset
        end_u16   = entity.offset + entity.length
        start_py  = u16_to_py(start_u16)
        end_py    = u16_to_py(end_u16)

        if etype in TAG_MAP:
            open_tag, close_tag = TAG_MAP[etype]
        elif etype == "text_link":
            url = escape(entity.url or "")
            open_tag, close_tag = f'<a href="{url}">', "</a>"
        elif etype == "url":
            raw_url = escape(text[start_py:end_py])
            open_tag, close_tag = f'<a href="{raw_url}">', "</a>"
        elif etype == "mention":
            username = escape(text[start_py:end_py].lstrip("@"))
            open_tag, close_tag = f'<a href="https://t.me/{username}">', "</a>"
        else:
            continue  # hashtag, bot_command, phone, email → texte brut

        parsed.append((start_py, end_py, open_tag, close_tag))

    if not parsed:
        return escape(text)

    # Trier : début croissant, puis plus long en premier (parent avant enfant)
    parsed.sort(key=lambda e: (e[0], -(e[1] - e[0])))

    # --- Reconstruction avec gestion des chevauchements ---
    # On collecte tous les points d'intérêt (début/fin d'entité)
    # et on reconstruit segment par segment.
    # Pour les chevauchements, on ferme et rouvre dans le bon ordre.

    result = []
    active = []   # pile : (end_py, open_tag, close_tag), ordre insertion
    entity_idx = 0
    total = len(parsed)
    pos = 0       # position courante dans text (index Python)
    n = len(text)

    # Collecter tous les points d'événement triés
    events = {}
    for sp, ep, otag, ctag in parsed:
        events.setdefault(sp, []).append(("open",  ep, otag, ctag))
        events.setdefault(ep, []).append(("close", ep, otag, ctag))

    all_positions = sorted(set(events.keys()) | {n})

    pos = 0
    # active_stack : liste de (end_py, open_tag, close_tag) dans l'ordre d'ouverture
    active_stack = []

    for event_pos in all_positions:
        # Ajouter le texte brut entre pos et event_pos
        if event_pos > pos:
            result.append(escape(text[pos:event_pos]))
        pos = event_pos

        if event_pos not in events:
            continue

        evts = events[event_pos]

        # Séparer fermetures et ouvertures
        closes = [e for e in evts if e[0] == "close"]
        opens  = [e for e in evts if e[0] == "open"]

        if closes:
            # Trouver les balises à fermer
            # On ferme dans l'ordre LIFO jusqu'à couvrir toutes les fermetures de ce point
            ends_to_close = {e[1] for e in closes}
            to_reopen = []
            # Fermer en ordre inverse d'ouverture
            while active_stack:
                end_p, otag, ctag = active_stack[-1]
                if end_p <= event_pos:
                    active_stack.pop()
                    result.append(ctag)
                    # Ne pas rouvrir si c'est une vraie fermeture ici
                else:
                    # Cette entité continue au-delà — doit être rouverte
                    active_stack.pop()
                    result.append(ctag)
                    to_reopen.append((end_p, otag, ctag))
                # Vérifier si on a couvert toutes les fermetures nécessaires
                remaining = [e for e in active_stack if e[0] in ends_to_close]
                if not remaining:
                    break

            # Rouvrir les entités qui continuaient
            for item in reversed(to_reopen):
                result.append(item[1])  # open_tag
                active_stack.append(item)

        # Ouvrir les nouvelles entités
        for _, end_p, otag, ctag in sorted(opens, key=lambda e: -(e[1] - event_pos)):
            result.append(otag)
            active_stack.append((end_p, otag, ctag))

    # Fermer tout ce qui reste
    for _, _, ctag in reversed(active_stack):
        result.append(ctag)

    # Texte après le dernier événement
    if pos < n:
        result.append(escape(text[pos:]))

    return "".join(result)


def extract_post_content(message: Message):
    """
    Extrait (html_text, photo_file_id) depuis un message quelconque.
    Préserve le formatage natif Telegram via les entities.
    """
    if message.photo:
        raw_text = message.caption or ""
        entities = message.caption_entities or []
        photo_file_id = message.photo[-1].file_id
    else:
        raw_text = message.text or ""
        entities = message.entities or []
        photo_file_id = None

    html_text = entities_to_html(raw_text, entities)
    return html_text, photo_file_id

# =============================================================================
# FONCTIONS UTILITAIRES
# =============================================================================

async def traduire_texte(texte, src='auto', dest='fr'):
    if not texte or texte == "Aucun résumé disponible.":
        return texte
    try:
        texte_propre = re.sub(r'<.*?>', '', texte)
        return GoogleTranslator(source=src, target=dest).translate(texte_propre)
    except Exception as e:
        logger.error(f"Erreur traduction: {e}")
        return texte

async def download_image_hd(url):
    try:
        if not url:
            return None
        if "image.tmdb.org" in url:
            url = url.replace("/w500", "/original").replace("/w780", "/original")
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as response:
                if response.status == 200:
                    from io import BytesIO
                    return BytesIO(await response.read())
    except Exception as e:
        logger.error(f"Erreur download_image_hd: {e}")
        return url

def limiter_texte(texte, limite=1024):
    if len(texte) > limite:
        return texte[:limite - 3] + "..."
    return texte

def limiter_caption(texte: str) -> str:
    """Pour les messages avec photo -> max 1024 caracteres."""
    return limiter_texte(texte, 1024)

def limiter_message(texte: str) -> str:
    """Pour les messages texte seuls -> max 4096 caracteres."""
    return limiter_texte(texte, 4096)

def limiter_auto(texte: str, has_photo: bool) -> str:
    """Applique automatiquement la bonne limite selon s'il y a une photo ou non."""
    return limiter_caption(texte) if has_photo else limiter_message(texte)

def convertir_note_tmdb(note):
    try:
        note = min(10, max(0, float(note)))
        e = int(round(note / 2))
        return "★" * e + "☆" * (5 - e)
    except:
        return "☆☆☆☆☆"

def formater_date(date_str):
    if not date_str or date_str == "Inconnue":
        return "Inconnue"
    try:
        d = datetime.strptime(date_str, "%Y-%m-%d")
        return f"{d.day} {MOIS[d.month]} {d.year}"
    except:
        return date_str

# =============================================================================
# KEYBOARDS
# =============================================================================

def build_keyboard_from_buttons(buttons: list):
    if not buttons:
        return None
    rows = {}
    for btn in buttons:
        row = btn.get("row", 0)
        rows.setdefault(row, []).append(btn)
    keyboard = []
    for row_idx in sorted(rows.keys()):
        row_buttons = []
        for btn in rows[row_idx]:
            style = btn.get("style", "default")
            if style == "default":
                ib = InlineKeyboardButton(text=btn["text"], url=btn["url"])
            else:
                ib = InlineKeyboardButton(text=btn["text"], url=btn["url"], style=style)
            row_buttons.append(ib)
        keyboard.append(row_buttons)
    return InlineKeyboardMarkup(inline_keyboard=keyboard)

def create_image_choice_buttons():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🖼️ Récupérer depuis TMDB", callback_data="mo_tmdb_image")],
        [InlineKeyboardButton(text="📤 Ajouter mon image", callback_data="mo_custom_image")],
        [InlineKeyboardButton(text="❌ Annuler", callback_data="cancel_search")]
    ])

def create_mo_action_buttons(message_id, buttons_list=None, post_id=None):
    builder = InlineKeyboardBuilder()
    label = "➕ Ajouter un autre bouton" if buttons_list else "➕ Ajouter un bouton"
    builder.button(text=label, callback_data=f"mo_add_button_{message_id}")
    if post_id:
        builder.button(text="💾 Post Sauvegardé ✅", callback_data="noop")
    else:
        builder.button(text="💾 Sauvegarder le post", callback_data=f"mo_save_post_{message_id}")
    builder.adjust(1)
    return builder.as_markup()

def create_style_buttons(prefix: str):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔵 Primary (Bleu)",  callback_data=f"{prefix}_primary")],
        [InlineKeyboardButton(text="🟢 Success (Vert)",  callback_data=f"{prefix}_success")],
        [InlineKeyboardButton(text="🔴 Danger (Rouge)",  callback_data=f"{prefix}_danger")],
        [InlineKeyboardButton(text="⚪ Défaut",          callback_data=f"{prefix}_default")],
        [InlineKeyboardButton(text="❌ Annuler",         callback_data="cancel_search")],
    ])

def create_layout_buttons(prefix: str, last_row: int):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(
            text="➡️ Même ligne que le précédent",
            callback_data=f"{prefix}_same_{last_row}"
        )],
        [InlineKeyboardButton(
            text="⬇️ Nouvelle ligne",
            callback_data=f"{prefix}_new_{last_row + 1}"
        )],
        [InlineKeyboardButton(text="❌ Annuler", callback_data="cancel_search")],
    ])

def create_selection_buttons(results, source="tmdb"):
    builder = InlineKeyboardBuilder()
    for result in results:
        if source == "tmdb":
            media_type = result.get("media_type")
            title = result.get("title") or result.get("name") or "Sans titre"
            year = result.get("release_date", result.get("first_air_date", ""))[:4]
            emoji = "🎬" if media_type == "movie" else "📺"
            btn_text = f"{emoji} {title}" + (f" ({year})" if year else "")
            if len(btn_text) > 35:
                btn_text = btn_text[:32] + "..."
            builder.button(text=btn_text, callback_data=f"select_{media_type}_{result['id']}")
    builder.button(text="❌ Annuler", callback_data="cancel_search")
    builder.adjust(1)
    return builder.as_markup()

# =============================================================================
# FORMATER /mo + APERÇU
# =============================================================================

async def formater_reponse_mo(details, media_type, custom_image_url=None):
    titre = details.get("title") or details.get("name") or "Inconnu"
    titre_original = details.get("original_title") or details.get("original_name") or titre
    date_sortie = details.get("release_date") or details.get("first_air_date") or "Inconnue"
    date_formatee = formater_date(date_sortie)
    genres = " / ".join([GENRES_EMOJI.get(g["id"], g["name"]) for g in details.get("genres", [])]) or "Inconnu"
    note = convertir_note_tmdb(details.get("vote_average", 0))
    episode_count = details.get("number_of_episodes") if media_type == "tv" else None

    resume = details.get("overview", "Aucun résumé disponible.")
    if resume != "Aucun résumé disponible." and "en" in details.get("original_language", ""):
        resume = await traduire_texte(resume, "en", "fr")
    resume_court = escape(resume[:500] + "..." if len(resume) > 500 else resume)

    texte = (
        f"<blockquote>🎬 𝗧𝗶𝘁𝗿𝗲: <a href='t.me/WorldZPrime'>{escape(titre)}</a></blockquote>\n"
        f"🌐 𝗧𝗶𝘁𝗿𝗲 𝗢𝗿𝗶𝗴𝗶𝗻𝗮𝗹: {escape(titre_original)}\n\n"
        f"☾ - 𝗚𝗲𝗻𝗿𝗲𝘀: {escape(genres)}\n"
        f"☾ - 𝗦𝗼𝗿𝘁𝗶𝗲: {escape(date_formatee)}\n"
    )
    if media_type == "tv" and episode_count:
        texte += f"☾ - 𝗘‌𝗽𝗶𝘀𝗼𝗱𝗲𝘀 𝗧𝗼𝘁𝗮𝗹: {escape(str(episode_count))}\n"
    texte += (
        f"☾ - 𝗡𝗼𝘁𝗲: {note}\n\n"
        f"╔═══『 ✦ 』═══╗\n"
        f"    <b>@WorldZPrime</b>\n"
        f"╚═══『 ✦ 』═══╝\n\n"
        f"<blockquote expandable>𝗥𝗲𝘀𝘂𝗺𝗲‌:\n{resume_court}</blockquote>"
    )

    poster_url = custom_image_url
    if not poster_url:
        pp = details.get("poster_path")
        if pp:
            poster_url = f"https://image.tmdb.org/t/p/original{pp}"

    return {"texte": texte, "poster": poster_url, "titre": titre, "details": details, "media_type": media_type}

async def send_mo_preview(message: Message, formatted_data, buttons=None):
    if formatted_data["poster"]:
        img = await download_image_hd(formatted_data["poster"])
        try:
            if img and hasattr(img, "read"):
                return await message.answer_photo(
                    photo=types.BufferedInputFile(img.read(), filename="poster.jpg"),
                    caption=limiter_caption(formatted_data["texte"]),
                    parse_mode=ParseMode.HTML, reply_markup=buttons
                )
            else:
                return await message.answer_photo(
                    photo=formatted_data["poster"],
                    caption=limiter_caption(formatted_data["texte"]),
                    parse_mode=ParseMode.HTML, reply_markup=buttons
                )
        except Exception as e:
            logger.error(f"Erreur envoi image: {e}")
    return await message.answer(
        limiter_message(formatted_data["texte"]),
        parse_mode=ParseMode.HTML, reply_markup=buttons
    )

# =============================================================================
# /start
# =============================================================================

@dp.message(Command("start", "aide", "help"))
async def demarrage(message: Message):
    try:
        bot_me = await bot.get_me()
        await message.answer(
            "🍿 <b>Bienvenue !</b>\n\n"
            "<b>Commandes :</b>\n"
            "• <code>/mo &lt;titre&gt;</code> — post TMDB avec boutons colorés\n"
            "• <code>/post</code> — post libre (formatage natif préservé)\n"
            "• <code>/send &lt;ID&gt; &lt;canal&gt;</code> — envoyer un post dans un canal\n"
            "• <code>/cancel</code> — annuler l'opération en cours\n\n"
            "📱 <b>Mode Inline :</b>\n"
            f"<code>@{bot_me.username} ID</code> pour envoyer un post\n"
            f"Exemple: <code>@{bot_me.username} 817XcG</code>",
            parse_mode=ParseMode.HTML
        )
    except Exception as e:
        logger.error(f"Erreur start: {e}")

# =============================================================================
# /mo
# =============================================================================

@dp.message(Command("mo"))
async def command_mo(message: Message, state: FSMContext):
    try:
        parts = message.text.split()
        if len(parts) < 2:
            return await message.answer(
                "❌ Utilisation: <code>/mo &lt;titre film/série&gt;</code>",
                parse_mode=ParseMode.HTML
            )
        requete = " ".join(parts[1:]).strip()
        if len(requete) < 3:
            return await message.answer("🔍 Minimum 3 caractères.")

        msg = await message.answer("🔍 Recherche TMDB en cours...")
        results = await rechercher_media_multiple(requete)

        if results is None:
            return await msg.edit_text("🌐 Problème de connexion TMDB.")
        if not results:
            return await msg.edit_text("❌ Aucun résultat.")

        user_id = message.from_user.id

        if len(results) == 1:
            r = results[0]
            details = await get_media_details(r["media_type"], r["id"])
            if details:
                temp_storage.set(user_id, "mo_search_data", {
                    "details": details, "media_type": r["media_type"],
                    "media_id": r["id"], "query": requete
                })
                await msg.edit_text(
                    f"🎭 <b>Trouvé : \"{details.get('title') or details.get('name')}\"</b>\n\n"
                    "🖼️ Comment obtenir l'image ?",
                    reply_markup=create_image_choice_buttons(), parse_mode=ParseMode.HTML
                )
        else:
            await msg.edit_text(
                f"🎭 <b>{len(results)} résultats pour \"{requete}\"</b>\n\nChoisissez :",
                reply_markup=create_selection_buttons(results), parse_mode=ParseMode.HTML
            )
            temp_storage.set(user_id, "mo_results", {"results": results, "query": requete})
    except Exception as e:
        logger.error(f"Erreur /mo: {e}")
        await message.answer("❌ Erreur lors de la recherche.")

@dp.callback_query(F.data == "mo_tmdb_image")
async def mo_tmdb_image_callback(callback: CallbackQuery, state: FSMContext):
    try:
        user_id = callback.from_user.id
        search_data = temp_storage.get(user_id, "mo_search_data")
        if not search_data:
            return await callback.answer("❌ Session expirée", show_alert=True)

        await callback.answer("✅ Image TMDB...")
        await callback.message.delete()

        formatted = await formater_reponse_mo(search_data["details"], search_data["media_type"])
        msg = await send_mo_preview(callback.message, formatted)

        temp_storage.set(user_id, "mo_preview_data", {
            "formatted": formatted, "message_id": msg.message_id,
            "buttons_list": [], "search_data": search_data
        })
        await callback.message.answer(
            "✨ <b>Post créé !</b>\n\nQue faire ?",
            reply_markup=create_mo_action_buttons(msg.message_id), parse_mode=ParseMode.HTML
        )
    except Exception as e:
        logger.error(f"Erreur mo_tmdb_image: {e}")

@dp.callback_query(F.data == "mo_custom_image")
async def mo_custom_image_callback(callback: CallbackQuery, state: FSMContext):
    try:
        user_id = callback.from_user.id
        if not temp_storage.get(user_id, "mo_search_data"):
            return await callback.answer("❌ Session expirée", show_alert=True)
        await callback.answer()
        await callback.message.edit_text(
            "📤 Envoyez l'URL de votre image.\n\n"
            "Exemple: <code>https://image.tmdb.org/t/p/original/xxx.jpg</code>\n\n"
            "❌ /cancel pour annuler", parse_mode=ParseMode.HTML
        )
        await state.set_state(MOStates.waiting_for_image_url)
    except Exception as e:
        logger.error(f"Erreur mo_custom_image: {e}")

@dp.message(MOStates.waiting_for_image_url)
async def handle_image_url(message: Message, state: FSMContext):
    try:
        user_id = message.from_user.id
        search_data = temp_storage.get(user_id, "mo_search_data")
        if not search_data:
            await message.answer("❌ Session expirée. Relancez /mo")
            return await state.clear()

        image_url = message.text.strip()
        if not image_url.startswith(("http://", "https://")):
            return await message.answer("❌ URL invalide.")

        formatted = await formater_reponse_mo(search_data["details"], search_data["media_type"], image_url)
        await message.delete()
        await state.clear()

        msg = await send_mo_preview(message, formatted)
        temp_storage.set(user_id, "mo_preview_data", {
            "formatted": formatted, "message_id": msg.message_id,
            "buttons_list": [], "search_data": search_data
        })
        await message.answer(
            "✨ <b>Post créé avec votre image !</b>\n\nQue faire ?",
            reply_markup=create_mo_action_buttons(msg.message_id), parse_mode=ParseMode.HTML
        )
    except Exception as e:
        logger.error(f"Erreur handle_image_url: {e}")
        await state.clear()

# --- Boutons /mo ---

@dp.callback_query(F.data.startswith("mo_add_button_"))
async def mo_add_button_callback(callback: CallbackQuery, state: FSMContext):
    try:
        message_id = int(callback.data.split("_")[3])
        user_id = callback.from_user.id
        if not temp_storage.get(user_id, "mo_preview_data"):
            return await callback.answer("❌ Session expirée", show_alert=True)
        await callback.answer()
        await state.update_data(edit_message_id=message_id)
        await state.set_state(MOStates.waiting_for_button_data)
        await callback.message.edit_text(
            "🔗 <b>Nouveau bouton</b>\n\n"
            "Format : <code>Texte - URL</code>\n\n"
            "Exemple : <code>Télécharger - https://t.me/worldzprime</code>\n\n"
            "❌ /cancel pour annuler", parse_mode=ParseMode.HTML
        )
    except Exception as e:
        logger.error(f"Erreur mo_add_button: {e}")

@dp.message(MOStates.waiting_for_button_data)
async def handle_mo_button_data(message: Message, state: FSMContext):
    try:
        user_id = message.from_user.id
        if not temp_storage.get(user_id, "mo_preview_data"):
            await message.answer("❌ Session expirée.")
            return await state.clear()

        raw = message.text.strip()
        if " - " not in raw:
            return await message.answer("❌ Format invalide: <code>Texte - URL</code>", parse_mode=ParseMode.HTML)

        btn_text, btn_url = (p.strip() for p in raw.split(" - ", 1))
        if not btn_url.startswith(("http://", "https://")):
            return await message.answer("❌ URL invalide.")

        state_data = await state.get_data()
        edit_msg_id = state_data.get("edit_message_id")
        await state.update_data(pending_button_text=btn_text, pending_button_url=btn_url)
        await state.set_state(MOStates.waiting_for_button_style)
        await message.delete()

        await message.answer(
            f"🎨 <b>Couleur du bouton</b>\n\nBouton : <code>{btn_text}</code>",
            reply_markup=create_style_buttons(f"mo_style_{edit_msg_id}"),
            parse_mode=ParseMode.HTML
        )
    except Exception as e:
        logger.error(f"Erreur handle_mo_button_data: {e}")
        await state.clear()

@dp.callback_query(F.data.startswith("mo_style_"))
async def mo_style_callback(callback: CallbackQuery, state: FSMContext):
    """Style choisi pour /mo → demander layout si ce n'est pas le 1er bouton."""
    try:
        # Format: mo_style_{message_id}_{style}
        parts = callback.data.split("_")
        style = parts[-1]
        message_id = int(parts[-2])

        user_id = callback.from_user.id
        state_data = await state.get_data()
        btn_text = state_data.get("pending_button_text")
        btn_url = state_data.get("pending_button_url")

        preview_data = temp_storage.get(user_id, "mo_preview_data")
        if not preview_data or not btn_text:
            return await callback.answer("❌ Session expirée", show_alert=True)

        buttons_list = preview_data.get("buttons_list", [])

        if not buttons_list:
            # 1er bouton → pas de question layout
            buttons_list.append({"text": btn_text, "url": btn_url, "style": style, "row": 0})
            preview_data["buttons_list"] = buttons_list
            temp_storage.set(user_id, "mo_preview_data", preview_data)
            await state.clear()
            await _mo_apply_buttons(callback, message_id, buttons_list)
        else:
            last_row = max(b["row"] for b in buttons_list)
            await state.update_data(pending_style=style)
            await state.set_state(MOStates.waiting_for_layout)
            await callback.message.edit_text(
                f"📐 <b>Disposition du bouton</b>\n\nOù placer <code>{btn_text}</code> ?",
                reply_markup=create_layout_buttons(f"mo_layout_{message_id}", last_row),
                parse_mode=ParseMode.HTML
            )

        await callback.answer()
    except Exception as e:
        logger.error(f"Erreur mo_style_callback: {e}")
        await state.clear()

@dp.callback_query(F.data.startswith("mo_layout_"))
async def mo_layout_callback(callback: CallbackQuery, state: FSMContext):
    """Disposition choisie pour /mo."""
    try:
        # Format: mo_layout_{message_id}_same_{row} ou mo_layout_{message_id}_new_{row}
        parts = callback.data.split("_")
        message_id = int(parts[2])
        # parts[3] = same | new, parts[4] = row
        row = int(parts[4])

        user_id = callback.from_user.id
        state_data = await state.get_data()
        btn_text = state_data.get("pending_button_text")
        btn_url = state_data.get("pending_button_url")
        style = state_data.get("pending_style", "default")

        preview_data = temp_storage.get(user_id, "mo_preview_data")
        if not preview_data or not btn_text:
            return await callback.answer("❌ Session expirée", show_alert=True)

        buttons_list = preview_data.get("buttons_list", [])
        buttons_list.append({"text": btn_text, "url": btn_url, "style": style, "row": row})
        preview_data["buttons_list"] = buttons_list
        temp_storage.set(user_id, "mo_preview_data", preview_data)
        await state.clear()
        await _mo_apply_buttons(callback, message_id, buttons_list)
        await callback.answer()
    except Exception as e:
        logger.error(f"Erreur mo_layout_callback: {e}")
        await state.clear()

async def _mo_apply_buttons(callback: CallbackQuery, message_id: int, buttons_list: list):
    """Applique les boutons sur le post et affiche le menu d'action."""
    built_kb = build_keyboard_from_buttons(buttons_list)
    try:
        await bot.edit_message_reply_markup(
            chat_id=callback.message.chat.id,
            message_id=message_id,
            reply_markup=built_kb
        )
    except TelegramBadRequest:
        pass

    summary = "\n".join(
        [f"• <code>{b['text']}</code> — {STYLES.get(b['style'], b['style'])} (ligne {b['row']+1})"
         for b in buttons_list]
    )
    await callback.message.edit_text(
        f"✅ <b>Bouton ajouté !</b>\n\n<b>Boutons :</b>\n{summary}\n\n"
        f"Vous pouvez ajouter d'autres boutons ou sauvegarder.",
        reply_markup=create_mo_action_buttons(message_id, buttons_list),
        parse_mode=ParseMode.HTML
    )

@dp.callback_query(F.data.startswith("mo_save_post_"))
async def mo_save_post_callback(callback: CallbackQuery):
    try:
        message_id = int(callback.data.split("_")[3])
        user_id = callback.from_user.id
        preview_data = temp_storage.get(user_id, "mo_preview_data")
        if not preview_data:
            return await callback.answer("❌ Session expirée", show_alert=True)

        post_id = db.save_post({
            "caption": preview_data["formatted"]["texte"],
            "photo_url": preview_data["formatted"].get("poster"),
            "photo_file_id": None,
            "buttons": preview_data.get("buttons_list", []),
            "title": preview_data["formatted"].get("titre"),
            "user_id": user_id,
        })

        bot_me = await bot.get_me()
        await callback.answer(f"✅ Sauvegardé ! ID: {post_id}", show_alert=True)

        try:
            await callback.message.edit_reply_markup(
                reply_markup=create_mo_action_buttons(message_id, preview_data.get("buttons_list", []), post_id=post_id)
            )
        except TelegramBadRequest:
            pass

        await callback.message.answer(
            f"💾 <b>Post sauvegardé !</b>\n\n"
            f"🆔 ID : <code>{post_id}</code>\n\n"
            f"<b>Inline :</b> <code>@{bot_me.username} {post_id}</code>\n"
            f"<b>Canal :</b> <code>/send {post_id} @votre_canal</code>\n\n"
            f"<i>Sauvegardé définitivement.</i>",
            parse_mode=ParseMode.HTML
        )
    except Exception as e:
        logger.error(f"Erreur mo_save_post: {e}")

# =============================================================================
# /post
# =============================================================================

@dp.message(Command("post"))
async def command_post(message: Message, state: FSMContext):
    """Crée un post libre — le formatage natif Telegram est préservé automatiquement."""
    try:
        await state.clear()
        user_id = message.from_user.id
        for key in ["post_data", "post_pending_button"]:
            temp_storage.delete(user_id, key)

        await state.set_state(PostStates.waiting_for_post_text)
        await message.answer(
            "📝 <b>Création d'un post</b>\n\n"
            "Envoyez votre message directement — le formatage que vous tapez\n"
            "(gras, italique, souligné, liens…) sera préservé <b>exactement</b>.\n\n"
            "Vous pouvez aussi envoyer une <b>photo avec légende</b>.\n\n"
            "❌ /cancel pour annuler",
            parse_mode=ParseMode.HTML
        )
    except Exception as e:
        logger.error(f"Erreur /post: {e}")

@dp.message(PostStates.waiting_for_post_text)
async def handle_post_text(message: Message, state: FSMContext):
    try:
        user_id = message.from_user.id

        # Extraire le contenu en préservant le formatage natif
        html_text, photo_file_id = extract_post_content(message)

        if not html_text.strip():
            return await message.answer("❌ Le post ne peut pas être vide.")

        post_data = {
            "caption": html_text,
            "photo_file_id": photo_file_id,
            "photo_url": None,
            "buttons": [],
            "user_id": user_id,
        }
        temp_storage.set(user_id, "post_data", post_data)
        await state.set_state(PostStates.waiting_for_button_data)

        # Afficher l'aperçu fidèle
        try:
            if photo_file_id:
                await message.answer_photo(
                    photo=photo_file_id,
                    caption=limiter_caption(html_text),
                    parse_mode=ParseMode.HTML
                )
            else:
                await message.answer(limiter_message(html_text), parse_mode=ParseMode.HTML)
        except Exception:
            pass  # L'aperçu peut échouer si le HTML est invalide, ça ne bloque pas

        preview_kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="➕ Ajouter un bouton", callback_data="post_add_button")],
            [InlineKeyboardButton(text="💾 Sauvegarder sans bouton", callback_data="post_save")],
            [InlineKeyboardButton(text="❌ Annuler", callback_data="cancel_search")],
        ])
        await message.answer(
            "✅ <b>Post reçu !</b> Aperçu affiché ci-dessus.\n\nAjouter des boutons ?",
            reply_markup=preview_kb, parse_mode=ParseMode.HTML
        )
    except Exception as e:
        logger.error(f"Erreur handle_post_text: {e}")
        await state.clear()

@dp.callback_query(F.data == "post_add_button")
async def post_add_button_callback(callback: CallbackQuery, state: FSMContext):
    try:
        user_id = callback.from_user.id
        if not temp_storage.get(user_id, "post_data"):
            return await callback.answer("❌ Session expirée", show_alert=True)
        await callback.answer()
        await state.set_state(PostStates.waiting_for_button_data)
        await callback.message.edit_text(
            "🔗 <b>Nouveau bouton</b>\n\n"
            "Format : <code>Texte - URL</code>\n\n"
            "Exemple : <code>Regarder - https://t.me/worldzprime</code>\n\n"
            "❌ /cancel pour annuler", parse_mode=ParseMode.HTML
        )
    except Exception as e:
        logger.error(f"Erreur post_add_button: {e}")

@dp.message(PostStates.waiting_for_button_data)
async def handle_post_button_data(message: Message, state: FSMContext):
    try:
        user_id = message.from_user.id
        if not temp_storage.get(user_id, "post_data"):
            await message.answer("❌ Session expirée.")
            return await state.clear()

        raw = message.text.strip()
        if " - " not in raw:
            return await message.answer("❌ Format invalide: <code>Texte - URL</code>", parse_mode=ParseMode.HTML)

        btn_text, btn_url = (p.strip() for p in raw.split(" - ", 1))
        if not btn_url.startswith(("http://", "https://")):
            return await message.answer("❌ URL invalide.")

        await message.delete()
        temp_storage.set(user_id, "post_pending_button", {"text": btn_text, "url": btn_url})
        await state.set_state(PostStates.waiting_for_button_style)

        await message.answer(
            f"🎨 <b>Couleur du bouton</b>\n\nBouton : <code>{btn_text}</code>",
            reply_markup=create_style_buttons("post_style"), parse_mode=ParseMode.HTML
        )
    except Exception as e:
        logger.error(f"Erreur handle_post_button_data: {e}")
        await state.clear()

@dp.callback_query(F.data.startswith("post_style_"))
async def post_style_callback(callback: CallbackQuery, state: FSMContext):
    try:
        style = callback.data.split("_")[-1]
        user_id = callback.from_user.id

        post_data = temp_storage.get(user_id, "post_data")
        pending = temp_storage.get(user_id, "post_pending_button")
        if not post_data or not pending:
            return await callback.answer("❌ Session expirée", show_alert=True)

        buttons = post_data.get("buttons", [])

        if not buttons:
            # 1er bouton → row 0 direct
            pending["style"] = style
            pending["row"] = 0
            buttons.append(pending)
            post_data["buttons"] = buttons
            temp_storage.set(user_id, "post_data", post_data)
            temp_storage.delete(user_id, "post_pending_button")
            await state.set_state(PostStates.waiting_for_button_data)
            await _post_show_action_menu(callback, user_id, style)
        else:
            last_row = max(b["row"] for b in buttons)
            pending["style"] = style
            temp_storage.set(user_id, "post_pending_button", pending)
            await state.set_state(PostStates.waiting_for_layout)
            await callback.message.edit_text(
                f"📐 <b>Disposition</b>\n\nOù placer <code>{pending['text']}</code> ?",
                reply_markup=create_layout_buttons("post_layout", last_row),
                parse_mode=ParseMode.HTML
            )

        await callback.answer()
    except Exception as e:
        logger.error(f"Erreur post_style_callback: {e}")
        await state.clear()

@dp.callback_query(F.data.startswith("post_layout_"))
async def post_layout_callback(callback: CallbackQuery, state: FSMContext):
    try:
        # Format: post_layout_same_{row} ou post_layout_new_{row}
        parts = callback.data.split("_")
        row = int(parts[3])

        user_id = callback.from_user.id
        post_data = temp_storage.get(user_id, "post_data")
        pending = temp_storage.get(user_id, "post_pending_button")
        if not post_data or not pending:
            return await callback.answer("❌ Session expirée", show_alert=True)

        pending["row"] = row
        buttons = post_data.get("buttons", [])
        buttons.append(pending)
        post_data["buttons"] = buttons
        temp_storage.set(user_id, "post_data", post_data)
        temp_storage.delete(user_id, "post_pending_button")
        await state.set_state(PostStates.waiting_for_button_data)
        await _post_show_action_menu(callback, user_id, pending.get("style", "default"))
        await callback.answer()
    except Exception as e:
        logger.error(f"Erreur post_layout_callback: {e}")
        await state.clear()

async def _post_show_action_menu(callback: CallbackQuery, user_id: int, last_style: str):
    post_data = temp_storage.get(user_id, "post_data")
    buttons_list = post_data.get("buttons", [])
    summary = "\n".join(
        [f"• <code>{b['text']}</code> — {STYLES.get(b['style'], b['style'])} (ligne {b['row']+1})"
         for b in buttons_list]
    )
    action_kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➕ Ajouter un autre bouton", callback_data="post_add_button")],
        [InlineKeyboardButton(text="👁️ Aperçu du post", callback_data="post_preview")],
        [InlineKeyboardButton(text="💾 Sauvegarder", callback_data="post_save")],
        [InlineKeyboardButton(text="❌ Annuler", callback_data="cancel_search")],
    ])
    await callback.message.edit_text(
        f"✅ <b>Bouton ajouté !</b> — {STYLES.get(last_style, last_style)}\n\n"
        f"<b>Boutons :</b>\n{summary}\n\nQue faire ?",
        reply_markup=action_kb, parse_mode=ParseMode.HTML
    )

@dp.callback_query(F.data == "post_preview")
async def post_preview_callback(callback: CallbackQuery):
    try:
        user_id = callback.from_user.id
        post_data = temp_storage.get(user_id, "post_data")
        if not post_data:
            return await callback.answer("❌ Session expirée", show_alert=True)
        await callback.answer("👁️ Aperçu...")

        kb = build_keyboard_from_buttons(post_data.get("buttons", []))
        caption = post_data.get("caption", "")
        photo_file_id = post_data.get("photo_file_id")

        if photo_file_id:
            await callback.message.answer_photo(
                photo=photo_file_id, caption=limiter_caption(caption),
                parse_mode=ParseMode.HTML, reply_markup=kb
            )
        else:
            await callback.message.answer(limiter_message(caption), parse_mode=ParseMode.HTML, reply_markup=kb)

        action_kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="➕ Ajouter un bouton", callback_data="post_add_button")],
            [InlineKeyboardButton(text="💾 Sauvegarder", callback_data="post_save")],
            [InlineKeyboardButton(text="❌ Annuler", callback_data="cancel_search")],
        ])
        await callback.message.answer("Que faire ensuite ?", reply_markup=action_kb)
    except Exception as e:
        logger.error(f"Erreur post_preview: {e}")

@dp.callback_query(F.data == "post_save")
async def post_save_callback(callback: CallbackQuery, state: FSMContext):
    try:
        user_id = callback.from_user.id
        post_data = temp_storage.get(user_id, "post_data")
        if not post_data:
            return await callback.answer("❌ Session expirée", show_alert=True)

        post_id = db.save_post(post_data)
        await state.clear()
        temp_storage.delete(user_id, "post_data")
        temp_storage.delete(user_id, "post_pending_button")

        bot_me = await bot.get_me()
        await callback.answer(f"✅ Sauvegardé : {post_id}", show_alert=True)
        await callback.message.edit_text(
            f"💾 <b>Post sauvegardé !</b>\n\n"
            f"🆔 ID : <code>{post_id}</code>\n\n"
            f"<b>Inline :</b> <code>@{bot_me.username} {post_id}</code>\n"
            f"<b>Canal :</b> <code>/send {post_id} @votre_canal</code>\n\n"
            f"<i>Sauvegardé définitivement.</i>",
            parse_mode=ParseMode.HTML
        )
    except Exception as e:
        logger.error(f"Erreur post_save: {e}")

# =============================================================================
# /send — envoyer un post dans un canal
# =============================================================================

@dp.message(Command("send"))
async def command_send(message: Message):
    """
    /send {post_id} {channel}
    Exemples :
      /send 817XcG @kingceyy
      /send 817XcG -1001234567890
    """
    try:
        parts = message.text.split()
        if len(parts) < 3:
            return await message.answer(
                "❌ <b>Utilisation :</b>\n"
                "<code>/send &lt;ID&gt; &lt;canal&gt;</code>\n\n"
                "<b>Exemples :</b>\n"
                "<code>/send 817XcG @kingceyy</code>\n"
                "<code>/send 817XcG -1001234567890</code>",
                parse_mode=ParseMode.HTML
            )

        post_id = parts[1].strip()
        channel = parts[2].strip()

        if not (channel.startswith("@") or channel.lstrip("-").isdigit()):
            return await message.answer(
                "❌ Canal invalide. Utilisez <code>@username</code> ou l'ID numérique du canal.",
                parse_mode=ParseMode.HTML
            )

        post_data = db.get_post(post_id)
        if not post_data:
            return await message.answer(
                f"❌ Aucun post trouvé avec l'ID <code>{post_id}</code>.",
                parse_mode=ParseMode.HTML
            )

        caption = post_data.get("caption", "")
        photo_url = post_data.get("photo_url")
        photo_file_id = post_data.get("photo_file_id")
        kb = build_keyboard_from_buttons(post_data.get("buttons", []))

        chat_id = int(channel) if channel.lstrip("-").isdigit() else channel

        try:
            if photo_file_id:
                await bot.send_photo(
                    chat_id=chat_id, photo=photo_file_id,
                    caption=limiter_caption(caption), parse_mode=ParseMode.HTML, reply_markup=kb
                )
            elif photo_url:
                img = await download_image_hd(photo_url)
                if img and hasattr(img, "read"):
                    await bot.send_photo(
                        chat_id=chat_id,
                        photo=types.BufferedInputFile(img.read(), filename="post.jpg"),
                        caption=limiter_caption(caption), parse_mode=ParseMode.HTML, reply_markup=kb
                    )
                else:
                    await bot.send_photo(
                        chat_id=chat_id, photo=photo_url,
                        caption=limiter_caption(caption), parse_mode=ParseMode.HTML, reply_markup=kb
                    )
            else:
                await bot.send_message(
                    chat_id=chat_id, text=limiter_message(caption),
                    parse_mode=ParseMode.HTML, reply_markup=kb
                )

            await message.answer(
                f"✅ <b>Post envoyé dans {escape(channel)} !</b>\n\n"
                f"🆔 ID du post : <code>{post_id}</code>",
                parse_mode=ParseMode.HTML
            )

        except TelegramBadRequest as e:
            await message.answer(
                f"❌ <b>Erreur d'envoi :</b> {escape(str(e))}\n\n"
                f"⚠️ Vérifiez que le bot est <b>administrateur</b> de {escape(channel)} "
                f"avec la permission <i>Publier des messages</i>.",
                parse_mode=ParseMode.HTML
            )
        except Exception as e:
            await message.answer(f"❌ <b>Erreur :</b> {escape(str(e))}", parse_mode=ParseMode.HTML)

    except Exception as e:
        logger.error(f"Erreur /send: {e}")
        await message.answer("❌ Erreur inattendue.")

# =============================================================================
# CALLBACKS COMMUNS
# =============================================================================

@dp.callback_query(F.data == "cancel_search")
async def cancel_search(callback: CallbackQuery, state: FSMContext):
    try:
        user_id = callback.from_user.id
        for key in ["mo_search_data", "mo_preview_data", "mo_results",
                    "post_data", "post_pending_button"]:
            temp_storage.delete(user_id, key)
        await state.clear()
        await callback.answer("Annulé")
        await callback.message.delete()
    except Exception as e:
        logger.error(f"Erreur cancel_search: {e}")

@dp.callback_query(F.data == "noop")
async def noop_callback(callback: CallbackQuery):
    await callback.answer()

@dp.message(Command("cancel"))
async def cancel_command(message: Message, state: FSMContext):
    try:
        user_id = message.from_user.id
        for key in ["mo_search_data", "mo_preview_data", "mo_results",
                    "post_data", "post_pending_button"]:
            temp_storage.delete(user_id, key)
        await state.clear()
        await message.answer("❌ Opération annulée.")
    except Exception as e:
        logger.error(f"Erreur /cancel: {e}")

# =============================================================================
# CALLBACK sélection TMDB
# =============================================================================

@dp.callback_query(F.data.startswith("select_"))
async def select_callback(callback: CallbackQuery, state: FSMContext):
    try:
        data = callback.data.split("_")
        if len(data) < 3:
            return await callback.answer("❌ Données invalides", show_alert=True)

        source = data[1]
        user_id = callback.from_user.id

        if source in ("movie", "tv"):
            mo_results = temp_storage.get(user_id, "mo_results")
            if mo_results:
                media_type = source
                media_id = int(data[2])
                details = await get_media_details(media_type, media_id)
                if not details:
                    return await callback.answer("❌ Erreur de chargement", show_alert=True)

                await callback.answer("✅ Chargement...")
                await callback.message.delete()

                temp_storage.set(user_id, "mo_search_data", {
                    "details": details, "media_type": media_type,
                    "media_id": media_id, "query": mo_results.get("query", "")
                })
                temp_storage.delete(user_id, "mo_results")

                await callback.message.answer(
                    f"🎭 <b>Trouvé : \"{details.get('title') or details.get('name')}\"</b>\n\n"
                    "🖼️ Comment obtenir l'image ?",
                    reply_markup=create_image_choice_buttons(), parse_mode=ParseMode.HTML
                )
    except Exception as e:
        logger.error(f"Erreur select_callback: {e}")
        await callback.answer("❌ Erreur", show_alert=True)

# =============================================================================
# MODE INLINE
# =============================================================================

@dp.inline_query()
async def inline_query_handler(inline_query: types.InlineQuery):
    try:
        query = inline_query.query.strip()
        if not query:
            return

        if re.match(r'^[A-Za-z0-9]{6}$', query):
            post_data = db.get_post(query)
            if post_data:
                kb = build_keyboard_from_buttons(post_data.get("buttons", []))
                photo_url = post_data.get("photo_url")
                caption = post_data.get("caption", "")
                title = post_data.get("title", "Post sauvegardé")

                if photo_url and photo_url.startswith("http"):
                    results = [types.InlineQueryResultPhoto(
                        id=f"post_{query}", photo_url=photo_url,
                        thumbnail_url=photo_url, title=title,
                        description=f"🆔 {query}",
                        caption=limiter_caption(caption), parse_mode=ParseMode.HTML,
                        reply_markup=kb
                    )]
                else:
                    results = [types.InlineQueryResultArticle(
                        id=f"post_{query}", title=title, description=f"🆔 {query}",
                        input_message_content=InputTextMessageContent(
                            message_text=limiter_message(caption), parse_mode=ParseMode.HTML
                        ),
                        reply_markup=kb
                    )]
                await inline_query.answer(results, cache_time=60)
                return

        results = await rechercher_media_multiple(query)
        if not results:
            return

        inline_results = []
        for result in results[:8]:
            media_type = result.get("media_type")
            title = result.get("title") or result.get("name") or "Sans titre"
            year = result.get("release_date", result.get("first_air_date", ""))[:4]
            details = await get_media_details(media_type, result["id"])
            if not details:
                continue
            formatted = await formater_reponse_mo(details, media_type)
            inline_results.append(
                types.InlineQueryResultPhoto(
                    id=f"search_{result['id']}_{int(time.time())}",
                    photo_url=formatted["poster"] or "https://via.placeholder.com/300x450?text=No+Image",
                    thumbnail_url=formatted["poster"] or "https://via.placeholder.com/100x150?text=No+Image",
                    title=title,
                    description=f"{media_type.upper()} • {year}" if year else media_type.upper(),
                    caption=limiter_caption(formatted["texte"]),
                    parse_mode=ParseMode.HTML
                )
            )

        if inline_results:
            await inline_query.answer(inline_results, cache_time=300)
    except Exception as e:
        logger.error(f"Erreur inline_query: {e}")

# =============================================================================
# FONCTIONS TMDB
# =============================================================================

async def rechercher_media_multiple(query):
    try:
        response = requests.get(
            f"{BASE_URL}/search/multi",
            params={"api_key": API_KEY, "query": query, "language": LANGUE, "include_adult": True},
            timeout=TIMEOUT_API
        )
        response.raise_for_status()
        results = response.json().get("results", [])
        return [r for r in results if r.get("media_type") in ["movie", "tv"]][:20]
    except Exception as e:
        logger.error(f"Erreur recherche TMDB: {e}")
        return None

async def get_media_details(media_type, media_id):
    try:
        endpoint = "movie" if media_type == "movie" else "tv"
        details = requests.get(
            f"{BASE_URL}/{endpoint}/{media_id}",
            params={"api_key": API_KEY, "language": LANGUE,
                    "append_to_response": "credits,keywords,content_ratings"},
            timeout=TIMEOUT_API
        ).json()

        if media_type == "tv":
            keywords = [k.get("name", "").lower() for k in details.get("keywords", {}).get("results", [])]
            if "anime" in keywords or "animation" in keywords:
                for kw, gid, gname in [
                    ("harem", 1002, "Harem"), ("isekai", 1003, "Isekai"),
                    ("ecchi", 1001, "Ecchi"), ("shounen", 1004, "Shounen"),
                    ("shoujo", 1005, "Shoujo")
                ]:
                    if kw in keywords:
                        details.setdefault("genres", []).append({"id": gid, "name": gname})
        return details
    except Exception as e:
        logger.error(f"Erreur détails TMDB: {e}")
        return None

async def get_anime_details_anilist(anime_id):
    return None

async def get_manga_details_mangadex(manga_id):
    return None

# =============================================================================
# LANCEMENT
# =============================================================================

async def main():
    print("🚀 Démarrage du bot...")
    Thread(target=run_flask, daemon=True).start()
    await dp.start_polling(bot)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("🛑 Arrêt.")
    except Exception as e:
        print(f"Erreur: {e}")
