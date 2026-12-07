"""
Pengujian otomatis CRM UNIQLO Indonesia (Odoo 19 CE): verifikasi konfigurasi, KPI, dan TC-01 s.d. TC-05.

Jalankan dari folder E:\\tubes-crm (setelah seed_uniqlo_crm.py):
    .\\venv\\Scripts\\python.exe scripts\\run_odoo_script.py scripts\\test_uniqlo_crm.py

Semua data yang dibuat selama pengujian di-ROLLBACK di akhir, sehingga 30 data seed
dan angka KPI tidak berubah. Exit code 1 jika ada test yang FAIL.
"""
import sys
import traceback

sys.path.insert(0, SCRIPT_DIR)  # noqa: F821  (disuntikkan oleh run_odoo_script.py)

import importlib  # noqa: E402

import psycopg2  # noqa: E402
import uniqlo_common as C  # noqa: E402
from odoo.exceptions import AccessError, UserError, ValidationError  # noqa: E402
from odoo.tools import html2plaintext, mute_logger  # noqa: E402

importlib.reload(C)

env = env(context=dict(env.context, mail_activity_quick_update=True, lang="en_US"))  # noqa: F821

RESULTS = []


def flush_tracking():
    env.flush_all()
    env.cr.precommit.run()


def rupiah(value):
    return "Rp" + f"{value:,.0f}".replace(",", ".")


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def run_test(code, title, func):
    print(f"\n--- {code}: {title}", flush=True)
    try:
        with env.cr.savepoint():
            details = func() or []
            for line in details:
                print(f"    - {line}")
            env.flush_all()
        RESULTS.append((code, title, "PASS", ""))
        print(f"    => PASS")
    except Exception as exc:  # noqa: BLE001
        RESULTS.append((code, title, "FAIL", str(exc)))
        print(f"    => FAIL: {exc}")
        traceback.print_exc(limit=3)


# ---------------------------------------------------------------- data referensi
ms = C.get_user(env, "Marketing Specialist")
fa = C.get_user(env, "Fashion Advisor")
mgr = C.get_user(env, "CRM Manager")
stages = {name: C.get_stage(env, name) for name in C.STAGE_NAMES}
tag = {name: C.get_tag(env, name) for name, _color in C.TAGS}


# ================================================================ KONFIGURASI
def test_config():
    out = []
    all_stages = env["crm.stage"].search([], order="sequence")
    check(all_stages.mapped("name") == C.STAGE_NAMES,
          f"Stage pipeline tidak sesuai: {all_stages.mapped('name')}")
    check(all_stages.mapped("sequence") == [1, 2, 3, 4, 5], "Sequence stage harus 1..5")
    won_stages = all_stages.filtered("is_won")
    check(won_stages.mapped("name") == ["Repeat Order Won"], "Hanya 'Repeat Order Won' yang is_won")
    out.append(f"5 stage: {' > '.join(all_stages.mapped('name'))} (won: Repeat Order Won)")

    reasons = env["crm.lost.reason"].search([])
    check(sorted(reasons.mapped("name")) == sorted(n for n, _x in C.LOST_REASONS),
          f"Lost reason tidak sesuai: {reasons.mapped('name')}")
    out.append(f"Lost reasons: {', '.join(reasons.mapped('name'))}")

    for name, color in C.TAGS:
        check(tag[name] and tag[name].color == color, f"Tag '{name}' tidak ada / warna salah")
    out.append(f"7 tag berwarna: {', '.join(tag)}")

    check(mgr.has_group("sales_team.group_sale_manager"), "CRM Manager bukan Administrator")
    check(ms.has_group("sales_team.group_sale_salesman_all_leads")
          and not ms.has_group("sales_team.group_sale_manager"), "Marketing Specialist bukan 'All Documents'")
    check(fa.has_group("sales_team.group_sale_salesman")
          and not fa.has_group("sales_team.group_sale_salesman_all_leads"), "Fashion Advisor bukan 'Own Documents'")
    out.append("Hak akses: Manager=Administrator, Marketing=All Documents, Advisor=Own Documents Only")

    # Record rule: Fashion Advisor hanya melihat opportunity miliknya
    fa_visible = env["crm.lead"].with_user(fa).search([])
    check(fa_visible and all(lead.user_id == fa for lead in fa_visible),
          "Fashion Advisor bisa melihat opportunity milik user lain")
    ms_visible = env["crm.lead"].with_user(ms).search_count([])
    out.append(f"Record rule OK: Fashion Advisor melihat {len(fa_visible)} opportunity miliknya, "
               f"Marketing Specialist melihat {ms_visible} (semua yang aktif)")
    return out


