"""Optional: reads the FULL member list of a group through MTProto (Telethon), using the same bot token.
The normal Bot API cannot list members. Needs API_ID and API_HASH from https://my.telegram.org and the bot must be an admin."""
import asyncio
import logging
import os
from types import SimpleNamespace

log = logging.getLogger("mtproto")
API_ID = int(os.getenv("API_ID") or 0)
API_HASH = os.getenv("API_HASH") or ""
client = None


def configured() -> bool:
    return bool(API_ID and API_HASH)


def ready() -> bool:
    return client is not None


async def start(token: str):
    global client
    if not configured():
        log.info("Full member sync is off (API_ID and API_HASH are not set).")
        return
    try:
        from telethon import TelegramClient
        from telethon.sessions import StringSession
        c = TelegramClient(StringSession(), API_ID, API_HASH)
        await c.start(bot_token=token)
        client = c
        log.info("Full member sync is on.")
    except Exception:
        log.exception("Could not start the member sync. The bot keeps working without it.")


async def stop():
    if client:
        await client.disconnect()


async def members(chat_id: int) -> list:
    """Every non-deleted member of the group. The group must have sent the bot at least one update (any command is enough)."""
    entity = None
    for _ in range(8):                      # the group reaches this session together with the command that was just sent
        try:
            entity = await client.get_input_entity(chat_id)
            break
        except ValueError:
            await asyncio.sleep(1)
    if entity is None:
        raise LookupError("The group is not known to the member sync yet. Send any message in the group and try again.")
    out = []
    async for u in client.iter_participants(entity, limit=None):
        if getattr(u, "deleted", False):
            continue
        out.append(SimpleNamespace(id=u.id, first_name=u.first_name or "", last_name=u.last_name, username=u.username, is_bot=bool(u.bot)))
    return out
