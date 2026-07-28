from flask import Blueprint, redirect, render_template, url_for

main_bp = Blueprint("main", __name__)


@main_bp.get("/")
def index():
    return render_template("landing.html")


@main_bp.get("/services")
def services():
    return redirect(url_for("main.index", _anchor="services"))


@main_bp.get("/about")
def about():
    return redirect(url_for("main.index", _anchor="about"))


@main_bp.get("/contact")
def contact():
    return redirect(url_for("main.index", _anchor="contact"))


@main_bp.get("/favicon.ico")
def favicon():
    return redirect(url_for("static", filename="img/favicon.svg"))