def test_dataset():
    out = []
    leads = C.seed_leads(env)
    check(len(leads) == 30, f"Jumlah opportunity seed = {len(leads)}, harus 30")
    for seg in ("S1 - First-Time Buyer", "S2 - Loyal/VIP", "S3 - At-Risk/Dormant"):
        n = len(leads.filtered(lambda lead, s=seg: tag[s] in lead.tag_ids))
        check(n == 10, f"Segmen {seg} = {n}, harus 10")
    out.append("Distribusi segmen: S1=10, S2=10, S3=10")

    andi = leads.filtered(lambda lead: lead.email_from == "andi.pratama@example.com")
    check(len(andi) == 1, "Sampel Andi Pratama tidak ditemukan")
    check(andi.name == "Repeat Order - Andi Pratama (AIRism Cross-Sell)", f"Judul Andi salah: {andi.name}")
    check(andi.partner_id.name == "Andi Pratama", "Partner Andi salah")
    check(andi.phone == "0812-0000-0001", f"Phone Andi salah: {andi.phone}")
    check(andi.expected_revenue == 499000, f"Expected revenue Andi = {andi.expected_revenue}")
    check(set(andi.tag_ids.mapped("name")) == {"S1 - First-Time Buyer", "AIRism"}, "Tag Andi salah")
    notes = html2plaintext(andi.description)
    check("AIRism Cotton Oversized T-Shirt" in notes and "Offline Store" in notes
          and "Waktu respons pertama" in notes, "Internal notes Andi tidak lengkap")
    out.append(f"Sampel Andi Pratama OK ({andi.stage_id.name}, {rupiah(andi.expected_revenue)}, "
               f"mata uang {andi.company_currency.name})")

    phones = sorted(leads.mapped("phone"))
    check(phones == [f"0812-0000-{i:04d}" for i in range(1, 31)], "Nomor telepon tidak 0001..0030")
    check(all(lead.email_from.endswith("@example.com") for lead in leads), "Email harus @example.com")
    check(all(lead.user_id in (fa | ms) for lead in leads), "Salesperson harus FA / Marketing")
    check(all(299000 <= lead.expected_revenue <= 1500000 for lead in leads), "Revenue di luar rentang")
    check(all(lead.date_deadline and lead.description and lead.partner_id for lead in leads),
          "Ada field wajib yang kosong")
    lost = leads.filtered(lambda lead: lead.won_status == "lost")
    check(all(lead.lost_reason_id for lead in lost), "Ada opportunity Lost tanpa lost reason")
    out.append(f"Field lengkap; {len(lost)} opportunity Lost semuanya punya lost reason")
    return out


def test_kpi():
    kpi = C.compute_kpis(env)
    C.print_kpis(kpi)
    check(kpi["total_leads"] == 30 and kpi["won"] == 12 and round(kpi["conversion_rate"], 2) == 40,
          f"Conversion rate = {kpi['conversion_rate']:.2f}% ({kpi['won']}/{kpi['total_leads']})")
    check(kpi["total_activities"] == 30 and kpi["done_activities"] == 27
          and round(kpi["followup_rate"], 2) == 90,
          f"Follow-up rate = {kpi['followup_rate']:.2f}% ({kpi['done_activities']}/{kpi['total_activities']})")
    check(kpi["response_count"] == 30 and round(kpi["avg_response"], 4) == 2.5,
          f"Avg first response = {kpi['avg_response']} jam dari {kpi['response_count']} data")
    return []


