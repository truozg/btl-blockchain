"""Record the provenance of supplemental analysis without changing frozen research."""
import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from dao_abm.artifacts import verify_package, verify_run, verify_processed


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def record():
    package = ROOT / 'deliverables/research'
    frozen = verify_package(package)
    run = verify_run(package / 'run')
    verify_processed(package / 'processed', run)
    out = ROOT / 'deliverables/research-supplement'
    out.mkdir(parents=True, exist_ok=True)
    with (package / 'run/scenarios.csv').open(encoding='utf-8', newline='') as stream:
        rows = [r for r in csv.DictReader(stream)
                if r['model'] == 'M1' and r['n'] == '1000' and r['threshold_bp'] == '3000']
    columns = ['design_id', 'model', 'n', 'mean_turnout', 'sd_turnout', 'quorum_probability']
    with (out / 'sensitivity-m1-n1000.csv').open('w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=columns, extrasaction='ignore')
        writer.writeheader()
        writer.writerows(rows)
    evaluation_matches = {}
    for path in sorted((out / 'evaluation').iterdir()):
        original = package / 'evaluation' / path.name
        if original.exists():
            evaluation_matches[path.name] = sha(path) == sha(original)
    sources = [ROOT / p for p in [
        'scripts/evaluate_abm.py', 'scripts/plot_abm.py',
        'scripts/build_research_report.py', 'scripts/build_presentation_script.py',
        'scripts/build_deliverables.py', 'scripts/record_revision.py',
        'tests/test_evaluation.py']]
    products = [p for p in out.rglob('*') if p.is_file()
                and p.name not in ('provenance.json', 'verification.json')]
    products += [ROOT / 'deliverables' / name for name in [
        'bao-cao.docx', 'Giai-thich-mo-hinh-ABM-va-ket-qua-DAO.docx',
        'Kich-ban-thuyet-trinh-5-phut-DAO.docx', 'thuyet-trinh.pptx']]
    result = {
        'recorded_at_utc': datetime.now(timezone.utc).isoformat(),
        'git_head': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
        'working_tree_changes': True,
        'purpose': 'Supplemental evaluation, M1 sensitivity and revised communication; no ABM rerun or new fit.',
        'frozen_package_sha256': sha(package / 'package.json'),
        'frozen_files_verified': len(frozen['files_sha256']),
        'reevaluation_byte_matches': evaluation_matches,
        'source_sha256': {str(p.relative_to(ROOT)).replace('\\', '/'): sha(p) for p in sources},
        'output_sha256': {str(p.relative_to(ROOT)).replace('\\', '/'): sha(p) for p in products},
        'scope': [
            'Fixed full paired replications required; adaptive intervals are not implemented.',
            'M1 sensitivity holds model identity fixed, including B24 where validation selected M0.',
            'Changing the history window changes the population and activity distribution.',
            'Monte Carlo uncertainty conditions on fitted parameters; no real-DAO causal effect or optimal size is established.'
        ]
    }
    (out / 'provenance.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'frozen_files_verified': result['frozen_files_verified'],
                      'reevaluation_byte_matches': evaluation_matches}, indent=2))


if __name__ == '__main__':
    record()
