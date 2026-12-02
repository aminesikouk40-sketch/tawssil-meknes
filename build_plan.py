#!/usr/bin/env python3
"""Génère les données JSON du plan de livraison Tawssil à partir du fichier CSV
et les injecte dans index.html entre /*PLAN_DATA_START*/ et /*PLAN_DATA_END*/.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path

HUB_NAMES = {
    "agadir": "Agadir",
    "beni mellal": "Béni Mellal",
    "casablanca": "Casablanca",
    "dakhla": "Dakhla",
    "el jadida": "El Jadida",
    "eljadida": "El Jadida",
    "errachidia": "Errachidia",
    "essaouira": "Essaouira",
    "fes": "Fès",
    "fès": "Fès",
    "guelmim": "Guelmim",
    "hoceima": "Al Hoceima",
    "al hoceima": "Al Hoceima",
    "kenitra": "Kenitra",
    "khouribga": "Khouribga",
    "laayoune": "Laâyoune",
    "laâyoune": "Laâyoune",
    "marrakech": "Marrakech",
    "meknes": "Meknès",
    "meknès": "Meknès",
    "nador": "Nador",
    "ouarzazate": "Ouarzazate",
    "ouazzane": "Ouazzane",
    "oujda": "Oujda",
    "safi": "Safi",
    "sale": "Salé",
    "salé": "Salé",
    "settat": "Settat",
    "tanger": "Tanger",
    "tantan": "Tan-Tan",
    "tan-tan": "Tan-Tan",
    "taroudant": "Taroudant",
    "taza": "Taza",
    "temara": "Temara",
    "tetouan": "Tétouan",
    "tetouane": "Tétouan",
    "tétouan": "Tétouan",
    "tiznit": "Tiznit",
}

FORTNIGHT_RE = re.compile(r"(15\s*jours|quinzaine)", re.IGNORECASE)


def clean_text(value: str) -> str:
    """Supprime les caractères invisibles et normalise les espaces."""
    value = value.replace("\u200b", "").replace("\ufeff", "").replace("\xa0", " ")
    return re.sub(r"\s+", " ", value).strip()


def normalize_hub(raw_hub: str) -> str:
    """Normalise le nom du hub (sans préfixe 'Hub', avec accents officiels)."""
    cleaned = clean_text(raw_hub)
    cleaned = re.sub(r"^hub\s+", "", cleaned, flags=re.IGNORECASE)
    key = cleaned.lower()
    return HUB_NAMES.get(key, cleaned.title())


def parse_cutoff(raw_cutoff: str) -> str | None:
    """Convertit une heure de cut-off ('12H', '15h30', '17:00') en 'HH:MM'."""
    val = clean_text(raw_cutoff)
    if not val:
        return None
    m = re.match(r"^(\d{1,2})\s*[hH:]\s*(\d{0,2})$", val)
    if not m:
        return val
    hour = int(m.group(1))
    minute = int(m.group(2)) if m.group(2) else 0
    return f"{hour:02d}:{minute:02d}"


def parse_sla_and_days(raw_sla: str, raw_days: list[str]) -> tuple[str, str, bool]:
    """Extrait le délai formaté, le masque hebdomadaire sur 6 jours et le mode quinzaine."""
    sla = clean_text(raw_sla)
    is_fortnight = bool(FORTNIGHT_RE.search(sla))

    mask_chars: list[str] = []
    for cell in raw_days[:6]:
        txt = clean_text(cell)
        if FORTNIGHT_RE.search(txt):
            is_fortnight = True
        mask_chars.append("1" if txt else "0")

    while len(mask_chars) < 6:
        mask_chars.append("0")

    if is_fortnight and not re.search(r"j\s*\+\s*\d+", sla, re.IGNORECASE):
        sla = "J+15"
    else:
        sla = re.sub(r"\bj\s*\+\s*", "J+", sla, flags=re.IGNORECASE)
        sla = re.sub(r"\s*jusqu['’]à\s*", " à ", sla, flags=re.IGNORECASE)

    return sla, "".join(mask_chars), is_fortnight


def parse_csv(csv_path: Path) -> dict:
    """Lit le CSV SLA Tawssil et retourne la structure PLAN attendue par l'application."""
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f))

    title = ""
    applicable = ""
    header_idx = None

    for idx, row in enumerate(rows):
        first = clean_text(row[0]) if row else ""
        if idx == 0 and first:
            title = first
            m_date = re.search(r"(\d{2})/(\d{2})/(\d{4})", first)
            if m_date:
                applicable = f"{m_date.group(3)}-{m_date.group(2)}-{m_date.group(1)}"
        if first.upper() == "VILLES":
            header_idx = idx
            break

    if header_idx is None:
        raise ValueError(f"En-tête 'VILLES' introuvable dans {csv_path}")

    villes = []
    for row in rows[header_idx + 1 :]:
        if not row or not clean_text(row[0]):
            continue
        padded = row + [""] * max(0, 11 - len(row))
        city = clean_text(padded[0]).upper()
        hub = normalize_hub(padded[1])
        city_type = clean_text(padded[2]).upper() or "VR"
        cutoff = parse_cutoff(padded[3])
        sla, days_mask, is_fortnight = parse_sla_and_days(padded[4], padded[5:11])

        entry = {
            "n": city,
            "h": hub,
            "t": city_type,
            "c": cutoff,
            "s": sla,
            "d": days_mask,
        }
        if is_fortnight:
            entry["q"] = 1
        villes.append(entry)

    return {
        "applicable": applicable,
        "title": title,
        "villes": villes,
    }


def inject_plan(html_path: Path, plan: dict) -> None:
    """Remplace le bloc PLAN dans index.html entre /*PLAN_DATA_START*/ et /*PLAN_DATA_END*/."""
    html = html_path.read_text(encoding="utf-8")
    start_marker = "/*PLAN_DATA_START*/"
    end_marker = "/*PLAN_DATA_END*/"
    if start_marker not in html or end_marker not in html:
        raise ValueError(f"Marqueurs PLAN_DATA introuvables dans {html_path}")

    json_payload = json.dumps(plan, ensure_ascii=False, separators=(",", ":"))
    pattern = re.compile(
        re.escape(start_marker) + r".*?" + re.escape(end_marker),
        flags=re.DOTALL,
    )
    replacement = f"{start_marker}\nconst PLAN = {json_payload};\n{end_marker}"
    updated = pattern.sub(lambda _: replacement, html, count=1)
    html_path.write_text(updated, encoding="utf-8")


def main() -> None:
    base_dir = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description="Met à jour index.html depuis le CSV SLA Tawssil.")
    parser.add_argument("--csv", type=Path, default=base_dir / "plan_sla_tawssil.csv")
    parser.add_argument("--html", type=Path, default=base_dir / "index.html")
    args = parser.parse_args()

    plan = parse_csv(args.csv)
    if args.html.exists():
        inject_plan(args.html, plan)
        print(f"Mis à jour {args.html} ({len(plan['villes'])} villes, plan {plan['applicable']}).")
    else:
        print(f"Parse OK ({len(plan['villes'])} villes, plan {plan['applicable']}). {args.html} absent.")


if __name__ == "__main__":
    main()
