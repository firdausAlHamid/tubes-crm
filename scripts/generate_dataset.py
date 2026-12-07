"""
Generate dataset sintetis 30 pelanggan UNIQLO Indonesia untuk prototipe CRM Odoo 19 CE.

Output : data/CRM_UNIQLOIndonesia_Dataset30.csv
Jalankan: .\\venv\\Scripts\\python.exe scripts\\generate_dataset.py

Dataset bersifat deterministik (tanpa random) supaya angka KPI selalu sama:
  - Repeat Order Conversion Rate : 12 Won / 30        = 40%
  - Follow-Up Completion Rate    : 27 Done / 30 aktivitas = 90%
  - Average First Response Time  : 75 jam / 30        = 2,5 jam
"""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "data" / "CRM_UNIQLOIndonesia_Dataset30.csv"

S1, S2, S3 = "S1 - First-Time Buyer", "S2 - Loyal/VIP", "S3 - At-Risk/Dormant"
ST1, ST2, ST3, ST4, ST5 = (
    "Segment Identified",
    "Campaign Sent",
    "Customer Engaged",
    "Offer / Cross-Sell Proposed",
    "Repeat Order Won",
)
FA, MS = "Fashion Advisor", "Marketing Specialist"

PRODUCTS = {
    "AIRism": ["AIRism Cotton Oversized T-Shirt", "AIRism Seamless Boxer Briefs", "AIRism UV Protection Mesh Cardigan"],
    "HEATTECH": ["HEATTECH Extra Warm Crew Neck T-Shirt", "HEATTECH Ultra Warm Leggings", "HEATTECH Fleece Turtleneck"],
    "UT": ["UT Graphic T-Shirt (Studio Ghibli)", "UT Graphic T-Shirt (Pokemon)", "UT Graphic T-Shirt (Kaws)"],
    "Essentials": ["Ultra Light Down Jacket", "Smart Ankle Pants", "Oxford Slim Fit Shirt"],
}
STORES = [
    "UNIQLO Grand Indonesia",
    "UNIQLO Pondok Indah Mall",
    "UNIQLO Tunjungan Plaza",
    "UNIQLO Paris Van Java",
    "UNIQLO Gandaria City",
]
ACTIVITY_TYPES = ["Call", "Email", "To-Do"]

