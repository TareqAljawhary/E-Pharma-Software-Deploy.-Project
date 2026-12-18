"""Fill a fresh development database with demo accounts and sample products.

Run from the backend folder:  python seed.py
Demo logins (development only!):
  admin@epharma.test       / Admin12345
  pharmacist@epharma.test  / Pharma12345
  customer@epharma.test    / Customer12345
Marketplace demo pharmacists (password Pharma12345):
  pharmacist2@epharma.test  Arslan Eczanesi, Kadıköy (verified)
  pharmacist3@epharma.test  Öztürk Eczanesi, Bakırköy (verified)
  pharmacist4@epharma.test  Aydın Eczanesi, Üsküdar (waiting for admin approval)
Running it again on a database that already has data only adds what is missing.
"""
from decimal import Decimal

from sqlalchemy import select

import app.models  # noqa: F401
from app.core.database import Base, SessionLocal, engine
from app.core.security import hash_password
from app.data.leaflets import LEAFLETS
from app.models import Category, Pharmacy, PharmacyDocument, PharmacyStatus, Product, Role, User
from app.services.documents import store_document
from app.services.marketplace import ensure_house_pharmacy, tidy_demo_data


# Real medicines with real, freely licensed package photos from Wikimedia Commons.
# The backgrounds were removed so only the package shows on white. The photos are stored in
# frontend/public/products/ (credits and licences in CREDITS.md there, and on each product page).
# (name, active ingredient, category, price, stock, needs prescription, photo, credit, leaflet)
# The first three keep ids 1-3 so older demos and guides still match.
# The short leaflet below is the OLD text; new databases get the fuller text from
# app/data/leaflets.py (the AI assistant answers from it).
PRODUCTS = [
    ("Panado Paracetamol 500 mg Tablets", "Paracetamol", "Pain relief", "45.00", 200, False,
     "panado", "Discott, public domain",
     "Paracetamol is used to treat pain and fever. Adults: 1-2 tablets every 4-6 hours, no more than "
     "8 tablets in 24 hours. Do not take with other medicines containing paracetamol."),
    ("Vigantol Vitamin D3 Oral Drops 10 ml", "Cholecalciferol", "Vitamins & supplements", "120.00", 80, False,
     "vigantol", "Mvejr, CC BY 4.0",
     "Vitamin D3 supports bone health. Take the number of drops your doctor or pharmacist advises, "
     "once a day, on a spoon or with food."),
    ("Rivotril 0.5 mg Tablets", "Clonazepam", "Neurology", "95.00", 30, True,
     "rivotril", "Tomino de WS, CC BY-SA 4.0",
     "Clonazepam is a prescription medicine for certain seizure and panic disorders. It can cause "
     "drowsiness. Do not drink alcohol while taking it."),
    ("Ibalgin Rapidcaps 400 mg Soft Capsules", "Ibuprofen", "Pain relief", "65.00", 150, False,
     "ibalgin", "Wesalius, CC BY-SA 4.0",
     "Ibuprofen is an anti-inflammatory painkiller for headache, toothache, period pain and fever. "
     "Take with or after food. Do not use if you have a stomach ulcer or are in the last 3 months of "
     "pregnancy. Ask a pharmacist if you have asthma or kidney problems."),
    ("Algofren Ibuprofen 100 mg/5 ml Syrup", "Ibuprofen", "Pain relief", "58.00", 60, False,
     "algofren", "NikosLikomitros, CC0",
     "Children's ibuprofen syrup for pain and fever. The dose depends on the child's age and weight: "
     "always use the measuring syringe and follow the table on the leaflet. Give with food or milk."),
    ("Aerius 5 mg Tablets", "Desloratadine", "Allergy", "98.00", 120, False,
     "aerius", "Tomino de WS, CC BY-SA 4.0",
     "Desloratadine is an antihistamine for hay fever, allergic runny nose and itchy hives. "
     "Adults: one tablet a day. It rarely causes drowsiness."),
    ("Anefrin Oxymetazoline 0.05% Nasal Spray", "Oxymetazoline", "Cold & flu", "52.00", 90, False,
     "nasal-spray", "TaurusEmerald, CC BY-SA 4.0",
     "Oxymetazoline spray unblocks a stuffy nose during colds and sinusitis. Use 1-2 sprays in each "
     "nostril up to twice a day. Do not use for more than 3 days in a row, or the stuffiness can come back worse."),
    ("Strepsils Honey & Lemon Lozenges", "Amylmetacresol, dichlorobenzyl alcohol", "Cold & flu", "42.00", 4, False,
     "strepsils", "Horizon206, CC BY-SA 4.0",
     "Lozenges for the relief of sore throat. Let one lozenge dissolve slowly in the mouth every "
     "2-3 hours, at most 12 in 24 hours. Not suitable for children under 6 years."),
    ("Celaskon Vitamin C 500 mg Long Effect Capsules", "Ascorbic acid", "Vitamins & supplements", "85.00", 70, False,
     "celaskon", "1milk6ice, CC0",
     "Vitamin C supports the immune system. The capsules release vitamin C slowly. Take one capsule a day."),
    ("Diclofenac Duo 75 mg Capsules", "Diclofenac sodium", "Pain relief", "78.00", 50, True,
     "diclofenac-duo", "Tomino de WS, CC BY-SA 4.0",
     "Diclofenac is an anti-inflammatory painkiller for joint, muscle and back pain. Swallow whole with "
     "water during a meal. Do not use with other painkillers like ibuprofen. Prescription medicine."),
    ("Bepanthen Eye & Nose Ointment", "Dexpanthenol 5%", "Skin care", "75.00", 40, False,
     "bepanthen", "Mattes, public domain",
     "Dexpanthenol ointment soothes and helps heal dry or irritated skin around the eyes and inside the "
     "nose. Apply a small amount 2-3 times a day. For external use only."),
    ("Dolgit Ibuprofen 5% Cream", "Ibuprofen", "Pain relief", "70.00", 35, False,
     "dolgit", "Retired electrician, CC0",
     "Ibuprofen cream relieves muscle and joint pain, sprains and back pain. Rub a thin layer on the painful "
     "area up to 3 times a day. Do not use on broken skin. Wash your hands after use."),
    ("Omeprazol Actavis 20 mg Capsules", "Omeprazole", "Digestive health", "72.00", 45, True,
     "omeprazol-actavis", "W.carter, CC0",
     "Omeprazole reduces stomach acid. It is used for heartburn, reflux and stomach ulcers. Swallow the "
     "capsule whole before a meal. Prescription medicine."),
    ("Amoxicillin 500 mg Capsules", "Amoxicillin", "Antibiotics", "88.00", 35, True,
     "amoxicillin", "Smile a While, CC BY 3.0",
     "Amoxicillin is a penicillin antibiotic for bacterial infections. Finish the whole course even if "
     "you feel better. Do not take it if you are allergic to penicillin. Prescription medicine."),
    ("Agen 5 mg Tablets", "Amlodipine", "Heart & blood pressure", "64.00", 0, True,
     "agen", "Wesalius, CC BY-SA 4.0",
     "Amlodipine lowers high blood pressure and helps prevent chest pain (angina). It may cause ankle "
     "swelling or headache. Prescription medicine."),
]


