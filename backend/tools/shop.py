"""Generate only the public demo clothing catalog. No user or supplier data."""
import json
from backend import config as cfg
from backend.tools.readonly import select
from backend.tools.load_demo import catalog


def public_catalog():
    prices = {item[0]:item[2] for item in catalog("libosxona")}
    products = select("libosxona","SELECT sku,nomi,kategoriya,material,narx FROM mahsulotlar ORDER BY rowid")
    for p in products:
        p["price"] = prices[p["nomi"]]
        p["options"] = select("libosxona","""SELECT v.variant_id id,r.nomi color,v.olcham size,q.filial branch,q.soni qty
                           FROM variantlar v JOIN qoldiq q USING(variant_id) JOIN ranglar r ON r.kod=v.rang
                           WHERE v.sku=? AND q.soni>0 ORDER BY v.rowid,q.filial""",(p["sku"],),limit=100)
    return products


def lookup(data):
    if not isinstance(data,dict) or set(data)!={"id","branch","qty"}:
        raise ValueError
    if type(data["qty"]) is not int or not 1<=data["qty"]<=20 or not all(isinstance(data[k],str) for k in ("id","branch")):
        raise ValueError
    rows = select("libosxona","""SELECT m.nomi,m.kategoriya,m.narx,r.nomi color,v.olcham size,f.nomi branch,q.soni qty
                FROM variantlar v JOIN mahsulotlar m USING(sku) JOIN qoldiq q USING(variant_id)
                JOIN ranglar r ON r.kod=v.rang JOIN filiallar f ON f.id=q.filial
                WHERE v.variant_id=? AND q.filial=?""",(data["id"],data["branch"]))
    if not rows or rows[0]["qty"]<data["qty"]:
        raise ValueError
    item=rows[0]
    item["price"] = next(p[2] for p in catalog("libosxona") if p[0]==item["nomi"])
    return item


if __name__=="__main__":
    path=cfg.ROOT/"public/shop/catalog.json"
    path.write_text(json.dumps(public_catalog(),ensure_ascii=False,separators=(",",":")),encoding="utf8")