# ================================================================ TC-01 .. TC-05
def tc01():
    Lead = env["crm.lead"].with_user(ms)
    lead = Lead.create({
        "name": "TC-01 Repeat Order - Pelanggan Uji (AIRism)",
        "type": "opportunity",
        "email_from": "tc01.pelanggan@example.com",
        "stage_id": stages["Segment Identified"].id,
        "tag_ids": [(6, 0, [tag["S1 - First-Time Buyer"].id])],
        "expected_revenue": 350000,
    })
    check(lead.create_uid == ms, "Opportunity tidak dibuat oleh Marketing Specialist")
    check(lead.stage_id == stages["Segment Identified"], f"Stage = {lead.stage_id.name}")
    check(lead.tag_ids == tag["S1 - First-Time Buyer"], "Tag tidak sesuai")
    check(lead.expected_revenue == 350000, "Expected revenue tidak tersimpan")
    return [f"Dibuat oleh {lead.create_uid.name}: '{lead.name}' | stage {lead.stage_id.name} | "
            f"tag {lead.tag_ids.name} | {rupiah(lead.expected_revenue)}"]


def tc02():
    Lead = env["crm.lead"].with_user(fa)
    lead = Lead.create({
        "name": "TC-02 Repeat Order - Pelanggan Uji (HEATTECH)",
        "type": "opportunity",
        "user_id": fa.id,
        "stage_id": stages["Segment Identified"].id,
        "tag_ids": [(6, 0, [tag["S2 - Loyal/VIP"].id, tag["HEATTECH"].id])],
        "expected_revenue": 599000,
    })
    flush_tracking()
    path = ["Segment Identified"]
    for name in ["Campaign Sent", "Customer Engaged", "Offer / Cross-Sell Proposed"]:
        lead.write({"stage_id": stages[name].id})
        flush_tracking()
        path.append(lead.stage_id.name)
    lead.action_set_won()
    flush_tracking()
    path.append(lead.stage_id.name)
    check(lead.stage_id == stages["Repeat Order Won"], f"Stage akhir = {lead.stage_id.name}")
    check(lead.won_status == "won", f"won_status = {lead.won_status}")
    check(lead.probability == 100, f"Probabilitas = {lead.probability}")
    # Detail tracking_value_ids hanya boleh dibaca admin -> verifikasi log Chatter sebagai superuser
    messages = env["crm.lead"].browse(lead.id).message_ids
    tracking = messages.tracking_value_ids.filtered(lambda t: t.field_id.name == "stage_id")
    check(len(tracking) == 4, f"Log perpindahan stage di Chatter = {len(tracking)}, harus 4")
    authors = tracking.mail_message_id.author_id
    check(authors == fa.partner_id, f"Log stage bukan atas nama Fashion Advisor: {authors.mapped('name')}")
    return [" > ".join(path),
            f"Probabilitas = {lead.probability:.0f}%, won_status = {lead.won_status}",
            f"Chatter mencatat {len(tracking)} perpindahan stage oleh {fa.name}"]


def tc03():
    lead = env["crm.lead"].with_user(ms).create({
        "name": "TC-03 Repeat Order - Pelanggan Uji (UT)",
        "type": "opportunity",
        "user_id": fa.id,
        "stage_id": stages["Customer Engaged"].id,
        "tag_ids": [(6, 0, [tag["S1 - First-Time Buyer"].id, tag["UT"].id])],
        "expected_revenue": 299000,
    })
    activity = lead.with_user(ms).activity_schedule(
        "mail.mail_activity_data_call",
        summary="TC-03 Telepon follow-up rekomendasi UT",
        user_id=fa.id,
    )
    check(activity.user_id == fa and activity.activity_type_id == env.ref("mail.mail_activity_data_call"),
          "Aktivitas tidak ter-assign ke Fashion Advisor / tipe bukan Call")
    feedback = "Pelanggan merespons dalam 2 jam, setuju datang ke toko untuk coba ukuran."
    message_id = activity.with_user(fa).action_feedback(feedback=feedback)
    flush_tracking()
    message = env["mail.message"].browse(message_id)
    check(not activity.active, "Aktivitas belum berstatus Done (masih aktif)")
    check(message.model == "crm.lead" and message.res_id == lead.id, "Pesan Done tidak masuk ke Chatter lead")
    check(feedback in html2plaintext(message.body), "Catatan respons tidak ada di Chatter")
    check(message.author_id == fa.partner_id, "Author Chatter bukan Fashion Advisor")
    return [f"Activity '{activity.summary}' ({activity.activity_type_id.name}) -> {fa.name}",
            f"Mark Done oleh {message.author_id.name}; Chatter: \"{html2plaintext(message.body)[:90]}...\""]


