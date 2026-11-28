"""Deploy one-address-one-vote contracts locally and reconcile receipts with Python."""
import argparse
import csv
from contextlib import closing
import gzip
import hashlib
import http.client
import json
from pathlib import Path
import statistics
import socket
import subprocess
import sys
import time

SIZES = (20, 50, 100, 250, 500, 1000)
QUORUM_BP = 2000
INITIAL_TIMESTAMP = 1700000000


class RPC:
    def __init__(self, port):
        self.conn = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
        self.request_id = 0

    def call(self, method, *params):
        self.request_id += 1
        body = json.dumps({
            "jsonrpc": "2.0", "id": self.request_id, "method": method, "params": params,
        })
        self.conn.request("POST", "/", body, {"Content-Type": "application/json"})
        response = self.conn.getresponse()
        value = json.loads(response.read())
        if response.status != 200 or "error" in value:
            raise RuntimeError(f"{method}: {value.get('error', response.status)}")
        return value["result"]

    def transact(self, sender, data, to=None):
        params = {"from": sender, "data": data, "gas": hex(30_000_000 if to is None else 150_000)}
        if to is not None:
            params["to"] = to
        tx = self.call("eth_sendTransaction", params)
        for _ in range(300):
            receipt = self.call("eth_getTransactionReceipt", tx)
            if receipt is not None:
                break
            time.sleep(0.01)
        else:
            raise RuntimeError(f"Missing receipt: {tx}")
        if receipt["status"] != "0x1" or receipt["transactionHash"] != tx:
            block = self.call("eth_getBlockByNumber", "latest", False)
            try:
                self.call("eth_call", params, "latest")
            except RuntimeError as error:
                raise RuntimeError(f"Transaction {tx} failed at {block['timestamp']}: {error}") from error
            raise RuntimeError(f"Unsuccessful receipt: {tx}, {receipt['gasUsed']} gas")
        return receipt


def calldata(cast, signature, *args, encode=False):
    method = "abi-encode" if encode else "calldata"
    return subprocess.check_output([str(cast), method, signature, *map(str, args)],
                                   text=True).strip()


def encode_members(members, basis_points):
    """ABI constructor arguments (address[],uint16) without an OS-sized CLI string."""
    if not 0 < basis_points <= 10000:
        raise ValueError('Invalid quorum basis points')
    words = [64, basis_points, len(members)]
    words.extend(int(address, 16) for address in members)
    return '0x' + ''.join(f'{value:064x}' for value in words)


def wait_rpc(port, process):
    """Each failed HTTP connection is closed before the next startup probe."""
    for _ in range(100):
        if process.poll() is not None:
            raise RuntimeError('Anvil exited before startup')
        rpc = RPC(port)
        try:
            rpc.call('eth_chainId')
            return rpc
        except (ConnectionError, OSError):
            rpc.conn.close()
            time.sleep(.05)
    raise RuntimeError('Anvil did not become ready')


def ensure_port_available(port):
    with socket.socket() as probe:
        try:
            probe.bind(('127.0.0.1', port))
        except OSError as error:
            raise RuntimeError('Local port unavailable') from error


def python_result(ballots, n):
    yes = sum(ballots)
    no = len(ballots) - yes
    quorum = 10_000 * len(ballots) >= QUORUM_BP * n
    return yes, no, int(quorum), int(quorum and yes > no), 1


