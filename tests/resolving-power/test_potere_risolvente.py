#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Test di regressione (libreria standard). Eseguire: python3 test_potere_risolvente.py"""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

DIR = Path(__file__).resolve().parents[2] / "tools" / "resolving-power"
sys.path.insert(0, str(DIR))

import common
import logic
import match
import check_sources

RP_JSON = Path(__file__).resolve().parents[2] / "site" / "resolving-power.json"
TABLE = json.loads(RP_JSON.read_text(encoding="utf-8"))
ENTRIES = {e["id"]: e for e in TABLE["entries"]}
import os
CATALOG = json.loads(Path(os.environ.get("CATALOG", str(Path(__file__).resolve().parents[2] / "site" / "lenses.json"))).read_text(encoding="utf-8"))


def rce(name: str, brand="Fujifilm", mount="Fujifilm X"):
    for lens in CATALOG["lenses"]:
        if lens["n"] == name and lens.get("b") == brand:
            return lens
    raise AssertionError(f"non trovo {brand} {name}")


class TestPixelPitch(unittest.TestCase):
    def test_apsc_fuji_40_2(self):
        p = common.pixel_pitch_um("apsc-fuji", 40.2)
        self.assertAlmostEqual(p, 3.02, places=2)

    def test_ff_61(self):
        p = common.pixel_pitch_um("ff", 61)
        # sqrt(36*24/61) = sqrt(14.164) ≈ 3.763
        self.assertAlmostEqual(p, 3.763, places=2)

    def test_diffraction_indicative(self):
        n = common.indicative_diffraction_f_number(3.02)
        self.assertAlmostEqual(n, 4.5, places=1)


class TestNormalizeAndMatch(unittest.TestCase):
    def test_xf23_new_vs_old_not_confused(self):
        new = rce("Fujifilm XF 23mm f/1.4 R LM WR")
        old = rce("Fujifilm XF 23mm f/1.4 R")
        e_new = ENTRIES["fuji-xf23mmf1.4-r-lm-wr"]
        e_old = ENTRIES["fuji-xf23mmf1.4-r"]
        k1, _ = match.match_one(e_new, new)
        k2, _ = match.match_one(e_old, old)
        self.assertTrue(k1)
        self.assertTrue(k2)
        kn, _ = match.match_one(e_new, old)
        ko, _ = match.match_one(e_old, new)
        self.assertEqual(kn, "")
        self.assertEqual(ko, "")

    def test_16_55_vs_ii(self):
        a = rce("Fujifilm XF 16-55mm f/2.8 R LM WR")
        b = rce("Fujifilm XF 16-55mm f/2.8 R LM WR II")
        ea = ENTRIES["fuji-xf16-55mmf2.8-r-lm-wr"]
        eb = ENTRIES["fuji-xf16-55mmf2.8-r-lm-wr-ii"]
        self.assertTrue(match.match_one(ea, a)[0])
        self.assertTrue(match.match_one(eb, b)[0])
        self.assertEqual(match.match_one(ea, b)[0], "")
        self.assertEqual(match.match_one(eb, a)[0], "")

    def test_56_three_variants(self):
        names = {
            "Fujifilm XF 56mm f/1.2 R": "fuji-xf56mmf1.2-r",
            "Fujifilm XF 56mm f/1.2 R WR": "fuji-xf56mmf1.2-r-wr",
            "Fujifilm XF 56mm f/1.2 R APD": "fuji-xf56mmf1.2-r-apd",
        }
        lenses = {n: rce(n) for n in names}
        for n, eid in names.items():
            for n2, lens in lenses.items():
                kind, _ = match.match_one(ENTRIES[eid], lens)
                if n == n2:
                    self.assertTrue(kind, msg=f"doveva combaciare {n}")
                else:
                    self.assertEqual(kind, "", msg=f"{eid} non deve prendere {n2}")

    def test_80mm_wr_alias(self):
        lens = rce("Fujifilm XF 80mm f/2.8 R LM OIS WR Macro")
        kind, reason = match.match_one(ENTRIES["fuji-xf80mmf2.8-r-lm-ois-macro"], lens)
        self.assertTrue(kind)

    def test_nisi_not_matched_as_fuji_xf(self):
        # In catalogo e' marca Fujifilm ma nome Nisi: non deve prendere una XF.
        for lens in CATALOG["lenses"]:
            if "Nisi" in lens["n"] or "Risespray" in lens["n"]:
                for eid, e in ENTRIES.items():
                    if eid.startswith("fuji-xf") or eid.startswith("fuji-gf"):
                        kind, _ = match.match_one(e, lens)
                        self.assertEqual(kind, "", msg=f"{lens['n']} abbinato a {eid}")

    def test_nikon_not_the_ii(self):
        e = ENTRIES["nikon-z-24-70-28-s"]
        original = rce("Nikon Z 24-70mm f/2.8 S", brand="Nikon", mount="Nikon Z")
        self.assertTrue(match.match_one(e, original)[0])
        two = rce("Nikon Z 24-70mm f/2.8 S II", brand="Nikon", mount="Nikon Z")
        self.assertEqual(match.match_one(e, two)[0], "")


