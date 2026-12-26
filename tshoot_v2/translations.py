from __future__ import annotations

RECEIPT_TRANSLATIONS: dict[str, dict[str, str]] = {
    "ar": {
        "dir": "rtl",
        "lang": "ar",
        "title": "إيصال استلام صيانة",
        "ticket_no": "تذكرة رقم",
        "date": "التاريخ",
        "phone_shop": "هاتف المحل",
        "customer_name": "اسم العميل",
        "customer_phone": "رقم هاتف العميل",
        "device_model": "موديل الجهاز",
        "issue": "العطل / العيب المذكور",
        "status": "حالة الصيانة الحالية",
        "est_cost": "التكلفة التقديرية",
        "terms_title": "شروط الاستلام",
        "terms_body": "الجهاز يُسلّم لصاحبه بالإيصال؛ المتجر غير مسؤول عن البيانات غير المنسوخة.",
        "thanks": "شكراً لثقتكم بنا",
    },
    "fr": {
        "dir": "ltr",
        "lang": "fr",
        "title": "Reçu de dépôt réparation",
        "ticket_no": "Ticket N°",
        "date": "Date",
        "phone_shop": "Tél. boutique",
        "customer_name": "Client",
        "customer_phone": "Téléphone",
        "device_model": "Modèle",
        "issue": "Panne signalée",
        "status": "Statut actuel",
        "est_cost": "Coût estimé",
        "terms_title": "Conditions",
        "terms_body": "Appareil remis sur présentation du reçu ; sauvegardez vos données avant dépôt.",
        "thanks": "Merci pour votre confiance",
    },
}

STATUS_LABELS: dict[str, dict[str, str]] = {
    "pending": {"ar": "قيد الانتظار", "fr": "En attente"},
    "in_progress": {"ar": "قيد الصيانة", "fr": "En réparation"},
    "waiting_parts": {"ar": "بانتظار قطعة", "fr": "En attente de pièce"},
    "ready": {"ar": "جاهز للاستلام", "fr": "Prêt"},
    "delivered": {"ar": "تم التسليم", "fr": "Livré"},
    "cancelled": {"ar": "ملغاة", "fr": "Annulée"},
}


def normalize_lang(lang: str | None) -> str:
    code = (lang or "ar").strip().lower()
    return "fr" if code.startswith("fr") else "ar"


def get_receipt_texts(lang: str | None) -> dict[str, str]:
    return RECEIPT_TRANSLATIONS[normalize_lang(lang)]


def get_status_label(status: str | None, lang: str | None) -> str:
    code = normalize_lang(lang)
    key = (status or "").strip().lower()
    return STATUS_LABELS[key][code] if key in STATUS_LABELS else (status or "")