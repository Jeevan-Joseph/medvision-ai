"""
Creates the initial superuser/admin account.
Usage: python run_once/create_superuser.py
"""

import os
import sys
import django
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from accounts.models import User

def create_admin():
    print("=" * 50)
    print("  MedVision AI — Create Admin User")
    print("=" * 50)

    username = input("\nAdmin username [admin]: ").strip() or "admin"
    email = input("Admin email: ").strip()
    password = input("Admin password: ").strip()
    first_name = input("First name [Admin]: ").strip() or "Admin"
    last_name = input("Last name [User]: ").strip() or "User"

    if User.objects.filter(username=username).exists():
        print(f"\n✗ User '{username}' already exists.")
        return

    user = User.objects.create_superuser(
        username=username,
        email=email,
        password=password,
        first_name=first_name,
        last_name=last_name,
        role=User.ROLE_ADMIN,
    )
    print(f"\n✓ Admin user '{username}' created successfully.")
    print(f"  Login at: http://localhost:8000/accounts/login/")
    print(f"  Admin panel: http://localhost:8000/admin/")

if __name__ == "__main__":
    create_admin()
