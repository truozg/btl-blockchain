"""Replay a small locked ABM scenario on a disposable local Anvil chain."""
import argparse
import hashlib
import json
from pathlib import Path
import socket
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
from dao_abm.artifacts import verify_run
from dao_abm.experiment import load_proposals, seed_for, activity_weights
from dao_abm.model import Participation, quorum_count
from scripts.anvil_benchmark import calldata, wait_rpc, encode_members


def make_ballots(vote_bins, bins, start, deadline):
    if bins < 1 or deadline - start <= bins + len(vote_bins):
        raise ValueError('Not enough timestamp space before deadline')
    rows = []
    previous = start
    for index, step in sorted(enumerate(vote_bins), key=lambda pair: (pair[1], pair[0])):
        if step < 0:
            continue
        if step >= bins:
            raise ValueError('Vote bin exceeds proposal duration')
        timestamp = max(previous + 1, start + (2 * int(step) + 1) * (deadline - start) // (2 * bins))
        if timestamp >= deadline:
            raise ValueError('Mapped vote would miss deadline')
        rows.append({'voter_index': index, 'vote_bin': int(step), 'timestamp': timestamp,
                     'support_scenario': index % 3 != 2})
        previous = timestamp
    return rows


def replay(run, processed, tools, out, n=20, seed=None, port=18546):
    manifest = verify_run(run)
    for name, expected in manifest['processed_sha256'].items():
        if hashlib.sha256((processed / name).read_bytes()).hexdigest() != expected:
            raise ValueError(f'Processed data checksum mismatch: {name}')
    selected = manifest['selections'][manifest['primary_design']]
    root_seed = manifest['config']['seed'] if seed is None else seed
    train_ids = set(selected['split_ids']['train'])
    train = [p for p in load_proposals(processed, selected['window'], selected['bins']) if p.identifier in train_ids]
    pool = np.concatenate([p.activity for p in train])
    traits_seed = seed_for(root_seed, 30, selected['window'], 0)
    votes_seed = seed_for(root_seed, 31, selected['window'], 0)
    activity = np.random.default_rng(traits_seed).choice(pool, size=n, p=activity_weights(train, selected['sampling']))
    model_name = selected['selected']
    model = Participation(activity, selected['coefficients'][model_name], selected['bins'], votes_seed)
    path = model.run()
    with socket.socket() as probe:
        if probe.connect_ex(('127.0.0.1', port)) == 0:
            raise RuntimeError('Local port already in use')
    suffix = '.exe' if sys.platform == 'win32' else ''
    flags = subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0
    process = subprocess.Popen([str(tools / ('anvil' + suffix)), '--host', '127.0.0.1',
                                '--port', str(port), '--accounts', str(n), '--hardfork', 'prague',
                                '--chain-id', '31337', '--silent'], stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL, creationflags=flags)
    rpc = None
    try:
        rpc = wait_rpc(port, process)
        if rpc.call('eth_chainId') != '0x7a69':
            raise RuntimeError('Expected local Anvil chain')
        members = rpc.call('eth_accounts')[:n]
        artifact = json.loads(Path('chain/out/DaoVote.sol/DaoVote.json').read_text())
        cast = tools / ('cast' + suffix)
        bp = manifest['config']['quorum_basis_points'][0]
        encoded = encode_members(members, bp)
        receipts = []
        def transact(operation, sender, data, to=None):
            receipt = rpc.transact(sender, data, to)
            receipts.append({'operation': operation, 'receipt': receipt})
            return receipt
        deployed = transact('deploy', members[0], artifact['bytecode']['object'] + encoded[2:])
        address = deployed['contractAddress']
        start = int(rpc.call('eth_getBlockByNumber', 'latest', False)['timestamp'], 16) + 10
        deadline = start + 1200
        transact('create', members[0], calldata(cast, 'createProposal(uint64)', deadline), address)
        ballots = make_ballots(model.vote_bins, selected['bins'], start, deadline)
        for row in ballots:
            rpc.call('evm_setNextBlockTimestamp', row['timestamp'])
            row['address'] = members[row['voter_index']]
            receipt = transact('vote', row['address'], calldata(cast, 'vote(uint256,bool)', 1,
                               str(row['support_scenario']).lower()), address)
            row['transaction_hash'] = receipt['transactionHash']
        rpc.call('evm_setNextBlockTimestamp', deadline)
        transact('finalize', members[0], calldata(cast, 'finalize(uint256)', 1), address)
        raw = rpc.call('eth_call', {'to': address, 'data': calldata(cast, 'result(uint256)', 1)}, 'latest')[2:]
        actual = [int(raw[i:i + 64], 16) for i in range(0, len(raw), 64)]
        yes = sum(r['support_scenario'] for r in ballots)
        quorum = len(ballots) >= quorum_count(n, bp)
        expected = [yes, len(ballots) - yes, int(quorum), int(quorum and yes > len(ballots) - yes), 1]
        if actual != expected or len(ballots) != int(path[-1]):
            raise RuntimeError('ABM/Python/Solidity result mismatch')
        out.mkdir(parents=True, exist_ok=False)
        for name, value in [('ballots.json', ballots), ('receipts.json', receipts)]:
            (out / name).write_text(json.dumps(value, indent=2), encoding='utf-8')
        comparison = {'model': model_name, 'n': n, 'seed': root_seed, 'replicate': 0,
                      'traits_seed': traits_seed, 'vote_seed': votes_seed, 'path': path.tolist(),
                      'python_result': expected, 'solidity_result': actual, 'match': True,
                      'vote_count': len(ballots), 'quorum_bp': bp,
                      'choice_basis': 'Fixed index modulo 3 scenario; ABM models participation only.',
                      'source_manifest_sha256': hashlib.sha256((run / 'manifest.json').read_bytes()).hexdigest(),
                      'outputs_sha256': {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in out.iterdir()}}
        (out / 'comparison.json').write_text(json.dumps(comparison, indent=2), encoding='utf-8')
        print(json.dumps(comparison, indent=2))
    finally:
        if rpc is not None:
            rpc.conn.close()
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--processed', type=Path, required=True)
    parser.add_argument('--tools', type=Path, default=Path('.tools/bin'))
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--n', type=int, default=20)
    parser.add_argument('--seed', type=int)
    args = parser.parse_args()
    if args.n < 1:
        parser.error('n must be positive')
    replay(args.run, args.processed, args.tools.resolve(), args.out, args.n, args.seed)
