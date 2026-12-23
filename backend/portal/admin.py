from django.contrib import admin

from .forms import LoginForm

# /admin/ gets the same limit on wrong passwords as the portal.
admin.site.login_form = LoginForm
admin.site.site_header = admin.site.site_title = "P2P admin"
