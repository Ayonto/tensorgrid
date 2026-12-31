"""Seed the shared TensorGrid database with sample data for Postman testing.

    python seed.py            # insert sample data if the DB looks empty
    python seed.py --reset    # DROP ALL TABLES, recreate, then insert (destructive)

Prints the user ids to use as the  X-User-Id  header.
"""
import argparse
from decimal import Decimal

from database import Base, SessionLocal, engine
from models import Complaint, HostVerificationRequest, Node, User, Wallet

ADMIN_EMAIL = "admin@tensorgrid.io"


def wallet_for(db, user_id, balance):
    db.add(Wallet(user_id=user_id, balance=Decimal(str(balance)), reserved=0, currency="BDT"))


def seed(reset: bool):
    if reset:
        print("Dropping and recreating all tables...")
        Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)

    db = SessionLocal()
    try:
        if db.query(User).filter(User.email == ADMIN_EMAIL).first():
            print("Database already seeded (admin user exists). Use --reset to wipe and reseed.")
            return

        admin = User(email=ADMIN_EMAIL, full_name="Platform Admin",
                     is_researcher=True, is_admin=True, status="active")
        shahriar = User(email="shahriar@g.bracu.ac.bd", full_name="Shahriar Rahman",
                        phone="+880 1712 345678", home_address="Dhanmondi, Dhaka", status="active")
        rafiq = User(email="rafiq.h@gmail.com", full_name="Rafiq Hasan", is_host=True, status="active")
        ayesha = User(email="ayesha.k@gmail.com", full_name="Ayesha Karim", status="active")
        nusrat = User(email="nusrat.j@gmail.com", full_name="Nusrat Jahan", status="host_review")
        db.add_all([admin, shahriar, rafiq, ayesha, nusrat])
        db.flush()

        wallet_for(db, admin.id, 0)
        wallet_for(db, shahriar.id, 5000)
        wallet_for(db, rafiq.id, 12480)
        wallet_for(db, ayesha.id, 3000)
        wallet_for(db, nusrat.id, 6210)

        node1 = Node(host_id=rafiq.id, gpu_model="RTX 4090", vram_gb=24, cpu_model="Ryzen 9 5900X",
                     cpu_cores=16, system_ram_gb=64, work_path="D:\\TensorGrid", free_disk_gb=200,
                     python_versions=["3.10", "3.11", "3.12"], hourly_rate=Decimal("95"),
                     temperature_limit_c=83, status="online", cuda_version="12.4",
                     agent_api_key="tg_live_demo0001", sessions_count=37, interrupted_count=1)
        node2 = Node(host_id=rafiq.id, gpu_model="RTX 3060", vram_gb=12, cpu_model="Core i5-12400",
                     cpu_cores=6, system_ram_gb=16, work_path="D:\\TensorGrid", free_disk_gb=100,
                     python_versions=["3.10", "3.11"], hourly_rate=Decimal("30"),
                     status="offline", agent_api_key="tg_live_demo0002")
        db.add_all([node1, node2])

        db.add(HostVerificationRequest(
            user_id=nusrat.id, legal_name="Nusrat Jahan", national_id="1990123453921",
            phone="+880 1713 000678", home_address="Mirpur, Dhaka",
            payout_method="bKash", payout_account="01713000678", status="pending"))

        db.flush()
        db.add(Complaint(from_user_id=shahriar.id, about_node_id=node1.id,
                         subject="Overcharged on gan-experiment", type="billing", status="open"))
        db.commit()

        print("\nSeed complete. Use these ids as the  X-User-Id  header in Postman:\n")
        for u in db.query(User).order_by(User.id).all():
            caps = [c for c, on in (("Researcher", u.is_researcher), ("Host", u.is_host),
                                    ("Admin", u.is_admin)) if on]
            print(f"  X-User-Id: {u.id:<3} {u.full_name:<18} {u.email:<28} [{', '.join(caps)}] ({u.status})")
        print("\n  Node ids: 1 (RTX 4090, online, 95 BDT/hr) | 2 (RTX 3060, offline, 30 BDT/hr)")
    finally:
        db.close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--reset", action="store_true", help="drop all tables and reseed (destructive)")
    seed(ap.parse_args().reset)
