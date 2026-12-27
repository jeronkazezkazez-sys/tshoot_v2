from flask import Blueprint, redirect, render_template, request, session, url_for
from openpyxl import Workbook, load_workbook
from config import LABELS_XLSX
from translations import normalize_lang

labels_bp = Blueprint("labels", __name__, url_prefix="/accessories")

HEADERS = ["sku", "name_ar", "name_fr", "price_fcfa", "qr_value", "copies", "is_sample"]


def _get_col_map(ws) -> dict[str, int]:
    first_row = next(ws.iter_rows(min_row=1, max_row=1, values_only=True), ())
    col_map: dict[str, int] = {}
    for idx, val in enumerate(first_row, start=1):
        key = str(val or "").strip().lower()
        if key:
            col_map[key] = idx
    return col_map


def _parse_bool(val) -> bool:
    if isinstance(val, bool):
        return val
    if isinstance(val, (int, float)):
        return val != 0
    return str(val or "").strip().lower() in ("1", "true", "yes", "on", "sample")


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
        raw_price = row[col["price_fcfa"]] if "price_fcfa" in col and col["price_fcfa"] < len(row) else 0
        try:
            price = float(raw_price or 0)
        except (TypeError, ValueError):
            price = 0.0
        price_display = int(price) if price.is_integer() else price

        qr_val = str(row[col["qr_value"]] or "").strip() if "qr_value" in col and col["qr_value"] < len(row) else f"ACC:{sku}"
        is_sample = _parse_bool(row[col["is_sample"]]) if "is_sample" in col and col["is_sample"] < len(row) else False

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
                "name_ar": name_ar or name_fr or sku,
                "name_fr": name_fr or name_ar or sku,
                "price_fcfa": price_display,
                "qr_value": qr_val or f"ACC:{sku}",
                "is_sample": is_sample,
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
    is_sample = request.form.get("is_sample") in ("1", "true", "on", "yes")

    try:
        price_fcfa = float(request.form.get("price_fcfa") or 0)
    except ValueError:
        price_fcfa = 0.0
    if is_sample:
        price_fcfa = 0.0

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
        col_map = _get_col_map(ws)
        if not col_map:
            ws.append(HEADERS)
            col_map = _get_col_map(ws)
        for col_name in HEADERS:
            if col_name not in col_map:
                next_col = ws.max_column + 1
                ws.cell(row=1, column=next_col, value=col_name)
                col_map[col_name] = next_col
    else:
        wb = Workbook()
        ws = wb.active
        ws.title = "Labels"
        ws.append(HEADERS)
        col_map = _get_col_map(ws)

    sku_col = col_map["sku"]
    target_row = None
    for row_idx in range(2, ws.max_row + 1):
        existing_sku = str(ws.cell(row=row_idx, column=sku_col).value or "").strip()
        if existing_sku.lower() == sku.lower():
            target_row = row_idx
            break

    if target_row is None:
        target_row = ws.max_row + 1
        ws.cell(row=target_row, column=sku_col, value=sku)

    ws.cell(row=target_row, column=col_map["name_ar"], value=name_ar)
    ws.cell(row=target_row, column=col_map["name_fr"], value=name_fr)
    ws.cell(row=target_row, column=col_map["price_fcfa"], value=price_fcfa)
    ws.cell(row=target_row, column=col_map["qr_value"], value=qr_value)
    ws.cell(row=target_row, column=col_map["copies"], value=copies)
    ws.cell(row=target_row, column=col_map["is_sample"], value=1 if is_sample else 0)

    wb.save(LABELS_XLSX)
    return redirect(url_for("labels.print_accessory_labels", lang=lang, sku=sku))