# (nama, segmen, lini produk, stage, status, lost reason, salesperson, expected revenue, first response jam)
# Baris 1 wajib: Andi Pratama (sampel demo end-to-end).
ROWS = [
    # ---------------- S1 - First-Time Buyer (10): 4 Won, 2 Lost, 4 Open ----------------
    ("Andi Pratama",      S1, "AIRism",     ST5, "Won",  "",                   FA, 499000,  1.5),
    ("Budi Santoso",      S1, "HEATTECH",   ST5, "Won",  "",                   MS, 399000,  2.0),
    ("Citra Lestari",     S1, "UT",         ST5, "Won",  "",                   FA, 299000,  3.0),
    ("Dewi Anggraini",    S1, "Essentials", ST5, "Won",  "",                   MS, 799000,  2.5),
    ("Eko Saputra",       S1, "AIRism",     ST3, "Lost", "Stok Ukuran Habis",  FA, 349000,  4.0),
    ("Fajar Nugroho",     S1, "HEATTECH",   ST2, "Lost", "Tidak Merespons",    MS, 449000,  1.0),
    ("Gita Permata",      S1, "UT",         ST1, "Open", "",                   FA, 299000,  3.5),
    ("Hendra Wijaya",     S1, "Essentials", ST2, "Open", "",                   MS, 599000,  2.0),
    ("Indah Puspita",     S1, "AIRism",     ST3, "Open", "",                   FA, 399000,  2.5),
    ("Joko Susilo",       S1, "HEATTECH",   ST4, "Open", "",                   MS, 499000,  3.0),
    # ---------------- S2 - Loyal/VIP (10): 6 Won, 2 Lost, 2 Open ----------------
    ("Kartika Sari",      S2, "Essentials", ST5, "Won",  "",                   FA, 1299000, 2.0),
    ("Lukman Hakim",      S2, "UT",         ST5, "Won",  "",                   MS, 899000,  1.5),
    ("Maya Kusuma",       S2, "AIRism",     ST5, "Won",  "",                   FA, 999000,  3.0),
    ("Nanda Pratiwi",     S2, "HEATTECH",   ST5, "Won",  "",                   MS, 1099000, 2.5),
    ("Oki Firmansyah",    S2, "Essentials", ST5, "Won",  "",                   FA, 1500000, 3.5),
    ("Putri Ramadhani",   S2, "UT",         ST5, "Won",  "",                   MS, 749000,  2.0),
    ("Rizky Maulana",     S2, "AIRism",     ST4, "Lost", "Harga Tidak Sesuai", FA, 1199000, 1.0),
    ("Sinta Dewanti",     S2, "HEATTECH",   ST3, "Lost", "Stok Ukuran Habis",  MS, 899000,  4.5),
    ("Taufik Hidayat",    S2, "Essentials", ST4, "Open", "",                   FA, 1399000, 2.5),
    ("Umi Kalsum",        S2, "UT",         ST3, "Open", "",                   MS, 699000,  2.5),
    # ---------------- S3 - At-Risk/Dormant (10): 2 Won, 0 Lost, 8 Open ----------------
    ("Vina Oktaviani",    S3, "AIRism",     ST5, "Won",  "",                   FA, 549000,  3.0),
    ("Wahyu Kurniawan",   S3, "HEATTECH",   ST5, "Won",  "",                   MS, 649000,  2.0),
    ("Yanti Marlina",     S3, "UT",         ST1, "Open", "",                   FA, 299000,  4.0),
    ("Zainal Arifin",     S3, "Essentials", ST1, "Open", "",                   MS, 599000,  1.5),
    ("Agus Setiawan",     S3, "AIRism",     ST2, "Open", "",                   FA, 349000,  2.5),
    ("Bella Safitri",     S3, "HEATTECH",   ST2, "Open", "",                   MS, 449000,  3.5),
    ("Cahyo Purnomo",     S3, "UT",         ST2, "Open", "",                   FA, 399000,  2.0),
    ("Dian Novitasari",   S3, "Essentials", ST3, "Open", "",                   MS, 699000,  1.0),
    ("Erlangga Putra",    S3, "AIRism",     ST3, "Open", "",                   FA, 499000,  3.0),
    ("Fitri Handayani",   S3, "HEATTECH",   ST4, "Open", "",                   MS, 549000,  2.5),
]

# 3 aktivitas follow-up yang masih pending (sisanya 27 = Done)
PENDING_ROWS = {10, 20, 30}  # nomor baris (1-based): Joko Susilo, Umi Kalsum, Fitri Handayani

# Tanggal (deterministik, relatif terhadap timeline proyek Desember 2026)
LAST_PURCHASE = {
    S1: ["2026-11-02", "2026-11-05", "2026-11-08", "2026-11-11", "2026-11-14",
         "2026-11-17", "2026-11-20", "2026-11-23", "2026-11-26", "2026-11-29"],
    S2: ["2026-11-10", "2026-11-18", "2026-11-21", "2026-11-24", "2026-11-27",
         "2026-11-12", "2026-11-15", "2026-11-19", "2026-11-25", "2026-11-28"],
    S3: ["2026-05-14", "2026-06-02", "2026-06-20", "2026-07-08", "2026-07-26",
         "2026-08-03", "2026-08-15", "2026-08-21", "2026-08-30", "2026-09-04"],
}


def fmt_hours(value):
    """2.5 -> '2,5' (format desimal Indonesia)."""
    return f"{value:.1f}".replace(".", ",")


def email_for(name):
    return ".".join(name.lower().split()) + "@example.com"


