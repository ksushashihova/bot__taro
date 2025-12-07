# handlers_broadcast.py
import asyncio
import re
from aiogram import Router, F, types, Bot
from aiogram.fsm.context import FSMContext
from aiogram.exceptions import TelegramRetryAfter, TelegramForbiddenError, TelegramBadRequest


from aiogram.fsm.state import StatesGroup, State

class BroadcastSG(StatesGroup):
    waiting_content = State()
    confirm = State()
r = Router()  # не забывай – экземпляр!

# ========= ХЕЛПЕРЫ (всё здесь, чтобы не было импорт-ошибок) =========

def _msg_caption(msg: types.Message) -> str:
    return msg.caption or msg.text or ""

# В альбом media_group voice не поддерживается – это ограничение Telegram
def _to_input_media(msg: types.Message, *, with_caption: bool, parse_mode: str | None = "HTML"):
    cap = _msg_caption(msg) if with_caption else None
    if msg.photo:
        return types.InputMediaPhoto(media=msg.photo[-1].file_id, caption=cap, parse_mode=parse_mode)
    if msg.video:
        return types.InputMediaVideo(media=msg.video.file_id, caption=cap, parse_mode=parse_mode)
    if msg.animation:
        return types.InputMediaAnimation(media=msg.animation.file_id, caption=cap, parse_mode=parse_mode)
    if msg.document:
        return types.InputMediaDocument(media=msg.document.file_id, caption=cap, parse_mode=parse_mode)
    if msg.audio:
        return types.InputMediaAudio(media=msg.audio.file_id, caption=cap, parse_mode=parse_mode)
    return None  # voice нельзя

async def _broadcast(bot: Bot, users: list[int], send_callable, *, pause=0.05):
    sent = 0
    errors = 0
    for uid in users:
        try:
            await send_callable(uid)
            sent += 1
            await asyncio.sleep(pause)
        except TelegramRetryAfter as e:
            await asyncio.sleep(e.retry_after + 0.5)
            try:
                await send_callable(uid); sent += 1
            except Exception:
                errors += 1
        except (TelegramForbiddenError, TelegramBadRequest):
            errors += 1
        except Exception:
            errors += 1
    return sent, errors

# -------- Парсер inline-клавиатуры из текста/подписи --------
# Формат строк:
#   BTN: Текст | https://link
#   BTN: Текст | cb:callback_data
#   BTN: Лево | cb:left ; Право | cb:right   (несколько кнопок в один ряд)
_BTN_LINE_RX = re.compile(r"^\s*BTN:\s*(.+?)\s*$", re.I | re.M)

def _schema_to_kb(schema: list[list[dict]] | None):
    if not schema:
        return None
    rows = []
    for row in schema:
        btns = []
        for b in row:
            if "cb" in b:
                btns.append(types.InlineKeyboardButton(text=b["text"], callback_data=b["cb"]))
            else:
                btns.append(types.InlineKeyboardButton(text=b["text"], url=b["url"]))
        rows.append(btns)
    return types.InlineKeyboardMarkup(inline_keyboard=rows)

def _extract_kb_from_text(text: str):
    """
    Возвращает (очищенный_текст, schema, keyboard).
    """
    if not text:
        return text, None, None
    lines = _BTN_LINE_RX.findall(text)
    if not lines:
        return text, None, None

    schema = []
    for line in lines:
        parts = [p.strip() for p in line.split(";") if p.strip()]
        row = []
        for part in parts:
            if "|" not in part:
                continue
            title, action = [x.strip() for x in part.split("|", 1)]
            if action.startswith("cb:"):
                row.append({"text": title, "cb": action[3:]})
            else:
                row.append({"text": title, "url": action})
        if row:
            schema.append(row)

    clean_text = _BTN_LINE_RX.sub("", text).strip()
    kb = _schema_to_kb(schema) if schema else None
    return clean_text, schema, kb

# ====================== ХЭНДЛЕРЫ ======================

