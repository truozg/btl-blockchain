"""Backend helpers connecting the Streamlit UI to real dao_abm models and local Anvil."""
from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import json
from pathlib import Path
import socket
import subprocess
import sys
from typing import Any

import numpy as np
import pandas as pd
from scipy.special import expit

from dao_abm.artifacts import verify_run
from dao_abm.experiment import activity_weights, load_proposals, seed_for
from dao_abm.model import Participation, quorum_count, simulate_path
from scripts.anvil_benchmark import calldata, encode_members, wait_rpc
from scripts.replay_abm import make_ballots

ROOT_DIR = Path(__file__).resolve().parents[1]
DEFAULT_PACKAGE = ROOT_DIR / "deliverables" / "research"
DEFAULT_TOOLS = ROOT_DIR / ".tools" / "bin"
DEFAULT_ARTIFACT = ROOT_DIR / "chain" / "out" / "DaoVote.sol" / "DaoVote.json"


def _find_free_port(preferred: int = 18547) -> int:
    for candidate in range(preferred, preferred + 50):
        with socket.socket() as probe:
            if probe.connect_ex(("127.0.0.1", candidate)) != 0:
                return candidate
    raise RuntimeError("No free local TCP port found in range")


def load_research_package(package_dir: Path = DEFAULT_PACKAGE, verify_checksums: bool = False) -> dict[str, Any]:
    """Load locked research artifacts (manifest, CSVs, replay evidence)."""
    run_dir = package_dir / "run"
    processed_dir = package_dir / "processed"
    if verify_checksums:
        manifest = verify_run(run_dir)
        for name, expected_sha in manifest["processed_sha256"].items():
            actual_sha = hashlib.sha256((processed_dir / name).read_bytes()).hexdigest()
            if actual_sha != expected_sha:
                raise ValueError(f"Processed checksum mismatch: {name}")
    else:
        manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))

    scenarios = pd.read_csv(run_dir / "scenarios.csv")
    metrics = pd.read_csv(package_dir / "evaluation" / "metrics.csv")
    gas = pd.read_csv(package_dir / "anvil-current" / "gas.csv")

    replay_dir = package_dir / "replay"
    replay_comparison = json.loads((replay_dir / "comparison.json").read_text(encoding="utf-8"))
    replay_ballots = json.loads((replay_dir / "ballots.json").read_text(encoding="utf-8"))
    replay_receipts = json.loads((replay_dir / "receipts.json").read_text(encoding="utf-8"))

    audit_path = package_dir / "audit" / "quality.json"
    quality = json.loads(audit_path.read_text(encoding="utf-8")) if audit_path.exists() else {}

    return {
        "package_dir": package_dir,
        "manifest": manifest,
        "scenarios": scenarios,
        "metrics": metrics,
        "gas": gas,
        "replay_comparison": replay_comparison,
        "replay_ballots": replay_ballots,
        "replay_receipts": replay_receipts,
        "quality": quality,
    }


@dataclass
class ABMSimulationSession:
    """Holds live state for an interactive step-by-step Mesa Participation run."""

    design_id: str
    model_name: str
    n: int
    quorum_bp: int
    seed: int
    window: int
    bins: int
    sampling: str
    coefficients: list[float]
    activity: np.ndarray
    initial_probs: np.ndarray
    model: Participation
    history: list[dict[str, Any]] = field(default_factory=list)

    @property
    def current_step(self) -> int:
        return len(self.history)

    @property
    def is_finished(self) -> bool:
        return self.current_step >= self.bins

    @property
    def required_quorum(self) -> int:
        return quorum_count(self.n, self.quorum_bp)

    @property
    def total_votes(self) -> int:
        return int(np.count_nonzero(self.model.vote_bins >= 0))

    @property
    def quorum_reached(self) -> bool:
        return self.total_votes >= self.required_quorum

    def step_once(self) -> dict[str, Any] | None:
        """Advance the Mesa Participation model by one discrete bin."""
        if self.is_finished:
            return None
        step_idx = self.current_step
        before = self.total_votes
        self.model.step()
        after = self.model.cumulative[-1]
        record = {
            "bin": step_idx + 1,
            "prior_f": before / self.n,
            "new_votes": int(after - before),
            "cumulative_votes": int(after),
            "cumulative_rate": float(after / self.n),
        }
        self.history.append(record)
        return record

    def run_all(self) -> list[dict[str, Any]]:
        """Advance all remaining bins to completion."""
        while not self.is_finished:
            self.step_once()
        return self.history

    def agents_dataframe(self) -> pd.DataFrame:
        """Return per-agent state table for visualization."""
        vote_bins = self.model.vote_bins
        voted = vote_bins >= 0
        return pd.DataFrame(
            {
                "agent_id": np.arange(self.n),
                "activity": np.round(self.activity, 4),
                "first_bin_prob": np.round(self.initial_probs, 4),
                "voted": voted,
                "vote_bin": np.where(voted, vote_bins + 1, None),
                "support_scenario": [idx % 3 != 2 for idx in range(self.n)],
            }
        )