def tc04():
    s3 = tag["S3 - At-Risk/Dormant"]
    domain = [("type", "=", "opportunity"), ("tag_ids", "in", s3.ids)]
    count_admin = env["crm.lead"].search_count(domain)
    count_mgr = env["crm.lead"].with_user(mgr).search_count(domain)
    check(count_admin == 10, f"Hasil filter S3 = {count_admin}, harus 10")
    check(count_mgr == 10, f"Hasil filter S3 sebagai CRM Manager = {count_mgr}, harus 10")
    return [f"Filter tag '{s3.name}' di pipeline -> {count_admin} opportunity "
            f"(CRM Manager juga melihat {count_mgr})"]


def tc05():
    out = []
    # (a) Opportunity tanpa nama harus ditolak
    error = None
    try:
        with mute_logger("odoo.sql_db"), env.cr.savepoint():
            env["crm.lead"].with_user(ms).create({
                "type": "opportunity",
                "stage_id": stages["Segment Identified"].id,
                "expected_revenue": 100000,
            })
            env.flush_all()
    except (ValidationError, UserError, psycopg2.IntegrityError) as exc:
        error = exc
    check(error is not None, "Opportunity tanpa nama ternyata berhasil disimpan")
    out.append(f"(a) Tanpa Opportunity Title ditolak: {type(error).__name__} "
               f"(field 'name' required=True)")

    # (b) Deteksi duplikat email
    andi = env["res.partner"].search([("email_normalized", "=", "andi.pratama@example.com")])
    check(len(andi) == 1, f"Master data punya {len(andi)} kontak dengan email Andi (harus 1)")
    new_lead = env["crm.lead"].with_user(ms).create({
        "name": "TC-05 Lead baru dengan email Andi",
        "type": "opportunity",
        "email_from": "ANDI.PRATAMA@example.com",
        "phone": "0812-0000-0001",
    })
    matched = new_lead._find_matching_partner()
    check(matched == andi, "Odoo tidak mengenali email yang sudah terdaftar")
    new_lead.partner_id = matched
    check(new_lead.duplicate_lead_count >= 1, "Potential duplicate lead tidak terdeteksi")
    out.append(f"(b) Email 'ANDI.PRATAMA@example.com' dikenali sebagai kontak existing '{matched.name}' "
               f"(email_normalized, case-insensitive)")
    out.append(f"    Smart button 'Similar Leads' = {new_lead.duplicate_lead_count} "
               f"({', '.join(new_lead.duplicate_lead_ids.filtered(lambda l: l != new_lead).mapped('name'))})")
    return out


try:
    run_test("CFG", "Konfigurasi pipeline, lost reason, tag, user & hak akses", test_config)
    run_test("DATA", "Dataset 30 pelanggan & sampel Andi Pratama", test_dataset)
    run_test("KPI", "Target KPI simulasi (40% / 90% / 2,5 jam)", test_kpi)
    run_test("TC-01", "Marketing Specialist membuat opportunity baru", tc01)
    run_test("TC-02", "Fashion Advisor memindahkan kartu sampai Won", tc02)
    run_test("TC-03", "Schedule Activity -> Mark Done -> Chatter", tc03)
    run_test("TC-04", "Filter pipeline tag S3 - At-Risk/Dormant = 10", tc04)
    run_test("TC-05", "Uji negatif: tanpa nama & deteksi duplikat email", tc05)
finally:
    env.cr.rollback()  # data uji tidak disimpan

print("\n" + "=" * 66)
print("RINGKASAN HASIL PENGUJIAN")
print("=" * 66)
for code, title, status, err in RESULTS:
    print(f"[{status}] {code:<6} {title}" + (f"  -> {err}" if err else ""))
failed = [r for r in RESULTS if r[2] == "FAIL"]
print(f"\nTotal: {len(RESULTS) - len(failed)} PASS, {len(failed)} FAIL")
if failed:
    sys.exit(1)
