"""Tests for the Streamlit app backend helpers (ABM session and Anvil integration)."""
from pathlib import Path
import unittest

from app.backend import (
    DEFAULT_PACKAGE,
    DEFAULT_TOOLS,
    AnvilSession,
    create_abm_session,
    format_receipt_rows,
    interpret_abm_run,
    interpret_monte_carlo_mini,
    load_research_package,
    run_monte_carlo_mini,
)


class AppBackendTests(unittest.TestCase):
    def test_load_research_package_and_step_abm(self):
        data = load_research_package(DEFAULT_PACKAGE)
        manifest = data["manifest"]
        primary = manifest["primary_design"]
        session = create_abm_session(
            manifest=manifest,
            processed_dir=DEFAULT_PACKAGE / "processed",
            design_id=primary,
            model_name="M1",
            n=20,
            quorum_bp=2000,
        )
        self.assertEqual(session.current_step, 0)
        first = session.step_once()
        self.assertIsNotNone(first)
        self.assertEqual(first["bin"], 1)
        session.run_all()
        self.assertTrue(session.is_finished)
        self.assertEqual(session.current_step, session.bins)
        agents_df = session.agents_dataframe()
        self.assertEqual(len(agents_df), 20)
        notes = interpret_abm_run(session, baseline_turnout=0.238)
        self.assertGreaterEqual(len(notes), 3)

    def test_monte_carlo_mini_and_interpretation(self):
        data = load_research_package(DEFAULT_PACKAGE)
        manifest = data["manifest"]
        result = run_monte_carlo_mini(
            manifest=manifest,
            processed_dir=DEFAULT_PACKAGE / "processed",
            design_id=manifest["primary_design"],
            model_name="M1",
            n=20,
            quorum_bp=2000,
            num_seeds=10,
        )
        self.assertEqual(len(result["replicates"]), 10)
        self.assertIn("mean_rate", result["summary"])
        notes = interpret_monte_carlo_mini(result["summary"])
        self.assertEqual(len(notes), 3)

    def test_format_saved_replay_receipts(self):
        data = load_research_package(DEFAULT_PACKAGE)
        df = format_receipt_rows(data["replay_receipts"])
        self.assertFalse(df.empty)
        self.assertIn("tx_hash", df.columns)
        self.assertIn("gas_used", df.columns)

    @unittest.skipUnless((DEFAULT_TOOLS / "anvil.exe").exists(), "Local Anvil binary not present")
    def test_anvil_session_replay_and_reconcile(self):
        data = load_research_package(DEFAULT_PACKAGE)
        manifest = data["manifest"]
        abm = create_abm_session(
            manifest=manifest,
            processed_dir=DEFAULT_PACKAGE / "processed",
            design_id=manifest["primary_design"],
            model_name="M1",
            n=20,
            quorum_bp=2000,
        )
        abm.run_all()

        anvil = AnvilSession()
        try:
            info = anvil.start(n_accounts=20, preferred_port=18647)
            self.assertEqual(info["chain_id"], 31337)
            address = anvil.deploy(quorum_bp=2000)
            self.assertTrue(address.startswith("0x"))
            pid = anvil.create_proposal(duration_seconds=1200)
            self.assertEqual(pid, 1)
            ballots = anvil.replay_abm_ballots(abm.model.vote_bins, abm.bins)
            self.assertEqual(len(ballots), abm.total_votes)
            cmp_res = anvil.finalize_and_verify()
            self.assertTrue(cmp_res["match"])
            self.assertEqual(cmp_res["python_result"], cmp_res["solidity_result"])
        finally:
            anvil.stop()


if __name__ == "__main__":
    unittest.main()