class TestLogic(unittest.TestCase):
    def test_xf23_new_adatto_40mp(self):
        e = ENTRIES["fuji-xf23mmf1.4-r-lm-wr"]
        r = logic.evaluate(e, "apsc-fuji", 40.2)
        self.assertEqual(r["level"], "adatto")
        self.assertIn("elenco ufficiale", r["explanation"])

    def test_xf23_old_not_non_adatto(self):
        e = ENTRIES["fuji-xf23mmf1.4-r"]
        r = logic.evaluate(e, "apsc-fuji", 40.2)
        self.assertEqual(r["level"], "non_in_elenco_ufficiale")
        self.assertNotEqual(r["level"], "non_adatto")
        self.assertIn("non equivale a «non adatto»", r["explanation"])

    def test_xf23_new_a_fortiori_26mp(self):
        e = ENTRIES["fuji-xf23mmf1.4-r-lm-wr"]
        r = logic.evaluate(e, "apsc-fuji", 26)
        self.assertEqual(r["level"], "adatto")
        self.assertIn("fortiori", r["explanation"])

    def test_xf23_new_not_extended_to_60mp(self):
        e = ENTRIES["fuji-xf23mmf1.4-r-lm-wr"]
        r = logic.evaluate(e, "apsc-fuji", 60)
        self.assertEqual(r["level"], "dato_non_disponibile")
        self.assertIn("oltre 45 MP", r["explanation"])

    def test_gf_102_adatto(self):
        e = ENTRIES["fuji-gf32-64mmf4-r-lm-wr"]
        r = logic.evaluate(e, "gfx", 102)
        self.assertEqual(r["level"], "adatto")

    def test_gf_not_extended_beyond_102(self):
        e = ENTRIES["fuji-gf32-64mmf4-r-lm-wr"]
        r = logic.evaluate(e, "gfx", 200)
        self.assertEqual(r["level"], "dato_non_disponibile")

    def test_gf_claim_not_applied_to_apsc(self):
        e = ENTRIES["fuji-gf32-64mmf4-r-lm-wr"]
        r = logic.evaluate(e, "apsc-fuji", 40.2)
        self.assertEqual(r["level"], "dato_non_disponibile")

    def test_hasselblad_100_not_102(self):
        e = ENTRIES["hb-xcd-55v"]
        r = logic.evaluate(e, "gfx", 100)
        self.assertEqual(r["level"], "adatto")
        r2 = logic.evaluate(e, "gfx", 102)
        self.assertEqual(r2["level"], "dato_non_disponibile")

    def test_missing_entry(self):
        r = logic.evaluate(None, "apsc-fuji", 40.2)
        self.assertEqual(r["level"], "dato_non_disponibile")

    def test_no_mp(self):
        r = logic.evaluate(ENTRIES["fuji-xf23mmf1.4-r-lm-wr"], "apsc-fuji", None)
        self.assertEqual(r["level"], "dato_non_disponibile")

    def test_pmix_reading_rule(self):
        fake = {
            "id": "fake",
            "canonical_name": "Fake",
            "aliases": [],
            "claims": [{
                "type": "dxomark_pmix",
                "value": 28,
                "tested_body": {"name": "Corpo X", "format_id": "apsc-fuji", "megapixels": 40},
                "source_ids": ["dxo-protocol"],
                "consulted": "2026-11-13",
            }],
        }
        r = logic.evaluate(fake, "apsc-fuji", 40)
        # 28/40 = 0.70 → al_limite
        self.assertEqual(r["level"], "al_limite")
        self.assertEqual(r["reading_rule"]["declared_as"], "reading_rule_not_a_measurement")
        # corpo diverso: non si trasferisce
        r2 = logic.evaluate(fake, "ff", 40)
        self.assertEqual(r2["level"], "dato_non_disponibile")

    def test_no_non_adatto_in_v1_table(self):
        # Nessuna voce v1 deve produrre «non adatto» sui formati previsti.
        for e in TABLE["entries"]:
            for fmt, mp in (("apsc-fuji", 40.2), ("gfx", 102), ("ff", 45.7)):
                r = logic.evaluate(e, fmt, mp)
                self.assertNotEqual(r["level"], "non_adatto", msg=f"{e['id']} {fmt} {mp}")


