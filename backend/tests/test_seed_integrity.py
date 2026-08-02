import re
from pathlib import Path

from backend.app.services.auth_service import _hash_password


def test_seed_admin_password_matches_documented_development_password():
    seed_path = Path(__file__).parents[1] / "supabase" / "seed.sql"
    seed_sql = seed_path.read_text(encoding="utf-8")
    admin_row = re.search(
        r"\(100,\s*'System Admin',\s*'admin@smartfleet\.vn',\s*'([0-9a-f]{64})'",
        seed_sql,
    )

    assert admin_row is not None
    assert admin_row.group(1) == _hash_password("password")
