from flask import Blueprint, redirect, render_template, url_for

from frontend.security import is_authenticated

main_bp = Blueprint("main", __name__)


@main_bp.get("/")
def index():
    if is_authenticated():
        return redirect(url_for("dashboard.index"))
    return render_template("landing.html")


@main_bp.get("/services")
def services():
    if is_authenticated():
        return redirect(url_for("dashboard.index"))
    return render_template("services.html")


@main_bp.get("/about")
def about():
    if is_authenticated():
        return redirect(url_for("dashboard.index"))
    return render_template("about.html")


@main_bp.get("/contact")
def contact():
    if is_authenticated():
        return redirect(url_for("dashboard.index"))
    return render_template("contact.html")