class TestFujiParser(unittest.TestCase):
    def test_fixture(self):
        html = (DIR / "fixtures" / "xh2-40mp-list-snippet.html").read_text(encoding="utf-8")
        names, _ = check_sources.parse_fuji_40mp_list(html)
        self.assertIsNotNone(names)
        self.assertEqual(len(names), 22)
        self.assertIn("XF23mmF1.4 R LM WR", names)
        self.assertNotIn("XF23mmF1.4 R", names)
        self.assertIn("XF16-55mmF2.8 R LM WR", names)
        self.assertNotIn("XF16-55mmF2.8 R LM WR II", names)

    def test_structure_change(self):
        names, msg = check_sources.parse_fuji_40mp_list("<html><body>nessun elenco</body></html>")
        self.assertIsNone(names)
        self.assertIn("struttura", msg.lower())




class TestApplySafe(unittest.TestCase):
    def test_flip_and_add_do_not_touch_disk(self):
        import copy
        table = json.loads(RP_JSON.read_text(encoding="utf-8"))
        t2, acts = check_sources.apply_safe_updates(copy.deepcopy(table), [{
            "kind": "fuji_40mp_list_now_listed",
            "safe_to_apply": True,
            "official_name": "XF23mmF2.8 R WR",
        }], "2026-11-13")
        self.assertEqual(acts[0]["action"], "flipped_to_listed")
        e = next(x for x in t2["entries"] if x["id"] == "fuji-xf23mmf2.8-r-wr")
        self.assertEqual(e["claims"][0]["value"], "listed")
        t3, acts = check_sources.apply_safe_updates(copy.deepcopy(table), [{
            "kind": "fuji_40mp_list_new",
            "safe_to_apply": True,
            "official_name": "XF500mmF5.6 R LM OIS WR",
        }], "2026-11-13")
        self.assertEqual(acts[0]["action"], "added")
        # una rimozione non e' safe: nessuna azione
        t4, acts = check_sources.apply_safe_updates(copy.deepcopy(table), [{
            "kind": "fuji_40mp_list_removed",
            "safe_to_apply": False,
            "official_name": "XF8mmF3.5 R WR",
        }], "2026-11-13")
        self.assertEqual(acts, [])
        # il file su disco resta 1.0.0
        on_disk = json.loads(RP_JSON.read_text(encoding="utf-8"))
        self.assertEqual(on_disk["version"], "1.0.0")


if __name__ == "__main__":
    unittest.main(verbosity=2)
