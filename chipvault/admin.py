# chipvault/admin.py
from django.contrib import admin

class SimpleAdminSite(admin.AdminSite):
    site_header = '🖥️ The Chip Vault - Admin'
    site_title = 'Chip Vault Admin'
    index_title = 'Dashboard'

admin_site = SimpleAdminSite(name='chipvault_admin')

# Copy existing registrations
for model, model_admin in admin.site._registry.items():
    admin_site._registry[model] = model_admin

# Replace default admin
admin.site = admin_site
print("✅ Admin initialized successfully!")