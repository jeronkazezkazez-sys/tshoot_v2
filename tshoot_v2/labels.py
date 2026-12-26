from flask import Blueprint, redirect, render_template, request, session, url_for
from openpyxl import Workbook, load_workbook
from config import LABELS_XLSX
from translations import normalize_lang

labels_bp = Blueprint("labels", __name__, url_prefix="/accessories")


def _load_labels_from_excel(sku_filter: str, copies_override: int) -> list[dict]:
    if not LABELS_XLSX.exists():
        return []

    wb = load_workbook(LABELS_XLSX, data_only=True)
    ws = wb.active
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        return []

    headers = [str(h or "").strip().lower() for h in rows[0]]
    col = {name: idx for idx, name in enumerate(headers)}
    sku_target = sku_filter.strip().lower()
    items: list[dict] = []

    for row in rows[1:]:
        sku = str(row[col["sku"]] or "").strip() if "sku" in col and col["sku"] < len(row) else ""
        if not sku:
            continue
        if sku_target and sku.lower() != sku_target:
            continue

        name_ar = str(row[col["name_ar"]] or "").strip() if "name_ar" in col and col["name_ar"] < len(row) else sku
        name_fr = str(row[col["name_fr"]] or "").strip() if "name_fr" in col and col["name_fr"] < len(row) else name_ar
        price = row[col["price_fcfa"]] if "price_fcfa" in col and col["price_fcfa"] < len(row) else 0
        qr_val = str(row[col["qr_value"]] or "").strip() if "qr_value" in col and col["qr_value"] < len(row) else f"ACC:{sku}"

        copies = copies_override
        if copies <= 0 and "copies" in col and col["copies"] < len(row):
            try:
                copies = int(row[col["copies"]] or 1)
            except (TypeError, ValueError):
                copies = 1
        copies = max(1, copies)

        for _ in range(copies):
            items.append({
                "sku": sku,
                "name_ar": name_ar,
                "name_fr": name_fr,
                "price_fcfa": price,
                "qr_value": qr_val,
            })
    return items


@labels_bp.route("/labels/print")
def print_accessory_labels():
    lang = normalize_lang(request.args.get("lang") or session.get("lang", "ar"))
    sku_filter = (request.args.get("sku") or "").strip()
    try:
        copies_override = max(0, int(request.args.get("copies") or 0))
    except ValueError:
        copies_override = 0

    labels = _load_labels_from_excel(sku_filter, copies_override)
    return render_template(
        "print_accessory_labels.html",
        lang=lang,
        sku_filter=sku_filter,
        copies_override=copies_override or 1,
        labels=labels,
    )


@labels_bp.route("/labels/save", methods=["POST"])
def save_accessory_label():
    lang = normalize_lang(request.form.get("lang") or session.get("lang", "ar"))
    sku = (request.form.get("sku") or "").strip()
    name_ar = (request.form.get("name_ar") or "").strip()
    name_fr = (request.form.get("name_fr") or "").strip() or name_ar
    qr_value = (request.form.get("qr_value") or "").strip() or f"ACC:{sku}"
    try:
        price_fcfa = float(request.form.get("price_fcfa") or 0)
    except ValueError:
        price_fcfa = 0
    try:
        copies = max(1, int(request.form.get("copies") or 1))
    except ValueError:
        copies = 1

    if not sku:
        return redirect(url_for("labels.print_accessory_labels", lang=lang))

    LABELS_XLSX.parent.mkdir(parents=True, exist_ok=True)
    if LABELS_XLSX.exists():
        wb = load_workbook(LABELS_XLSX)
        ws = wb.active
    else:
        wb = Workbook()
        ws = wb.active
        ws.title = "Labels"
        ws.append(["sku", "name_ar", "name_fr", "price_fcfa", "qr_value", "copies"])

    updated = False
    for row_idx in range(2, ws.max_row + 1):
        existing_sku = str(ws.cell(row=row_idx, column=1).value or "").strip()
        if existing_sku.lower() == sku.lower():
            ws.cell(row=row_idx, column=2, value=name_ar)
            ws.cell(row=row_idx, column=3, value=name_fr)
            ws.cell(row=row_idx, column=4, value=price_fcfa)
            ws.cell(row=row_idx, column=5, value=qr_value)
            if ws.max_column >= 6:
                ws.cell(row=row_idx, column=6, value=copies)
            updated = True
            break

    if not updated:
        ws.append([sku, name_ar, name_fr, price_fcfa, qr_value, copies])

    wb.save(LABELS_XLSX)
    return redirect(url_for("labels.print_accessory_labels", lang=lang, sku=sku))