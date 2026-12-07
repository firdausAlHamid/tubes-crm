"""
Setup & seeding CRM UNIQLO Indonesia di Odoo 19 Community Edition.

Jalankan dari folder E:\\tubes-crm:
    .\\venv\\Scripts\\python.exe scripts\\run_odoo_script.py scripts\\seed_uniqlo_crm.py

Script ini idempotent: aman dijalankan berulang (data seed lama dihapus lalu dibuat ulang).
Yang dikonfigurasi (semuanya lewat ORM standar, tanpa modul kustom / tanpa ubah UI):
  1. Profil perusahaan (PT Fast Retailing Indonesia, negara Indonesia, mata uang IDR)
  2. 5 stage pipeline (stage bawaan yang tidak dipakai dihapus)
  3. 3 lost reason (lost reason bawaan diganti / diarsipkan)
  4. 7 CRM tag berwarna (3 segmen + 4 lini produk)
  5. 3 user + hak akses CRM, dimasukkan ke Sales Team
  6. 30 pelanggan (res.partner) + 30 opportunity (crm.lead) dari CSV
  7. Simulasi chatter: perpindahan stage, log note respons pertama, 30 aktivitas (27 Done, 3 Pending)
"""
import sys

sys.path.insert(0, SCRIPT_DIR)  # noqa: F821  (disuntikkan oleh run_odoo_script.py)

import importlib  # noqa: E402

import uniqlo_common as C  # noqa: E402
from markupsafe import Markup  # noqa: E402

importlib.reload(C)

env = env(context=dict(env.context, tracking_disable=False, mail_notrack=False,  # noqa: F821
                       mail_activity_quick_update=True, lang="en_US"))


def flush_tracking():
    """Paksa Odoo menulis log tracking (chatter) sekarang, supaya tiap perpindahan stage
    tercatat sebagai pesan terpisah, bukan digabung di akhir transaksi."""
    env.flush_all()
    env.cr.precommit.run()


def log(msg):
    print(f"[seed] {msg}")


# ---------------------------------------------------------------- 1. Perusahaan
company = env.company
idr = env.ref("base.IDR")
if not idr.active:
    idr.active = True
company_vals = {
    "name": "PT Fast Retailing Indonesia (UNIQLO Indonesia)",
    "country_id": env.ref("base.id").id,
    "city": "Jakarta",
}
company.write(company_vals)
try:
    with env.cr.savepoint():
        company.currency_id = idr
    log(f"Perusahaan: {company.name} | mata uang {company.currency_id.name}")
except Exception as exc:  # noqa: BLE001
    log(f"PERINGATAN: mata uang perusahaan tidak bisa diganti ke IDR ({exc})")

# ---------------------------------------------------------------- 2. Stage pipeline
Stage = env["crm.stage"]
kept_stages = Stage
for name, seq, is_won, xmlid, requirements in C.STAGES:
    stage = Stage.search([("name", "=", name)], limit=1)
    if not stage and xmlid:
        candidate = env.ref(xmlid, raise_if_not_found=False)
        if candidate and candidate not in kept_stages:
            stage = candidate
    vals = {"name": name, "sequence": seq, "is_won": is_won, "fold": False,
            "requirements": requirements, "team_ids": [(5, 0, 0)]}
    if stage:
        stage.write(vals)
    else:
        stage = Stage.create(vals)
    kept_stages |= stage
obsolete_stages = Stage.search([("id", "not in", kept_stages.ids)])
if obsolete_stages:
    env["crm.lead"].with_context(active_test=False).search(
        [("stage_id", "in", obsolete_stages.ids)]).write({"stage_id": kept_stages[0].id})
    obsolete_names = obsolete_stages.mapped("name")
    obsolete_stages.unlink()
    log(f"Stage bawaan dihapus: {', '.join(obsolete_names)}")
log(f"Stage aktif: {' > '.join(kept_stages.sorted('sequence').mapped('name'))}")
stages = {s.name: s for s in kept_stages}