def create_abm_session(
    manifest: dict[str, Any],
    processed_dir: Path,
    design_id: str,
    model_name: str,
    n: int,
    quorum_bp: int,
    seed: int | None = None,
) -> ABMSimulationSession:
    """Create a real Participation ABM session from locked coefficients and train pool."""
    if n < 1:
        raise ValueError("DAO size n must be positive")
    selected = manifest["selections"][design_id]
    window = int(selected["window"])
    bins = int(selected["bins"])
    sampling = str(selected["sampling"])
    coef = list(selected["coefficients"][model_name])
    root_seed = int(manifest["config"]["seed"]) if seed is None else int(seed)

    train_ids = set(selected["split_ids"]["train"])
    train = [p for p in load_proposals(processed_dir, window, bins) if p.identifier in train_ids]
    if not train:
        raise ValueError(f"No training proposals found for design {design_id}")

    pool = np.concatenate([p.activity for p in train])
    weights = activity_weights(train, sampling)
    traits_seed = seed_for(root_seed, 30, window, 0)
    votes_seed = seed_for(root_seed, 31, window, 0)
    activity = np.random.default_rng(traits_seed).choice(pool, size=n, p=weights)
    initial_probs = expit(coef[0] + coef[bins] * activity)
    model = Participation(activity, coef, bins, votes_seed)

    return ABMSimulationSession(
        design_id=design_id,
        model_name=model_name,
        n=n,
        quorum_bp=quorum_bp,
        seed=root_seed,
        window=window,
        bins=bins,
        sampling=sampling,
        coefficients=coef,
        activity=activity,
        initial_probs=initial_probs,
        model=model,
    )


def run_monte_carlo_mini(
    manifest: dict[str, Any],
    processed_dir: Path,
    design_id: str,
    model_name: str,
    n: int,
    quorum_bp: int,
    num_seeds: int = 100,
    base_seed: int | None = None,
) -> dict[str, Any]:
    """Run a bounded multi-seed Monte Carlo batch using simulate_path."""
    if n < 1 or not 1 <= num_seeds <= 500:
        raise ValueError("n must be >= 1 and num_seeds must be in [1, 500]")
    selected = manifest["selections"][design_id]
    window = int(selected["window"])
    bins = int(selected["bins"])
    sampling = str(selected["sampling"])
    coef = list(selected["coefficients"][model_name])
    root_seed = int(manifest["config"]["seed"]) if base_seed is None else int(base_seed)

    train_ids = set(selected["split_ids"]["train"])
    train = [p for p in load_proposals(processed_dir, window, bins) if p.identifier in train_ids]
    if not train:
        raise ValueError(f"No training proposals found for design {design_id}")

    pool = np.concatenate([p.activity for p in train])
    weights = activity_weights(train, sampling)
    req_quorum = quorum_count(n, quorum_bp)

    rows = []
    for rep in range(num_seeds):
        traits_seed = seed_for(root_seed, 30, window, rep)
        votes_seed = seed_for(root_seed, 31, window, rep)
        activity = np.random.default_rng(traits_seed).choice(pool, size=n, p=weights)
        path = simulate_path(activity, coef, bins, votes_seed)
        final_votes = int(path[-1])
        reached_bins = np.where(path >= req_quorum)[0]
        reached_bin = int(reached_bins[0] + 1) if len(reached_bins) > 0 else None
        rows.append(
            {
                "replicate": rep,
                "traits_seed": traits_seed,
                "votes_seed": votes_seed,
                "final_votes": final_votes,
                "final_rate": final_votes / n,
                "quorum_reached": final_votes >= req_quorum,
                "reached_bin": reached_bin,
            }
        )

    df = pd.DataFrame(rows)
    rates = df["final_rate"].to_numpy()
    summary = {
        "design_id": design_id,
        "model": model_name,
        "n": n,
        "quorum_bp": quorum_bp,
        "required_quorum": req_quorum,
        "num_seeds": num_seeds,
        "base_seed": root_seed,
        "mean_rate": float(np.mean(rates)),
        "sd_rate": float(np.std(rates, ddof=1)) if num_seeds > 1 else 0.0,
        "quorum_prob": float(df["quorum_reached"].mean()),
        "p025": float(np.quantile(rates, 0.025)),
        "p975": float(np.quantile(rates, 0.975)),
    }
    return {"summary": summary, "replicates": df}