def benchmark(rpc, cast, artifact, directory):
    if rpc.call("eth_chainId") != "0x7a69":
        raise RuntimeError("The benchmark requires its local Anvil chain")
    accounts = rpc.call("eth_accounts")
    if len(accounts) < max(SIZES):
        raise RuntimeError("Anvil supplied too few disposable accounts")
    bytecode = artifact["bytecode"]["object"]
    results, tx_count = [], 0
    with gzip.open(directory / "receipts.jsonl.gz", "wt", encoding="utf-8") as log:
        def record(n, scenario, operation, receipt, support=None):
            nonlocal tx_count
            tx_count += 1
            log.write(json.dumps({"n": n, "profile": scenario, "operation": operation,
                                  "support": support, "receipt": receipt}) + "\n")
            return int(receipt["gasUsed"], 16)

        for n in SIZES:
            members = accounts[:n]
            encoded = encode_members(members, QUORUM_BP)
            deploy = rpc.transact(members[0], bytecode + encoded[2:])
            address = deploy["contractAddress"]
            gas_deploy = record(n, None, "deploy", deploy)
            descriptor = (("quarter_turnout", n // 4), ("below_quorum", n // 10))
            for pid, (profile, count) in enumerate(descriptor, 1):
                before = rpc.call("eth_getBlockByNumber", "latest", False)
                now = max(int(before["timestamp"], 16), int(time.time()))
                deadline = now + 3600
                rpc.call("evm_setNextBlockTimestamp", now + 1)
                create = rpc.transact(
                    members[0], calldata(cast, "createProposal(uint64)", deadline), address)
                gas_create = record(n, profile, "create", create)
                support_data = {support: calldata(cast, "vote(uint256,bool)", pid,
                                                  str(support).lower()) for support in (True, False)}
                ballots = [i % 3 != 2 for i in range(count)]
                gas_votes = [
                    record(n, profile, "vote", rpc.transact(voter, support_data[support], address),
                           support)
                    for voter, support in zip(members, ballots)
                ]
                rpc.call("evm_setNextBlockTimestamp", deadline)
                finalize = rpc.transact(
                    members[0], calldata(cast, "finalize(uint256)", pid), address)
                gas_finalize = record(n, profile, "finalize", finalize)
                raw = rpc.call("eth_call", {
                    "to": address, "data": calldata(cast, "result(uint256)", pid)}, "latest")[2:]
                deployed_result = tuple(int(raw[i:i + 64], 16) for i in range(0, len(raw), 64))
                if deployed_result != python_result(ballots, n):
                    raise RuntimeError(f"Python and Solidity disagreed for N={n}, {profile}")
                yes, no, quorum, passed, _ = deployed_result
                results.append({
                    "n": n, "profile": profile, "proposal_id": pid, "quorum_bp": QUORUM_BP,
                    "ballots": count, "yes": yes, "no": no, "quorum": quorum, "passed": passed,
                    "python_match": True, "deploy_gas": gas_deploy, "create_gas": gas_create,
                    "vote_sum_gas": sum(gas_votes), "vote_mean_gas": statistics.mean(gas_votes),
                    "vote_min_gas": min(gas_votes), "vote_max_gas": max(gas_votes),
                    "finalize_gas": gas_finalize, "proposal_total_gas": gas_create + sum(gas_votes)
                    + gas_finalize, "deploy_tx": deploy["transactionHash"],
                    "create_tx": create["transactionHash"], "finalize_tx": finalize["transactionHash"],
                })
                print(f"N={n} {profile}: {count} ballots, Python match", flush=True)

    with (directory / "gas.csv").open("w", newline="") as summary:
        writer = csv.DictWriter(summary, fieldnames=list(results[0]))
        writer.writeheader()
        writer.writerows(results)
    return tx_count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tools", type=Path, default=Path(".tools/bin"))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--port", type=int, default=18545)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    tools = args.tools.resolve()
    artifact = json.loads(Path("chain/out/DaoVote.sol/DaoVote.json").read_text())
    # Binding tests availability without depending on firewall refusal behavior.
    ensure_port_available(args.port)
    anvil = subprocess.Popen(
        [str(tools / "anvil"), "--host", "127.0.0.1", "--port", str(args.port),
         "--accounts", str(max(SIZES)), "--hardfork", "prague", "--timestamp",
         str(INITIAL_TIMESTAMP), "--chain-id", "31337", "--silent"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0,
    )
    rpc = None
    try:
        rpc = wait_rpc(args.port, anvil)
        count = benchmark(rpc, tools / "cast", artifact, args.out)
        manifest = {
            "classification": {"inputs": "SCENARIO", "receipts": "OBSERVED (local Anvil)",
                               "summary": "DERIVED"},
            "quorum_basis_points": QUORUM_BP, "sizes": list(SIZES), "blockchain": "local Anvil",
            "hardfork": "prague", "chain_id": 31337,
            "anvil_version": subprocess.check_output([str(tools / "anvil"), "--version"],
                                                      text=True).splitlines()[0],
            "solc_version": "0.8.30", "receipt_count": count,
            "outputs_sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                               for p in sorted(args.out.iterdir())},
        }
        (args.out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    finally:
        if rpc is not None:
            rpc.conn.close()
        anvil.terminate()
        try:
            anvil.wait(timeout=5)
        except subprocess.TimeoutExpired:
            anvil.kill()
            anvil.wait()


if __name__ == "__main__":
    main()
