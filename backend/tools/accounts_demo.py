"""Create six unique demo credentials in a local, untracked file."""
from pathlib import Path
import secrets

from backend import db, config as cfg
from backend.accounts import hasher
from backend.tools.load_demo import load


def create(dest):
    if not cfg.DEMO_MODE:
        raise ValueError("Demo mode is disabled")
    db.initialize()
    load()
    dest=Path(dest)
    if dest.exists():
        raise FileExistsError("Demo login file already exists")
    rows=db.rows("SELECT b.id,name,slug FROM business b JOIN businesses d ON d.id=b.id WHERE slug IS NOT NULL")
    if len(rows)!=3:
        raise ValueError("Three demo businesses required")
    with db.connection(True) as con, dest.open("x",encoding="utf-8-sig") as output:
        print("Klyra · Faqat shu kompyuterdagi demo hisoblari\nBu faylni tarqatmang. Saytga yoki GitHub’ga yuklamang.",file=output)
        for row in rows:
            print("\n"+row["name"],file=output)
            for role,label in [("owner","Egasi"),("employee","Xodim")]:
                login=f"{role}@{row['slug']}.demo.invalid"
                password=secrets.token_urlsafe(15)
                user=con.execute("INSERT INTO users(name,login,password_hash) VALUES(?,?,?) RETURNING id",
                                 (label,login,hasher.hash(password))).fetchone()[0]
                con.execute("INSERT INTO business_members VALUES(?,?,?)",(user,row["id"],role))
                print(label,login,password,sep="    ",file=output)
    dest.chmod(0o600)


if __name__=="__main__":
    create(cfg.STATE/"demo-logins.txt")
