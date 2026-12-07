"""
Konstanta & helper bersama untuk script seeding dan pengujian CRM UNIQLO Indonesia (Odoo 19 CE).
Modul ini di-import dari script yang dijalankan di dalam `odoo-bin shell`.
"""
import csv
import re
from pathlib import Path

from odoo.tools import html2plaintext

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATASET_PATH = PROJECT_ROOT / "data" / "CRM_UNIQLOIndonesia_Dataset30.csv"

# ---------------------------------------------------------------- Pipeline
STAGES = [
    # (nama, sequence, is_won, xmlid bawaan yang di-reuse, requirements/tooltip)
    ("Segment Identified", 1, False, "crm.stage_lead1",
     "Pelanggan sudah diklasifikasikan ke segmen S1/S2/S3."),
    ("Campaign Sent", 2, False, "crm.stage_lead2",
     "Campaign personal (email/WhatsApp/push app) sudah dikirim."),
    ("Customer Engaged", 3, False, "crm.stage_lead3",
     "Pelanggan merespons campaign (balas chat, klik link, datang ke toko)."),
    ("Offer / Cross-Sell Proposed", 4, False, None,
     "Fashion Advisor sudah menawarkan rekomendasi produk / cross-sell."),
    ("Repeat Order Won", 5, True, "crm.stage_lead4",
     "Pelanggan melakukan repeat order (Offline Store / Click & Collect)."),
]
STAGE_NAMES = [s[0] for s in STAGES]

LOST_REASONS = [
    # (nama, xmlid bawaan yang di-reuse)
    ("Stok Ukuran Habis", "crm.lost_reason_3"),
    ("Tidak Merespons", "crm.lost_reason_2"),
    ("Harga Tidak Sesuai", "crm.lost_reason_1"),
]

# Warna mengikuti palet Odoo (0-11)
TAGS = [
    ("S1 - First-Time Buyer", 4),   # biru muda
    ("S2 - Loyal/VIP", 3),          # kuning/emas
    ("S3 - At-Risk/Dormant", 1),    # merah
    ("AIRism", 7),                  # teal
    ("HEATTECH", 2),                # oranye
    ("UT", 9),                      # fuchsia
    ("Essentials", 10),             # hijau
]

PASSWORD = "123456"
USERS = {
    # key (nama di CSV) : (nama tampilan, login/email, xmlid grup CRM, label hak akses)
    "CRM Manager": ("CRM Manager (Store Supervisor)", "manager.uniqlo@example.com",
                    "sales_team.group_sale_manager", "Administrator"),
    "Marketing Specialist": ("Marketing Specialist", "marketing.uniqlo@example.com",
                             "sales_team.group_sale_salesman_all_leads", "User: All Documents"),
    "Fashion Advisor": ("Fashion Advisor", "advisor.uniqlo@example.com",
                        "sales_team.group_sale_salesman", "User: Own Documents Only"),
}

ACTIVITY_XMLIDS = {
    "Call": "mail.mail_activity_data_call",
    "Email": "mail.mail_activity_data_email",
    "To-Do": "mail.mail_activity_data_todo",
}

RESPONSE_RE = re.compile(r"Waktu respons pertama:\s*([\d.,]+)\s*jam", re.IGNORECASE)


def load_dataset():
    with DATASET_PATH.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def get_user(env, key):
    login = USERS[key][1]
    return env["res.users"].with_context(active_test=False).search([("login", "=", login)], limit=1)


def get_stage(env, name):
    return env["crm.stage"].search([("name", "=", name)], limit=1)


def get_tag(env, name):
    return env["crm.tag"].search([("name", "=", name)], limit=1)


def seed_leads(env):
    """30 opportunity hasil seeding (termasuk yang Lost/arsip)."""
    emails = [row["Email"] for row in load_dataset()]
    return env["crm.lead"].with_context(active_test=False).search([
        ("email_from", "in", emails), ("type", "=", "opportunity"),
    ])


def parse_response_hours(html):
    match = RESPONSE_RE.search(html2plaintext(html or ""))
    return float(match.group(1).replace(",", ".")) if match else None


def compute_kpis(env):
    leads = seed_leads(env)
    won = leads.filtered(lambda lead: lead.won_status == "won")
    lost = leads.filtered(lambda lead: lead.won_status == "lost")
    activities = env["mail.activity"].with_context(active_test=False).search([
        ("res_model", "=", "crm.lead"), ("res_id", "in", leads.ids),
    ])
    done = activities.filtered(lambda act: not act.active)
    hours = [parse_response_hours(lead.description) for lead in leads]
    valid_hours = [h for h in hours if h is not None]
    return {
        "total_leads": len(leads),
        "won": len(won),
        "lost": len(lost),
        "open": len(leads) - len(won) - len(lost),
        "conversion_rate": (len(won) / len(leads) * 100) if leads else 0.0,
        "total_activities": len(activities),
        "done_activities": len(done),
        "pending_activities": len(activities) - len(done),
        "followup_rate": (len(done) / len(activities) * 100) if activities else 0.0,
        "response_count": len(valid_hours),
        "response_total": sum(valid_hours),
        "avg_response": (sum(valid_hours) / len(valid_hours)) if valid_hours else 0.0,
    }


def print_kpis(kpi):
    print("=" * 66)
    print("HASIL PERHITUNGAN KPI (dari data di database Odoo)")
    print("=" * 66)
    print(f"1. Repeat Order Conversion Rate : {kpi['won']} Won / {kpi['total_leads']} opportunity"
          f" = {kpi['conversion_rate']:.0f}%   (Lost: {kpi['lost']}, Open: {kpi['open']})")
    print(f"2. Follow-Up Completion Rate    : {kpi['done_activities']} Done / {kpi['total_activities']} aktivitas"
          f" = {kpi['followup_rate']:.0f}%   (Pending: {kpi['pending_activities']})")
    avg = f"{kpi['avg_response']:.1f}".replace(".", ",")
    total = f"{kpi['response_total']:.1f}".replace(".", ",")
    print(f"3. Average First Response Time  : {total} jam / {kpi['response_count']} pelanggan = {avg} jam")