# вход из админ-меню (кнопка с callback_data="задатьрекламу3737")
@r.message(F.text == "задатьрекламу3737")
async def start_broadcast(cb: types.Message, state: FSMContext):
    await state.set_state(BroadcastSG.waiting_content)

    await cb.answer(
        "📣 Режим рассылки.\n"
        "Пришли ТЕКСТ / МЕДИА / АЛЬБОМ / ГОЛОСОВОЕ для ПРЕДПРОСМОТРА.\n\n"
        "Кнопки добавляй строками (необязательно):\n"
        "BTN: 🔮 Получить предсказание | cb:get\n"
        "BTN: ✨ Канал | https://t.me/your_channel\n"
        "BTN: ◀️ Назад | cb:back ; 🏠 Меню | cb:menu\n\n"
        "После предпросмотра нажми «Отправить» или «Отмена»."
    )

# приём контента и ПРЕДПРОСМОТР (AlbumMiddleware положит album: list[Message])
@r.message(
    BroadcastSG.waiting_content,
    F.media_group_id | F.photo | F.video | F.animation | F.document | F.audio | F.voice | F.text
)
async def preview_broadcast(message: types.Message, bot: Bot, state: FSMContext, album: list[types.Message] | None = None):
    payload = {"kind": None}

    # --- альбом ---
    if album:
        first_with_caption = next((m for m in album if _msg_caption(m)), album[0])
        cap_raw = _msg_caption(first_with_caption)
        caption, schema, kb = _extract_kb_from_text(cap_raw)

        media = []
        for m in album:
            im = _to_input_media(m, with_caption=(m is first_with_caption))
            if im and (m is first_with_caption):
                im.caption = caption
                im.parse_mode = "HTML"
            if im:
                media.append(im)

        if not media:
            return await message.answer("⚠️ Не удалось собрать альбом.")

        # предпросмотр
        await bot.send_media_group(chat_id=message.chat.id, media=media)
        if kb:
            await message.answer("Предпросмотр кнопок:", reply_markup=_schema_to_kb(schema))

        payload.update({
            "kind": "album",
            "media": [{
                "type": type(m).__name__,           # InputMediaPhoto/Video/...
                "media": m.media,
                "caption": getattr(m, "caption", None),
                "parse_mode": getattr(m, "parse_mode", None),
            } for m in media],
            "kb_schema": schema,
        })

    # --- одиночное медиа/voice ---
    elif message.photo or message.video or message.animation or message.document or message.audio or message.voice:
        cap_raw = _msg_caption(message)
        caption, schema, kb = _extract_kb_from_text(cap_raw)

        # caption может стать пустым после вырезания BTN — это ОК для медиа
        kwargs = dict(
            caption=(caption if caption and caption.strip() else None),
            parse_mode=("HTML" if caption and caption.strip() else None),
            reply_markup=kb
        )
        if message.photo:
            await bot.send_photo(message.chat.id, message.photo[-1].file_id, **kwargs)
            media_kind, media_id = "photo", message.photo[-1].file_id
        elif message.video:
            await bot.send_video(message.chat.id, message.video.file_id, **kwargs)
            media_kind, media_id = "video", message.video.file_id
        elif message.animation:
            await bot.send_animation(message.chat.id, message.animation.file_id, **kwargs)
            media_kind, media_id = "animation", message.animation.file_id
        elif message.document:
            await bot.send_document(message.chat.id, message.document.file_id, **kwargs)
            media_kind, media_id = "document", message.document.file_id
        elif message.audio:
            await bot.send_audio(message.chat.id, message.audio.file_id, **kwargs)
            media_kind, media_id = "audio", message.audio.file_id
        else:  # voice
            await bot.send_voice(message.chat.id, message.voice.file_id, **kwargs)
            media_kind, media_id = "voice", message.voice.file_id

        payload.update({
            "kind": "single",
            "single": {
                "type": media_kind,
                "file_id": media_id,
                "caption_raw": cap_raw,
            },
            "kb_schema": schema,
        })

    # --- текст ---
    elif message.text:
        cap_raw = message.text
        caption, schema, kb = _extract_kb_from_text(cap_raw)

        if (not caption or not caption.strip()) and kb:
            # Текст пуст, но есть кнопки — показываем предпросмотр с заглушкой
            await bot.send_message(
                message.chat.id,
                "Предпросмотр кнопок:",
                reply_markup=_schema_to_kb(schema)
            )
        elif caption and caption.strip():
            # Есть нормальный текст — показываем как будет
            await bot.send_message(
                message.chat.id,
                caption,
                parse_mode="HTML",
                disable_web_page_preview=True,
                reply_markup=kb
            )
        else:
            # Пусто вообще — ни текста, ни кнопок
            return await message.answer("⚠️ Пустое сообщение. Добавь текст или BTN-строки.")

        payload.update({
            "kind": "text",
            "text_raw": cap_raw,     # сохраним сырой ввод — перепарсим при отправке
            "kb_schema": schema,
        })

    # сохраняем и ждём подтверждения
    await state.update_data(broadcast=payload)
    confirm_kb = types.InlineKeyboardMarkup(inline_keyboard=[
        [types.InlineKeyboardButton(text="✅ Отправить", callback_data="bc_yes"),
         types.InlineKeyboardButton(text="❌ Отмена", callback_data="bc_no")]
    ])
    await message.answer("Это предпросмотр. Отправляем всем?", reply_markup=confirm_kb)
    await state.set_state(BroadcastSG.confirm)

