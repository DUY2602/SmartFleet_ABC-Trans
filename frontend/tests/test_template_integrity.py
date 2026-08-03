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


def test_admin_order_detail_loads_its_scoped_stylesheet():
    frontend_root = Path(__file__).parents[1]
    template = (frontend_root / "templates/admin/orders/detail.html").read_text(encoding="utf-8")
    stylesheet = frontend_root / "static/css/order-detail.css"

    assert "css/order-detail.css" in template
    assert stylesheet.is_file()
    assert ".sf-order-detail-page" in stylesheet.read_text(encoding="utf-8")


def test_tracking_pages_load_their_scoped_stylesheet():
    frontend_root = Path(__file__).parents[1]
    tracking_template = (frontend_root / "templates/tracking/tracking.html").read_text(
        encoding="utf-8"
    )
    pod_template = (frontend_root / "templates/tracking/pod.html").read_text(encoding="utf-8")
    stylesheet = frontend_root / "static/css/tracking.css"

    assert "css/tracking.css" in tracking_template
    assert "css/tracking.css" in pod_template
    assert stylesheet.is_file()
    css = stylesheet.read_text(encoding="utf-8")
    assert ".sf-tracking-page" in css
    assert ".sf-pod-page" in css
