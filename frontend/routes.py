from flask import Blueprint, redirect, url_for

main_bp = Blueprint("main", __name__)


@main_bp.get("/")
def index():
    return redirect(url_for("orders.new_order"))
