#!/usr/bin/env python3
"""Turn Swiggy's "Apply Coupon" page into offers.json, which the bot reads from GitHub.

1. Log in to swiggy.com/instamart, put ONE Kalyan gold coin in the cart, open "View all coupons & offers".
2. Select all, copy, save as a text file.   3. python update_offers.py page.txt --cart 7137
4. Commit and push offers.json. Remove the coin from the cart.

A coupon works on gold only if Swiggy counted the coin: with a 7,137 coin in the cart, "Add items worth 999 more"
on a 999-minimum coupon means the coin was NOT counted. Only coupon texts are saved, nothing about the account.
"""
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30))
NUM = r"(?:₹|Rs\.?)\s*([\d,]+)"


def num(m):
    return int(m.group(1).replace(",", "")) if m else 0


def parse(text, cart):
    offers = []
    parts = re.split(r"(?m)^Coupon code: ", text)
    available = bool(re.search(r"(?m)^(?!UNAVAILABLE).*AVAILABLE COUPONS", parts[0]))
    for part in parts[1:]:
        lines = [x.strip() for x in part.split("\n") if x.strip()]
        head = lines[0]
        code = re.sub(r"\s+", "", head.split(",", 1)[0])
        head = head.split(",", 1)[1].strip() if "," in head else head
        title, _, detail = head.partition(" , ")
        add = next((x for x in lines if re.match(r"Add .*items worth", x)), "")
        minimum = num(re.search(r"above\s+" + NUM, head) or re.search(NUM + r"\s*(?:&|and)\s*above", head))
        needed = num(re.search(r"worth\s+" + NUM, add))
        if add:  # some of the minimum was covered by the coin -> the coin counts
            works = bool(minimum and needed < minimum and cart < minimum)
        else:
            works = available
        pct = re.search(r"(\d+)\s*%", title)
        flat = re.search(r"\bflat\s+" + NUM, title, re.I)
        cap = re.search(r"up\s*to\s+" + NUM, head, re.I)
        offers.append({
            "code": code, "title": title, "detail": detail,
            "kind": "cashback" if re.search(r"cashback|savings|digital gold", head, re.I) else "discount",
            "pct": int(pct.group(1)) if pct else 0, "flat": num(flat), "max": num(cap), "min": minimum,
            "works_on_gold": works,
        })
        if re.search(r"(?m)^UNAVAILABLE COUPONS", part):
            available = False
    return offers


def main():
    if len(sys.argv) < 4 or sys.argv[2] != "--cart":
        sys.exit(__doc__)
    with open(sys.argv[1], encoding="utf-8-sig") as f:
        offers = parse(f.read().replace("\xa0", " "), int(sys.argv[3]))
    if not offers:
        sys.exit("No coupons found in that text. offers.json was not changed.")
    out = {"checked": datetime.now(IST).isoformat(timespec="minutes"), "cart_value": int(sys.argv[3]), "offers": offers}
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "offers.json")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(f"{len(offers)} coupons saved, {sum(o['works_on_gold'] for o in offers)} work on gold coins")


if __name__ == "__main__":
    main()
