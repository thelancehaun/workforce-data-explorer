"""
Offline unit tests and optional live smoke checks for Workforce Data Explorer.

Run offline checks (no network or API keys required):
    .venv/bin/python -m unittest discover -s tests -v

Run including live API checks (requires .env keys + network):
    RUN_LIVE=1 .venv/bin/python -m unittest discover -s tests -v
"""

import json
import os
import unittest
from unittest.mock import patch

import pandas as pd

import mcp_server
from workforce_data import catalog, chat
from workforce_data.sources import fred, onet


class TestCatalog(unittest.TestCase):
    def test_sources_unique_and_well_formed(self):
        ids = [s["id"] for s in catalog.SOURCES]
        self.assertEqual(len(ids), len(set(ids)), "Duplicate source IDs in catalog")
        self.assertGreaterEqual(len(ids), 89)
        for src in catalog.SOURCES:
            for key in ("id", "name", "provider", "section", "description", "connector", "url"):
                self.assertIn(key, src, f"Missing {key} in {src.get('id')}")
                self.assertTrue(src[key], f"Empty {key} in {src.get('id')}")

    def test_mcp_catalog_doc_count_matches(self):
        doc = mcp_server.search_catalog.__doc__ or ""
        self.assertIn(str(len(catalog.SOURCES)), doc)


class TestFredConnector(unittest.TestCase):
    def test_get_by_topic_forwards_frequency(self):
        fake_df = pd.DataFrame({"date": pd.to_datetime(["2026-01-01"]), "value": [4.0], "series_id": ["UNRATE"]})
        with patch.object(fred, "get_series", return_value=fake_df) as mock_get:
            df, sid = fred.get_by_topic("unemployment rate", start_date="2025-01-01", end_date="2026-01-01", frequency="q")
        self.assertEqual(sid, "UNRATE")
        self.assertEqual(len(df), 1)
        mock_get.assert_called_once_with("UNRATE", start_date="2025-01-01", end_date="2026-01-01", frequency="q")


class TestStateLaborMarket(unittest.TestCase):
    def test_weekly_claims_uses_52_week_yoy_offset(self):
        monthly_dates = pd.date_range("2024-01-01", periods=24, freq="MS")
        weekly_dates = pd.date_range("2024-01-06", periods=104, freq="W-SAT")

        def fake_fred(series_id, start_date=None):
            if series_id.endswith("ICLAIMS"):
                return pd.DataFrame({"date": weekly_dates, "value": list(range(104))})
            return pd.DataFrame({"date": monthly_dates, "value": list(range(24))})

        empty_bls = pd.DataFrame(columns=["series_id", "date", "value"])
        with patch("workforce_data.sources.fred.get_series", side_effect=fake_fred), \
             patch("workforce_data.sources.bls.get_series", return_value=empty_bls):
            result = json.loads(chat.get_state_labor_market("TX"))

        # Monthly series: latest=23, 13th from end = 24 - 13 = 11 (12 months prior)
        self.assertEqual(result["unemployment_rate_pct"]["latest"], 23.0)
        self.assertEqual(result["unemployment_rate_pct"]["year_ago"], 11.0)
        # Weekly series: latest=103, 53rd from end = 104 - 53 = 51 (52 weeks prior)
        self.assertEqual(result["weekly_initial_claims"]["latest"], 103.0)
        self.assertEqual(result["weekly_initial_claims"]["year_ago"], 51.0)


class TestOnetMatching(unittest.TestCase):
    def test_match_code_exact_and_prefix_fallback(self):
        df = pd.DataFrame({
            "O*NET-SOC Code": ["15-1252.00", "15-2051.01", "15-2051.02"],
            "Element Name": ["Programming", "Data Mining", "BI"],
        })
        self.assertEqual(len(onet._match_code(df, "15-1252.00")), 1)
        self.assertEqual(len(onet._match_code(df, "15-2051.00")), 2)


@unittest.skipUnless(os.getenv("RUN_LIVE") == "1", "Set RUN_LIVE=1 to run live API smoke checks")
class TestLiveConnectors(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from dotenv import load_dotenv
        load_dotenv(".env")

    def test_live_sources(self):
        from workforce_data.sources import aei, bls, census, indeed, sec

        self.assertFalse(bls.get_popular("ces_total_nonfarm", start_year=2025).empty)
        self.assertFalse(census.get_acs(["employed"], year=2025, geography="state").empty)
        self.assertFalse(indeed.get_national_postings(start_date="2026-01-01").empty)
        self.assertFalse(aei.get_job_exposure("software").empty)
        self.assertFalse(sec.search_layoff_8k(date_range_start="2026-09-01", limit=3).empty)
        self.assertFalse(onet.search_occupations("software developer", end=3).empty)


if __name__ == "__main__":
    unittest.main()