def upgrade_schema() -> None:
    from app.core.schema_upgrade import add_missing_columns  # noqa: PLC0415
    added = add_missing_columns(engine)
    if added:
        print("Database upgraded for the marketplace:", ", ".join(added))


def upgrade_leaflets(db) -> int:
    """Old databases: replace the old short leaflet of a built-in medicine with the fuller one.

    Only leaflets that were never edited by an admin are changed."""
    old = {p[0]: p[8] for p in PRODUCTS}
    n = 0
    for product in db.scalars(select(Product)):
        if product.name in LEAFLETS and product.leaflet_text == old.get(product.name):
            product.leaflet_text = LEAFLETS[product.name]
            n += 1
    db.commit()
    return n


DEMO_NAMES = {"Demo Admin": "Elif Demir", "Demo Pharmacist": "Mehmet Kaya", "Demo Customer": "Ayşe Yılmaz"}


def rename_demo_users(db) -> None:
    """Old databases: give the 3 demo accounts real-looking names (the header shows "Hello, <name>")."""
    for user in db.scalars(select(User).where(User.full_name.in_(DEMO_NAMES))):
        user.full_name = DEMO_NAMES[user.full_name]
    db.commit()


# Demo marketplace: (owner e-mail, owner name, pharmacy, status, [(product name, price, stock)])
DEMO_PHARMACIES = [
    ("pharmacist2@epharma.test", "Zeynep Arslan",
     dict(name="Arslan Eczanesi", licence_number="34-ECZ-2041", phone="02163456789", city="İstanbul",
          district="Kadıköy", address="Moda Cd. 45, Caferağa", latitude=40.9869, longitude=29.0254),
     PharmacyStatus.APPROVED,
     [("Panado Paracetamol 500 mg Tablets", "42.50", 120), ("Ibalgin Rapidcaps 400 mg Soft Capsules", "62.00", 60),
      ("Aerius 5 mg Tablets", "99.00", 40), ("Strepsils Honey & Lemon Lozenges", "40.00", 25),
      ("Vigantol Vitamin D3 Oral Drops 10 ml", "118.00", 30), ("Rivotril 0.5 mg Tablets", "95.00", 10)]),
    ("pharmacist3@epharma.test", "Can Öztürk",
     dict(name="Öztürk Eczanesi", licence_number="34-ECZ-3117", phone="02125432198", city="İstanbul",
          district="Bakırköy", address="İstanbul Cd. 18, Cevizlik", latitude=40.9801, longitude=28.8724),
     PharmacyStatus.APPROVED,
     [("Panado Paracetamol 500 mg Tablets", "44.00", 80), ("Celaskon Vitamin C 500 mg Long Effect Capsules", "82.00", 50),
      ("Bepanthen Eye & Nose Ointment", "73.00", 20), ("Omeprazol Actavis 20 mg Capsules", "70.00", 25),
      ("Agen 5 mg Tablets", "63.00", 12), ("Anefrin Oxymetazoline 0.05% Nasal Spray", "50.00", 35)]),
    ("pharmacist4@epharma.test", "Selin Aydın",
     dict(name="Aydın Eczanesi", licence_number="34-ECZ-4502", phone="02163219876", city="İstanbul",
          district="Üsküdar", address="Hakimiyeti Milliye Cd. 7, Mimar Sinan", latitude=41.0255, longitude=29.0153),
     PharmacyStatus.PENDING, []),
]


