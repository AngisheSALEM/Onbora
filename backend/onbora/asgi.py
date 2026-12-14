"""
ASGI config for onbora project.

It exposes the ASGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/6.0/howto/deployment/asgi/
"""

import os
import sys
from pathlib import Path

base_dir = Path(__file__).resolve().parent.parent
apps_dir = base_dir / 'apps'
if str(apps_dir) not in sys.path:
    sys.path.insert(0, str(apps_dir))

from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'onbora.settings')

django_application = get_asgi_application()


async def application(scope, receive, send):
    if scope['type'] != 'websocket':
        return await django_application(scope, receive, send)
    if scope['path'] == '/ws/kam/lead-photos/':
        from kam.lead_photo_socket import lead_photo_socket
        return await lead_photo_socket(receive, send)
    await send({'type': 'websocket.close', 'code': 4404})
