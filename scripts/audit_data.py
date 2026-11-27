"""Describe cohort coverage before any model is fitted."""
import argparse
import hashlib
import json
from pathlib import Path

import pandas as pd


def audit(processed, out):
    cohort = pd.read_csv(processed / 'cohorts.csv')
    proposals = pd.read_csv(processed / 'proposals.csv')
    votes = pd.read_csv(processed / 'votes.csv.gz')
    merged = cohort.merge(proposals[['id', 'type', 'votes_reported']], left_on='proposal_id', right_on='id', validate='many_to_one')
    merged['outside_share'] = merged.voters_outside_history / merged.votes_reported.replace(0, float('nan'))
    merged['turnout'] = merged.cohort_voted / merged.cohort_size.replace(0, float('nan'))
    merged['start_utc'] = pd.to_datetime(merged.start, unit='s', utc=True).astype(str)
    out.mkdir(parents=True, exist_ok=False)
    merged.to_csv(out / 'coverage.csv', index=False)
    target_ids = cohort.proposal_id.unique()
    target = proposals[proposals.id.isin(target_ids)]
    quality = {
        'proposal_total_history_and_target': len(proposals),
        'target_proposals': len(target), 'valid_vote_rows_history_and_target': len(votes),
        'type_counts': target.type.fillna('missing').value_counts().to_dict(),
        'target_month_counts': pd.to_datetime(target.start, unit='s', utc=True).dt.strftime('%Y-%m').value_counts().sort_index().to_dict(),
        'voting_power_states': votes.voting_power_state.fillna('missing').value_counts().to_dict(),
        'participation_basis': 'Retained address vote records, unweighted; pending voting power is retained and flagged.',
        'windows': {},
    }
    for window, rows in merged.groupby('window'):
        quality['windows'][str(window)] = {
            'empty_cohorts': int((rows.cohort_size == 0).sum()),
            'cohort_min': int(rows.cohort_size.min()), 'cohort_median': float(rows.cohort_size.median()),
            'cohort_max': int(rows.cohort_size.max()),
            'median_outside_share': float(rows.outside_share.median()),
            'total_outside_votes': int(rows.voters_outside_history.sum()),
            'total_reported_votes': int(rows.votes_reported.sum()),
        }
    quality['processed_sha256'] = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(processed.iterdir()) if p.is_file()}
    (out / 'quality.json').write_text(json.dumps(quality, indent=2, ensure_ascii=False), encoding='utf-8')
    print(json.dumps(quality, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--processed', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    audit(args.processed, args.out)