# ---------------------------------------------------------------- 3. Lost reasons
LostReason = env["crm.lost.reason"].with_context(active_test=False)
kept_reasons = LostReason
for name, xmlid in C.LOST_REASONS:
    reason = LostReason.search([("name", "=", name)], limit=1)
    if not reason:
        candidate = env.ref(xmlid, raise_if_not_found=False)
        if candidate and candidate not in kept_reasons:
            reason = candidate
    if reason:
        reason.write({"name": name, "active": True})
    else:
        reason = LostReason.create({"name": name})
    kept_reasons |= reason
LostReason.search([("id", "not in", kept_reasons.ids), ("active", "=", True)]).write({"active": False})
log(f"Lost reasons: {', '.join(kept_reasons.mapped('name'))}")
reasons = {r.name: r for r in kept_reasons}

# ---------------------------------------------------------------- 4. Tags
Tag = env["crm.tag"]
tags = {}
for name, color in C.TAGS:
    tag = Tag.search([("name", "=", name)], limit=1)
    if tag:
        tag.color = color
    else:
        tag = Tag.create({"name": name, "color": color})
    tags[name] = tag
log(f"Tags: {', '.join(tags)}")

# ---------------------------------------------------------------- 5. Users & Sales Team
Users = env["res.users"].with_context(active_test=False, no_reset_password=True)
group_user = env.ref("base.group_user")
users = {}
for key, (display_name, login, group_xmlid, _label) in C.USERS.items():
    vals = {
        "name": display_name,
        "login": login,
        "email": login,
        "password": C.PASSWORD,
        "active": True,
        "company_id": company.id,
        "company_ids": [(6, 0, [company.id])],
        "group_ids": [(6, 0, [group_user.id, env.ref(group_xmlid).id])],
        "notification_type": "inbox",
        "tz": "Asia/Jakarta",
    }
    user = Users.search([("login", "=", login)], limit=1)
    if user:
        user.write(vals)
    else:
        user = Users.create(vals)
    users[key] = user
log(f"Users: {', '.join(u.name for u in users.values())}")

team = env.ref("sales_team.team_sales_department")
team.write({"name": "UNIQLO Indonesia CRM Team", "user_id": users["CRM Manager"].id,
            "use_opportunities": True})
TeamMember = env["crm.team.member"].with_context(active_test=False)
for user in users.values():
    member = TeamMember.search([("crm_team_id", "=", team.id), ("user_id", "=", user.id)], limit=1)
    if member:
        member.active = True
    else:
        TeamMember.create({"crm_team_id": team.id, "user_id": user.id})
log(f"Sales Team: {team.name} (leader: {team.user_id.name})")

# ---------------------------------------------------------------- 6. Bersihkan seed lama
rows = C.load_dataset()
emails = [row["Email"] for row in rows]
old_leads = env["crm.lead"].with_context(active_test=False).search([("email_from", "in", emails)])
if old_leads:
    env["mail.activity"].with_context(active_test=False).search([
        ("res_model", "=", "crm.lead"), ("res_id", "in", old_leads.ids)]).unlink()
    old_leads.unlink()
old_partners = env["res.partner"].with_context(active_test=False).search([
    ("email", "in", emails), ("user_ids", "=", False)])
if old_partners:
    old_partners.unlink()
if old_leads or old_partners:
    log(f"Seed lama dihapus: {len(old_leads)} opportunity, {len(old_partners)} kontak")

# ---------------------------------------------------------------- 7. Seeding 30 data
Partner = env["res.partner"]
PRIORITY = {"S1 - First-Time Buyer": "1", "S2 - Loyal/VIP": "2", "S3 - At-Risk/Dormant": "0"}
CAMPAIGN = {
    "S1 - First-Time Buyer": "Welcome Back Voucher (repeat order pertama)",
    "S2 - Loyal/VIP": "VIP Early Access koleksi terbaru",
    "S3 - At-Risk/Dormant": "We Miss You - reaktivasi pelanggan dormant",
}