def build_rows():
    rows = []
    seg_counter = {S1: 0, S2: 0, S3: 0}
    for idx, (name, seg, line, stage, status, lost_reason, sales, revenue, resp) in enumerate(ROWS, start=1):
        seg_idx = seg_counter[seg]
        seg_counter[seg] += 1
        product = PRODUCTS[line][seg_idx % 3]
        if idx == 1:
            product = "AIRism Cotton Oversized T-Shirt"
        channel = "Offline Store" if idx % 3 != 0 else "Click & Collect"
        if idx == 1:
            channel = "Offline Store"
        store = STORES[(idx - 1) % len(STORES)]
        last_purchase = LAST_PURCHASE[seg][seg_idx]
        act_type = ACTIVITY_TYPES[(idx - 1) % 3]
        act_status = "Pending" if idx in PENDING_ROWS else "Done"
        # Done: deadline di masa lalu (sudah dikerjakan). Pending: deadline mendatang.
        act_deadline = f"2026-12-{9 + sorted(PENDING_ROWS).index(idx):02d}" if idx in PENDING_ROWS \
            else f"2026-11-{(idx % 28) + 1:02d}" if idx <= 28 else f"2026-12-0{idx - 28}"
        closing = f"2026-12-{10 + (idx % 20):02d}" if status == "Open" else f"2026-12-{(idx % 6) + 1:02d}"
        title = f"Repeat Order - {name} ({line} Cross-Sell)"
        summary = {
            "Call": f"Telepon follow-up {line} - {name}",
            "Email": f"Kirim email campaign {line} - {name}",
            "To-Do": f"Siapkan rekomendasi {line} - {name}",
        }[act_type]
        notes = (
            f"Riwayat beli: {product} via {channel} ({store}). "
            f"Tanggal belanja terakhir: {last_purchase}. "
            f"Waktu respons pertama: {fmt_hours(resp)} jam."
        )
        rows.append({
            "No": idx,
            "Opportunity": title,
            "Customer": name,
            "Email": email_for(name),
            "Phone": f"0812-0000-{idx:04d}",
            "Segment": seg,
            "Product Line": line,
            "Tags": f"{seg},{line}",
            "Stage": stage,
            "Status": status,
            "Lost Reason": lost_reason,
            "Salesperson": sales,
            "Expected Revenue": revenue,
            "Expected Closing": closing,
            "Channel": channel,
            "Store": store,
            "Last Purchase Date": last_purchase,
            "Last Purchase Product": product,
            "First Response (Hours)": resp,
            "Activity Type": act_type,
            "Activity Summary": summary,
            "Activity Status": act_status,
            "Activity Deadline": act_deadline,
            "Notes": notes,
        })
    return rows


def validate(rows):
    assert len(rows) == 30
    for seg in (S1, S2, S3):
        assert sum(r["Segment"] == seg for r in rows) == 10, seg
    assert sum(r["Status"] == "Won" for r in rows) == 12
    assert sum(r["Activity Status"] == "Done" for r in rows) == 27
    assert abs(sum(r["First Response (Hours)"] for r in rows) / 30 - 2.5) < 1e-9
    assert all(r["Lost Reason"] for r in rows if r["Status"] == "Lost")
    assert all(r["Activity Status"] == "Done" for r in rows if r["Status"] != "Open"), \
        "Aktivitas pending hanya boleh di opportunity yang masih Open"
    assert all(299000 <= r["Expected Revenue"] <= 1500000 for r in rows)
    assert len({r["Email"] for r in rows}) == 30


def main():
    rows = build_rows()
    validate(rows)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    won = sum(r["Status"] == "Won" for r in rows)
    done = sum(r["Activity Status"] == "Done" for r in rows)
    avg = sum(r["First Response (Hours)"] for r in rows) / len(rows)
    print(f"Dataset ditulis ke {OUTPUT}")
    print(f"  Conversion Rate      : {won}/30 = {won / 30:.0%}")
    print(f"  Follow-Up Completion : {done}/30 = {done / 30:.0%}")
    print(f"  Avg First Response   : {fmt_hours(avg)} jam")


if __name__ == "__main__":
    main()