def interpret_abm_run(session: ABMSimulationSession, baseline_turnout: float | None = None) -> list[str]:
    """Generate deterministic Vietnamese interpretation bullets from a single ABM run."""
    rate_pct = session.total_votes / session.n * 100
    quorum_pct = session.quorum_bp / 100
    bullets = [
        f"Sau **{session.current_step}/{session.bins} kỳ**, có **{session.total_votes}/{session.n}** tác nhân tham gia (**{rate_pct:.1f}%**).",
    ]
    if session.quorum_reached:
        surplus = session.total_votes - session.required_quorum
        bullets.append(
            f"Đã **đạt ngưỡng {quorum_pct:.0f}%** (cần tối thiểu {session.required_quorum} phiếu, dư **{surplus}** phiếu)."
        )
    else:
        gap = session.required_quorum - session.total_votes
        bullets.append(
            f"**Chưa đạt ngưỡng {quorum_pct:.0f}%** (cần {session.required_quorum} phiếu, còn thiếu **{gap}** phiếu)."
        )
    if baseline_turnout is not None:
        diff_pp = rate_pct - baseline_turnout * 100
        direction = "cao hơn" if diff_pp >= 0 else "thấp hơn"
        bullets.append(
            f"So với tỷ lệ tham gia trung bình tập train ({baseline_turnout * 100:.2f}%), lượt chạy đơn lẻ này {direction} **{abs(diff_pp):.2f} điểm phần trăm**."
        )
    if session.model_name == "M1" and len(session.coefficients) == session.bins + 2 and session.history:
        prior_w = session.coefficients[-1]
        last_prior = session.history[-1]["prior_f"]
        bullets.append(
            f"Mô hình **M1** dùng hệ số tương tác kỳ trước `{prior_w:.3f}`; tại kỳ cuối, tỷ lệ trước kỳ là **{last_prior * 100:.1f}%**."
        )
    return bullets


def interpret_monte_carlo_mini(summary: dict[str, Any]) -> list[str]:
    """Generate deterministic Vietnamese interpretation bullets from a multi-seed batch."""
    mean_pct = summary["mean_rate"] * 100
    sd_pp = summary["sd_rate"] * 100
    q_pct = summary["quorum_bp"] / 100
    prob_pct = summary["quorum_prob"] * 100
    return [
        f"Qua **{summary['num_seeds']} quỹ đạo** tại **N = {summary['n']}** ({summary['model']}, `{summary['design_id']}`), tỷ lệ tham gia trung bình là **{mean_pct:.2f}%** với độ lệch chuẩn **{sd_pp:.2f} điểm phần trăm**.",
        f"Khoảng phân vị 2,5%–97,5% nằm từ **{summary['p025'] * 100:.1f}%** đến **{summary['p975'] * 100:.1f}%**.",
        f"Xác suất thực nghiệm đạt ngưỡng **{q_pct:.0f}%** (>= {summary['required_quorum']} phiếu) là **{prob_pct:.1f}%** — đây là kết quả có điều kiện trên luật và hệ số đã khớp.",
    ]


def format_receipt_rows(receipts: list[dict[str, Any]]) -> pd.DataFrame:
    """Normalize Anvil receipt records into a displayable DataFrame."""
    rows = []
    for idx, item in enumerate(receipts, start=1):
        rcpt = item["receipt"]
        rows.append(
            {
                "tx_index": idx,
                "operation": item.get("operation", ""),
                "from_address": rcpt.get("from", ""),
                "to_address": rcpt.get("to") or rcpt.get("contractAddress", ""),
                "tx_hash": rcpt.get("transactionHash", ""),
                "block_number": int(rcpt["blockNumber"], 16) if isinstance(rcpt.get("blockNumber"), str) else rcpt.get("blockNumber", 0),
                "gas_used": int(rcpt["gasUsed"], 16) if isinstance(rcpt.get("gasUsed"), str) else rcpt.get("gasUsed", 0),
                "status": "Success (0x1)" if rcpt.get("status") == "0x1" else str(rcpt.get("status", "")),
                "note": item.get("note", ""),
            }
        )
    return pd.DataFrame(rows)