def build_description(row):
    hours = row["First Response (Hours)"].replace(".", ",")
    return Markup(
        "<p><strong>Segmen:</strong> %s</p>"
        "<p><strong>Riwayat Belanja:</strong> %s</p>"
        "<p><strong>Kanal:</strong> %s (%s)</p>"
        "<p><strong>Tanggal Belanja Terakhir:</strong> %s</p>"
        "<p><strong>Campaign:</strong> %s</p>"
        "<p><strong>Waktu respons pertama: %s jam</strong> (dihitung dari campaign dikirim"
        " sampai pelanggan membalas pertama kali)</p>"
    ) % (row["Segment"], row["Last Purchase Product"], row["Channel"], row["Store"],
         row["Last Purchase Date"], CAMPAIGN[row["Segment"]], hours)


stage_order = C.STAGE_NAMES[:4]  # tahap 1-4 (non-won)
for row in rows:
    owner = users[row["Salesperson"]]
    partner = Partner.create({
        "name": row["Customer"],
        "email": row["Email"],
        "phone": row["Phone"],
        "city": "Jakarta",
        "country_id": env.ref("base.id").id,
        "comment": Markup("<p>%s | Lini produk favorit: %s</p>") % (row["Segment"], row["Product Line"]),
    })
    lead = env["crm.lead"].with_user(owner).create({
        "name": row["Opportunity"],
        "type": "opportunity",
        "partner_id": partner.id,
        "email_from": row["Email"],
        "phone": row["Phone"],
        "user_id": owner.id,
        "team_id": team.id,
        "stage_id": stages["Segment Identified"].id,
        "tag_ids": [(6, 0, [tags[row["Segment"]].id, tags[row["Product Line"]].id])],
        "expected_revenue": float(row["Expected Revenue"]),
        "date_deadline": row["Expected Closing"],
        "priority": PRIORITY[row["Segment"]],
        "description": build_description(row),
    })
    flush_tracking()

    # Tentukan tahap terakhir sebelum Won/Lost (Won diproses lewat action_set_won dari tahap 4)
    target = row["Stage"]
    last_open_stage = "Offer / Cross-Sell Proposed" if target == "Repeat Order Won" else target
    for stage_name in stage_order[1:stage_order.index(last_open_stage) + 1]:
        lead.write({"stage_id": stages[stage_name].id})
        flush_tracking()
        if stage_name == "Campaign Sent":
            lead.message_post(
                body=Markup("<p>Campaign <strong>%s</strong> dikirim ke pelanggan via %s.</p>")
                % (CAMPAIGN[row["Segment"]], "Email & WhatsApp"),
                message_type="comment", subtype_xmlid="mail.mt_note")

    hours = row["First Response (Hours)"].replace(".", ",")
    lead.message_post(
        body=Markup("<p>Respons pertama pelanggan tercatat: <strong>%s jam</strong> setelah campaign dikirim.</p>")
        % hours, message_type="comment", subtype_xmlid="mail.mt_note")

    # Aktivitas follow-up (1 per opportunity)
    activity = lead.activity_schedule(
        C.ACTIVITY_XMLIDS[row["Activity Type"]],
        date_deadline=row["Activity Deadline"],
        summary=row["Activity Summary"],
        note=Markup("<p>Follow-up %s untuk %s.</p>") % (row["Product Line"], row["Customer"]),
        user_id=owner.id,
    )
    if row["Activity Status"] == "Done":
        activity.with_user(owner).action_feedback(
            feedback=f"Pelanggan merespons dalam {hours} jam. "
                     f"Tertarik dengan rekomendasi {row['Product Line']} ({row['Last Purchase Product']}).")
    flush_tracking()

    if row["Status"] == "Won":
        lead.action_set_won()
    elif row["Status"] == "Lost":
        lead.action_set_lost(lost_reason_id=reasons[row["Lost Reason"]].id)
    flush_tracking()

env.cr.commit()
log(f"{len(rows)} pelanggan + {len(rows)} opportunity berhasil dibuat dan di-commit.")

# ---------------------------------------------------------------- Ringkasan
print()
print("=" * 66)
print("KREDENSIAL LOGIN (http://localhost:8070)")
print("=" * 66)
for key, (display_name, login, _group, label) in C.USERS.items():
    print(f"- {display_name:<32} login: {login:<30} password: {C.PASSWORD}  [CRM: {label}]")
print()
C.print_kpis(C.compute_kpis(env))