# подтверждение → рассылка
@r.callback_query(BroadcastSG.confirm, F.data.in_(["bc_yes", "bc_no"]))
async def confirm_broadcast(cb: types.CallbackQuery, bot: Bot, state: FSMContext):
    await cb.answer()
    data = await state.get_data()
    payload = data.get("broadcast")

    if cb.data == "bc_no" or not payload:
        await cb.message.answer("Рассылка отменена.")
        await state.clear()
        return

    # список получателей — реализуй у себя
    users: list[int] = await User.get_all_subscribed_ids()
    if not users:
        await cb.message.answer("ℹ️ Нет подписчиков.")
        await state.clear()
        return

    # --- отправка по типам ---
    if payload["kind"] == "album":
        # восстановим InputMedia из сохранённых полей
        from aiogram.types import (
            InputMediaPhoto, InputMediaVideo, InputMediaAnimation,
            InputMediaDocument, InputMediaAudio
        )
        mapping = {
            "InputMediaPhoto": InputMediaPhoto,
            "InputMediaVideo": InputMediaVideo,
            "InputMediaAnimation": InputMediaAnimation,
            "InputMediaDocument": InputMediaDocument,
            "InputMediaAudio": InputMediaAudio,
        }
        media = []
        for m in payload["media"]:
            cls = mapping.get(m["type"])
            if not cls:
                continue
            media.append(cls(media=m["media"], caption=m.get("caption"), parse_mode=m.get("parse_mode")))
        kb = _schema_to_kb(payload.get("kb_schema"))

        async def send_album(uid: int):
            await bot.send_media_group(uid, media)
            if kb:
                await bot.send_message(uid, "Выбери действие:", reply_markup=kb)

        sent, errors = await _broadcast(bot, users, send_album)

    elif payload["kind"] == "single":
        schema = payload.get("kb_schema")
        kb = _schema_to_kb(schema) if schema else None
        # на случай, если админ правил текст после превью – перепарсим:
        caption, _, _ = _extract_kb_from_text(payload["single"]["caption_raw"])
        kind = payload["single"]["type"]
        file_id = payload["single"]["file_id"]

        async def send_single(uid: int):
            kwargs = dict(caption=caption, parse_mode="HTML", reply_markup=kb)
            if kind == "photo":     return await bot.send_photo(uid, file_id, **kwargs)
            if kind == "video":     return await bot.send_video(uid, file_id, **kwargs)
            if kind == "animation": return await bot.send_animation(uid, file_id, **kwargs)
            if kind == "document":  return await bot.send_document(uid, file_id, **kwargs)
            if kind == "audio":     return await bot.send_audio(uid, file_id, **kwargs)
            if kind == "voice":     return await bot.send_voice(uid, file_id, **kwargs)

        sent, errors = await _broadcast(bot, users, send_single)

    else:  # text
        schema = payload.get("kb_schema")
        kb = _schema_to_kb(schema) if schema else None
        caption, _, _ = _extract_kb_from_text(payload["text_raw"])

    async def send_text(uid: int):
        text_to_send = caption if caption and caption.strip() else "Выбери действие:"
        await bot.send_message(
            uid,
            text_to_send,
            parse_mode=("HTML" if caption and caption.strip() else None),
            disable_web_page_preview=True,
            reply_markup=kb
        )

        async def send_text(uid: int):
            await bot.send_message(uid, caption, parse_mode="HTML", disable_web_page_preview=True, reply_markup=kb)

        sent, errors = await _broadcast(bot, users, send_text)

    await cb.message.answer(f"📢 Рассылка отправлена: {sent} ✓, ошибок: {errors}.")
    await state.clear()
