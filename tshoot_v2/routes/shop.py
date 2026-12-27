from datetime import datetime
from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from models import RepairTicket, Shop, db
from translations import get_receipt_texts, get_status_label, normalize_lang

shop_bp = Blueprint("shop", __name__)


def current_shop():
    shop_id = session.get("shop_id")
    return db.session.get(Shop, shop_id) if shop_id else None


@shop_bp.route("/")
def index():
    return redirect(url_for("shop.dashboard") if current_shop() else url_for("shop.login"))


@shop_bp.route("/set-lang/<lang>")
def set_lang(lang):
    session["lang"] = normalize_lang(lang)
    next_url = request.args.get("next") or request.referrer or ""
    if next_url.startswith("/"):
        return redirect(next_url)
    return redirect(url_for("shop.dashboard"))


@shop_bp.route("/update-currency", methods=["POST"])
def update_currency():
    shop = current_shop()
    if not shop:
        return redirect(url_for("shop.login"))
    lang = normalize_lang(session.get("lang"))
    currency = (request.form.get("currency") or "").strip()
    if currency in ("د.ل", "FCFA"):
        shop.currency = currency
        db.session.commit()
        flash("تم تحديث العملة" if lang == "ar" else "Devise mise à jour", "success")
    return redirect(url_for("shop.dashboard"))


@shop_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        shop_name = (request.form.get("shop_name") or "").strip()
        owner_name = (request.form.get("owner_name") or "").strip()
        phone = (request.form.get("phone") or "").strip()
        password = request.form.get("password") or ""
        currency = request.form.get("currency") if request.form.get("currency") in ("د.ل", "FCFA") else "د.ل"

        if not all([shop_name, owner_name, phone, password]):
            flash("جميع الحقول مطلوبة", "danger")
            return redirect(url_for("shop.register"))

        if Shop.query.filter_by(phone=phone).first():
            flash("رقم الهاتف مسجل مسبقاً", "danger")
            return redirect(url_for("shop.register"))

        shop = Shop.create_shop(shop_name, owner_name, phone, password, currency)
        session["shop_id"] = shop.id
        return redirect(url_for("shop.dashboard"))

    return render_template("shop_register.html")


@shop_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        phone = (request.form.get("phone") or "").strip()
        password = request.form.get("password") or ""
        shop = Shop.query.filter_by(phone=phone).first()
        if shop and shop.check_password(password):
            if not shop.is_active:
                flash("الحساب موقوف", "danger")
                return redirect(url_for("shop.login"))
            session["shop_id"] = shop.id
            return redirect(url_for("shop.dashboard"))
        flash("بيانات الدخول غير صحيحة", "danger")
    return render_template("shop_login.html")


@shop_bp.route("/logout")
def logout():
    session.pop("shop_id", None)
    return redirect(url_for("shop.login"))


@shop_bp.route("/dashboard")
def dashboard():
    shop = current_shop()
    if not shop:
        return redirect(url_for("shop.login"))

    lang = normalize_lang(request.args.get("lang") or session.get("lang", "ar"))
    is_fr = lang == "fr"

    tickets = (
        RepairTicket.query.filter_by(shop_id=shop.id, is_active=True)
        .order_by(RepairTicket.created_at.desc())
        .all()
    )
    sub_active = bool(
        shop.is_paid
        or shop.is_trial_active()
        or (shop.subscription_end_date and datetime.utcnow() <= shop.subscription_end_date)
    )
    return render_template(
        "shop_dashboard.html",
        shop=shop,
        tickets=tickets,
        subscription_active=sub_active,
        lang=lang,
        is_fr=is_fr,
    )


@shop_bp.route("/add-ticket", methods=["POST"])
def add_ticket():
    shop = current_shop()
    if not shop:
        return redirect(url_for("shop.login"))

    try:
        cost = float(request.form.get("cost") or 0)
    except ValueError:
        cost = 0.0

    ticket = RepairTicket(
        shop_id=shop.id,
        customer_name=(request.form.get("customer_name") or "").strip(),
        customer_phone=(request.form.get("customer_phone") or "").strip(),
        device_model=(request.form.get("device_model") or "").strip(),
        issue_description=(request.form.get("issue_description") or "").strip(),
        status=(request.form.get("status") or "pending").strip(),
        cost=cost,
    )
    db.session.add(ticket)
    db.session.commit()
    flash("تمت إضافة التذكرة", "success")
    return redirect(url_for("shop.dashboard"))


@shop_bp.route("/ticket/<int:ticket_id>/delete", methods=["POST"])
def delete_ticket(ticket_id):
    shop = current_shop()
    if not shop:
        return redirect(url_for("shop.login"))
    ticket = RepairTicket.query.filter_by(id=ticket_id, shop_id=shop.id).first_or_404()
    ticket.is_active = False
    db.session.commit()
    flash("تم حذف التذكرة", "info")
    return redirect(url_for("shop.dashboard"))


@shop_bp.route("/ticket/<int:ticket_id>/print")
def print_ticket(ticket_id):
    shop = current_shop()
    if not shop:
        return redirect(url_for("shop.login"))
    ticket = RepairTicket.query.filter_by(id=ticket_id, shop_id=shop.id).first_or_404()
    lang = normalize_lang(request.args.get("lang") or session.get("lang", "ar"))
    receipt = get_receipt_texts(lang)
    status_label = get_status_label(ticket.status, lang)
    return render_template(
        "print_ticket.html",
        shop=shop,
        ticket=ticket,
        lang=lang,
        is_fr=(lang == "fr"),
        receipt=receipt,
        status_label=status_label,
    )