def demo_pdf(title: str) -> bytes:
    """A tiny one-page PDF that clearly says it is a demo, used as a sample proof document."""
    text = f"BT /F1 20 Tf 60 760 Td ({title}) Tj 0 -30 Td /F1 12 Tf (Demo document for the E-Pharma prototype.) Tj ET"
    objs = ["<< /Type /Catalog /Pages 2 0 R >>", "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R "
            "/Resources << /Font << /F1 5 0 R >> >> >>",
            f"<< /Length {len(text)} >>\nstream\n{text}\nendstream",
            "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    out, offsets = "%PDF-1.4\n", []
    for i, body in enumerate(objs, 1):
        offsets.append(len(out.encode()))
        out += f"{i} 0 obj\n{body}\nendobj\n"
    xref = len(out.encode())
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n" + "".join(f"{o:010d} 00000 n \n" for o in offsets)
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n"
    return out.encode()


def seed_marketplace(db) -> int:
    """Add the house pharmacy and the demo pharmacies if they are missing. Returns how many were added."""
    ensure_house_pharmacy(db)
    templates = {p.name: p for p in db.scalars(select(Product).order_by(Product.id))}
    added = 0
    for email, full_name, info, status, offers in DEMO_PHARMACIES:
        if db.scalar(select(Pharmacy).where(Pharmacy.licence_number == info["licence_number"])):
            continue
        owner = db.scalar(select(User).where(User.email == email))
        if owner is None:
            owner = User(email=email, full_name=full_name, password_hash=hash_password("Pharma12345"),
                         role=Role.PHARMACIST)
            db.add(owner)
            db.flush()
        ph = Pharmacy(owner_id=owner.id, status=status, **info)
        db.add(ph)
        for kind, title in (("diploma", "Pharmacist diploma"), ("licence", "Pharmacy operating licence")):
            ph.documents.append(PharmacyDocument(kind=kind, original_name=f"{kind}-demo.pdf",
                                                 file_path=store_document(demo_pdf(f"{title}: {full_name}"), ".pdf"),
                                                 mime_type="application/pdf"))
        db.flush()
        for name, price, stock in offers:
            t = templates.get(name)
            if t is None:
                continue  # the house product was renamed or deleted: skip this offer
            db.add(Product(name=t.name, active_ingredient=t.active_ingredient, category_id=t.category_id,
                           price=Decimal(price), stock_quantity=stock, is_controlled=t.is_controlled,
                           leaflet_text=t.leaflet_text, image_url=t.image_url, image_credit=t.image_credit,
                           pharmacy_id=ph.id))
        added += 1
    db.commit()
    tidy_demo_data(db)  # Turkish leaflets, house pharmacy name
    return added


def run() -> None:
    Base.metadata.create_all(bind=engine)
    upgrade_schema()  # older databases get the marketplace columns, data is kept
    db = SessionLocal()
    if db.scalar(select(User).limit(1)):
        updated = upgrade_leaflets(db)
        rename_demo_users(db)
        stores = seed_marketplace(db)
        print("Database already has data, so your accounts and products were kept.")
        if stores:
            print(f"Added {stores} demo pharmacies for the marketplace (passwords: Pharma12345).")
        if updated:
            print(f"Updated {updated} medicine leaflet(s) to the fuller version (for the AI assistant).")
        return

    for email, name, pw, role in [
        ("admin@epharma.test", "Elif Demir", "Admin12345", Role.ADMIN),
        ("pharmacist@epharma.test", "Mehmet Kaya", "Pharma12345", Role.PHARMACIST),
        ("customer@epharma.test", "Ayşe Yılmaz", "Customer12345", Role.CUSTOMER),
    ]:
        db.add(User(email=email, full_name=name, password_hash=hash_password(pw), role=role))

    cats = {name: Category(name=name) for name in [
        "Pain relief", "Neurology", "Vitamins & supplements", "Cold & flu", "Allergy",
        "Digestive health", "Skin care", "Antibiotics", "Heart & blood pressure",
    ]}
    db.add_all(cats.values())
    db.flush()

    for name, ingredient, cat, price, stock, rx, photo, credit, leaflet in PRODUCTS:
        db.add(Product(name=name, active_ingredient=ingredient, category_id=cats[cat].id, price=Decimal(price),
                       stock_quantity=stock, is_controlled=rx, leaflet_text=LEAFLETS.get(name, leaflet),
                       image_url=f"/products/{photo}.jpg",
                       image_credit=f"Photo: {credit}, via Wikimedia Commons (background removed)"))
    db.commit()
    seed_marketplace(db)
    print("Seed data created (with 3 demo pharmacies; one is waiting for admin approval).")


if __name__ == "__main__":
    run()
