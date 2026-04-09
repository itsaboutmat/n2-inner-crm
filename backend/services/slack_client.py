import os
from slack_sdk.web.async_client import AsyncWebClient
from slack_sdk.errors import SlackApiError


def get_client(token: str) -> AsyncWebClient:
    return AsyncWebClient(token=token)


async def post_message(token: str, channel_id: str, thread_ts: str, text: str) -> None:
    client = get_client(token)
    await client.chat_postMessage(channel=channel_id, thread_ts=thread_ts, text=text)


async def add_reaction(token: str, channel_id: str, message_ts: str, reaction: str) -> None:
    client = get_client(token)
    await client.reactions_add(channel=channel_id, timestamp=message_ts, name=reaction)


async def remove_reaction(token: str, channel_id: str, message_ts: str, reaction: str) -> None:
    client = get_client(token)
    try:
        await client.reactions_remove(channel=channel_id, timestamp=message_ts, name=reaction)
    except SlackApiError as e:
        # Ignore "no_reaction" errors — reaction was already absent
        if e.response.get("error") != "no_reaction":
            raise


async def upload_file(token: str, channel_id: str, thread_ts: str, filepath: str, filename: str) -> None:
    client = get_client(token)
    file_size = os.path.getsize(filepath)
    url_response = await client.files_getUploadURLExternal(filename=filename, length=file_size)
    upload_url = url_response["upload_url"]
    file_id = url_response["file_id"]

    import aiohttp
    with open(filepath, "rb") as f:
        file_bytes = f.read()
    async with aiohttp.ClientSession() as session:
        async with session.post(upload_url, data=file_bytes) as resp:
            if resp.status not in (200, 201):
                raise SlackApiError("Upload failed with status " + str(resp.status), resp)

    await client.files_completeUploadExternal(
        files=[{"id": file_id, "title": filename}],
        channel_id=channel_id,
        thread_ts=thread_ts,
    )


async def get_user_info(token: str, user_id: str) -> dict:
    client = get_client(token)
    try:
        resp = await client.users_info(user=user_id)
        profile = resp["user"]["profile"]
        return {
            "name": profile.get("display_name") or profile.get("real_name", user_id),
            "avatar": profile.get("image_48", ""),
        }
    except SlackApiError:
        return {"name": user_id, "avatar": ""}


async def get_permalink(token: str, channel_id: str, message_ts: str) -> str:
    client = get_client(token)
    try:
        resp = await client.chat_getPermalink(channel=channel_id, message_ts=message_ts)
        return resp["permalink"]
    except SlackApiError:
        return ""


async def fetch_thread_replies(token: str, channel_id: str, thread_ts: str) -> list[dict]:
    client = get_client(token)
    messages: list[dict] = []
    cursor = None
    while True:
        kwargs: dict = {"channel": channel_id, "ts": thread_ts, "limit": 200}
        if cursor:
            kwargs["cursor"] = cursor
        resp = await client.conversations_replies(**kwargs)
        messages.extend(resp.get("messages", []))
        meta = resp.get("response_metadata", {})
        cursor = meta.get("next_cursor")
        if not cursor:
            break
    return messages


async def fetch_history(token: str, channel_id: str, oldest: str | None = None) -> list[dict]:
    client = get_client(token)
    kwargs: dict = {"channel": channel_id, "limit": 200}
    if oldest:
        kwargs["oldest"] = oldest
    messages: list[dict] = []
    cursor = None
    while True:
        if cursor:
            kwargs["cursor"] = cursor
        resp = await client.conversations_history(**kwargs)
        messages.extend(resp.get("messages", []))
        meta = resp.get("response_metadata", {})
        cursor = meta.get("next_cursor")
        if not cursor:
            break
    return messages
