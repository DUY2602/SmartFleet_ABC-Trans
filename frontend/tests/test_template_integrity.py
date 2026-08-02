import re
from pathlib import Path

URL_FOR_PATTERN = re.compile(r"""url_for\(\s*['"]([^'"]+)['"]""")


def test_all_templates_compile(flask_app):
    for template_name in flask_app.jinja_env.list_templates():
        flask_app.jinja_env.get_template(template_name)


def test_all_static_template_url_for_endpoints_exist(flask_app):
    template_root = Path(flask_app.root_path) / "templates"
    registered = {rule.endpoint for rule in flask_app.url_map.iter_rules()}
    referenced: set[str] = set()

    for template_path in template_root.rglob("*.html"):
        referenced.update(URL_FOR_PATTERN.findall(template_path.read_text(encoding="utf-8")))

    assert referenced <= registered


def test_removed_standalone_pages_are_not_render_targets():
    template_root = Path(__file__).parents[1] / "templates"
    removed = {
        "about.html",
        "contact.html",
        "services.html",
        "auth/set_password.html",
        "emails/signup_confirmation.html",
        "emails/user_invitation.html",
    }

    present = {path.relative_to(template_root).as_posix() for path in template_root.rglob("*.html")}
    assert removed.isdisjoint(present)
