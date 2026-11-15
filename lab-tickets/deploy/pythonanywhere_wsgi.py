# انسخ هذا المحتوى إلى ملف WSGI في تبويب Web بموقع PythonAnywhere
# وبدّل yourname باسم حسابك.
import os
import sys

path = "/home/yourname/engrahumi/lab-tickets"
if path not in sys.path:
    sys.path.insert(0, path)

os.environ["DJANGO_SETTINGS_MODULE"] = "labdesk.settings"

from django.core.wsgi import get_wsgi_application  # noqa: E402

application = get_wsgi_application()
