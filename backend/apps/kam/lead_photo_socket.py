import asyncio
import json

from asgiref.sync import sync_to_async
from django.db import close_old_connections
from django.db.models import Max
from rest_framework.authtoken.models import Token

from kam.services.news_feed_service import B2BNewsFeedService


POLL_SECONDS = 5


@sync_to_async
def photo_revision(token):
    close_old_connections()
    try:
        session = Token.objects.select_related('user').filter(key=token, user__is_active=True).first()
        if session is None or not (session.user.is_superuser or session.user.role in {'KAM', 'ADMIN', 'KAM_MANAGER'}):
            return None
        stamp = B2BNewsFeedService.visible_feed(session.user).filter(is_web_discovery=True).aggregate(
            last=Max('photo_changed_at'))['last']
        return stamp.isoformat() if stamp else ''
    finally:
        close_old_connections()


async def lead_photo_socket(receive, send):
    if (await receive())['type'] != 'websocket.connect':
        return
    await send({'type': 'websocket.accept'})
    try:
        auth = await asyncio.wait_for(receive(), timeout=5)
    except TimeoutError:
        await send({'type': 'websocket.close', 'code': 4401})
        return
    token = auth.get('text', '')
    if auth['type'] == 'websocket.disconnect':
        return
    if not token.isascii() or not token.isalnum() or len(token) != 40:
        await send({'type': 'websocket.close', 'code': 4401})
        return
    seen = None
    while True:
        revision = await photo_revision(token)
        if revision is None:
            await send({'type': 'websocket.close', 'code': 4401})
            return
        if revision != seen:
            await send({'type': 'websocket.send', 'text': json.dumps({'type': 'lead.photos.updated'})})
            seen = revision
        try:
            await asyncio.wait_for(receive(), timeout=POLL_SECONDS)
        except TimeoutError:
            continue
        return