class AnvilSession:
    """Interactive controller for a local Anvil node running DaoVote.sol."""

    def __init__(
        self,
        tools_dir: Path = DEFAULT_TOOLS,
        artifact_path: Path = DEFAULT_ARTIFACT,
    ) -> None:
        self.tools_dir = tools_dir
        self.artifact_path = artifact_path
        self.suffix = ".exe" if sys.platform == "win32" else ""
        self.process: subprocess.Popen[bytes] | None = None
        self.rpc: Any = None
        self.port: int | None = None
        self.accounts: list[str] = []
        self.contract_address: str | None = None
        self.quorum_bp: int | None = None
        self.proposal_id: int | None = None
        self.proposal_start: int | None = None
        self.proposal_deadline: int | None = None
        self.finalized: bool = False
        self.voted_indices: dict[int, bool] = {}
        self.receipts: list[dict[str, Any]] = []
        self.comparison: dict[str, Any] | None = None

    @property
    def is_running(self) -> bool:
        return self.process is not None and self.process.poll() is None and self.rpc is not None

    @property
    def cast_bin(self) -> Path:
        return self.tools_dir / f"cast{self.suffix}"

    @property
    def anvil_bin(self) -> Path:
        return self.tools_dir / f"anvil{self.suffix}"

    def start(self, n_accounts: int = 20, preferred_port: int = 18547) -> dict[str, Any]:
        """Start a fresh local Anvil chain with n_accounts disposable wallets."""
        self.stop()
        port = _find_free_port(preferred_port)
        flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
        self.process = subprocess.Popen(
            [
                str(self.anvil_bin),
                "--host",
                "127.0.0.1",
                "--port",
                str(port),
                "--accounts",
                str(n_accounts),
                "--hardfork",
                "prague",
                "--chain-id",
                "31337",
                "--silent",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=flags,
        )
        try:
            self.rpc = wait_rpc(port, self.process)
            chain_id = self.rpc.call("eth_chainId")
            if chain_id != "0x7a69":
                raise RuntimeError(f"Expected Anvil chainId 0x7a69, got {chain_id}")
            self.port = port
            self.accounts = self.rpc.call("eth_accounts")[:n_accounts]
            return {"port": port, "chain_id": 31337, "accounts_count": len(self.accounts)}
        except Exception:
            self.stop()
            raise

    def stop(self) -> None:
        """Stop Anvil and reset contract/proposal session state."""
        if self.rpc is not None:
            try:
                self.rpc.conn.close()
            except OSError:
                pass
            self.rpc = None
        if self.process is not None:
            self.process.terminate()
            try:
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait()
            self.process = None
        self.port = None
        self.accounts = []
        self.contract_address = None
        self.quorum_bp = None
        self.proposal_id = None
        self.proposal_start = None
        self.proposal_deadline = None
        self.finalized = False
        self.voted_indices = {}
        self.receipts = []
        self.comparison = None

    def _transact(self, operation: str, sender: str, data: str, to: str | None = None, note: str = "") -> dict[str, Any]:
        if not self.is_running:
            raise RuntimeError("Anvil node is not running")
        receipt = self.rpc.transact(sender, data, to)
        self.receipts.append({"operation": operation, "receipt": receipt, "note": note})
        return receipt

    def deploy(self, quorum_bp: int = 2000) -> str:
        """Deploy DaoVote.sol with current Anvil accounts and quorum_bp."""
        if not self.is_running:
            raise RuntimeError("Anvil node is not running")
        artifact = json.loads(self.artifact_path.read_text(encoding="utf-8"))
        encoded = encode_members(self.accounts, quorum_bp)
        receipt = self._transact(
            "deploy",
            self.accounts[0],
            artifact["bytecode"]["object"] + encoded[2:],
            note=f"N={len(self.accounts)}, quorum_bp={quorum_bp}",
        )
        self.contract_address = receipt["contractAddress"]
        self.quorum_bp = quorum_bp
        self.proposal_id = None
        self.finalized = False
        self.voted_indices = {}
        self.comparison = None
        return self.contract_address

    def create_proposal(self, duration_seconds: int = 1200) -> int:
        """Create a new DaoVote proposal on the deployed contract."""
        if not self.contract_address:
            raise RuntimeError("Deploy DaoVote contract first")
        latest = self.rpc.call("eth_getBlockByNumber", "latest", False)
        start = int(latest["timestamp"], 16) + 10
        deadline = start + duration_seconds
        self._transact(
            "create",
            self.accounts[0],
            calldata(self.cast_bin, "createProposal(uint64)", deadline),
            to=self.contract_address,
            note=f"deadline={deadline}",
        )
        raw_count = self.rpc.call(
            "eth_call",
            {"to": self.contract_address, "data": calldata(self.cast_bin, "proposalCount()")},
            "latest",
        )
        self.proposal_id = int(raw_count, 16)
        self.proposal_start = start
        self.proposal_deadline = deadline
        self.finalized = False
        self.voted_indices = {}
        self.comparison = None
        return self.proposal_id

    def cast_vote(
        self,
        voter_index: int,
        support: bool,
        timestamp: int | None = None,
        note: str = "",
    ) -> dict[str, Any]:
        """Cast a single vote transaction from accounts[voter_index]."""
        if self.proposal_id is None or not self.contract_address:
            raise RuntimeError("Create a proposal first")
        if voter_index in self.voted_indices:
            raise ValueError(f"Member #{voter_index} already voted on proposal #{self.proposal_id}")
        if timestamp is not None:
            self.rpc.call("evm_setNextBlockTimestamp", timestamp)
        sender = self.accounts[voter_index]
        receipt = self._transact(
            "vote",
            sender,
            calldata(self.cast_bin, "vote(uint256,bool)", self.proposal_id, str(support).lower()),
            to=self.contract_address,
            note=note or f"voter=#{voter_index}, support={'YES' if support else 'NO'}",
        )
        self.voted_indices[voter_index] = support
        return receipt

    def replay_abm_ballots(self, vote_bins: np.ndarray, bins: int) -> list[dict[str, Any]]:
        """Replay ABM vote_bins onto the active Anvil proposal in chronological order."""
        if self.proposal_id is None or self.proposal_start is None or self.proposal_deadline is None:
            raise RuntimeError("Create a proposal first")
        ballots = make_ballots(vote_bins, bins, self.proposal_start, self.proposal_deadline)
        for row in ballots:
            idx = int(row["voter_index"])
            if idx in self.voted_indices:
                continue
            support = bool(row["support_scenario"])
            self.cast_vote(
                voter_index=idx,
                support=support,
                timestamp=int(row["timestamp"]),
                note=f"ABM bin={row['vote_bin'] + 1}, voter=#{idx}, {'YES' if support else 'NO'}",
            )
        return ballots

    def fetch_result(self) -> dict[str, Any]:
        """Read current DaoVote.result(proposal_id) from Anvil."""
        if self.proposal_id is None or not self.contract_address:
            raise RuntimeError("No active proposal")
        raw = self.rpc.call(
            "eth_call",
            {
                "to": self.contract_address,
                "data": calldata(self.cast_bin, "result(uint256)", self.proposal_id),
            },
            "latest",
        )[2:]
        values = [int(raw[i : i + 64], 16) for i in range(0, len(raw), 64)]
        return {
            "yes": values[0],
            "no": values[1],
            "quorum": bool(values[2]),
            "passed": bool(values[3]),
            "finalized": bool(values[4]),
            "raw_tuple": values,
        }

    def finalize_and_verify(self) -> dict[str, Any]:
        """Advance time past deadline, finalize on-chain, and reconcile with Python."""
        if self.proposal_id is None or self.proposal_deadline is None or not self.contract_address:
            raise RuntimeError("No active proposal")
        self.rpc.call("evm_setNextBlockTimestamp", self.proposal_deadline)
        self._transact(
            "finalize",
            self.accounts[0],
            calldata(self.cast_bin, "finalize(uint256)", self.proposal_id),
            to=self.contract_address,
            note=f"proposal=#{self.proposal_id}",
        )
        self.finalized = True
        solidity_res = self.fetch_result()

        yes_py = sum(1 for sup in self.voted_indices.values() if sup)
        no_py = len(self.voted_indices) - yes_py
        req_quorum = quorum_count(len(self.accounts), self.quorum_bp or 2000)
        quorum_py = len(self.voted_indices) >= req_quorum
        passed_py = quorum_py and yes_py > no_py
        python_tuple = [yes_py, no_py, int(quorum_py), int(passed_py), 1]

        self.comparison = {
            "n": len(self.accounts),
            "quorum_bp": self.quorum_bp,
            "required_quorum": req_quorum,
            "vote_count": len(self.voted_indices),
            "python_result": python_tuple,
            "solidity_result": solidity_res["raw_tuple"],
            "match": python_tuple == solidity_res["raw_tuple"],
        }
        return self.comparison
