from pathlib import Path
import json
from statistics import mean

def render():
    root=Path(__file__).resolve().parents[1]
    d=json.loads((root/'models/conditions.json').read_text())
    s=['# Whole-image condition evaluation','',
       f"Training images {d['train_size']} · selected epoch {d['epoch']} of {len(d['validation_history'])}",
       '', 'See [method and limitations](CONDITIONS.md). No patient IDs were available to confirm patient-level separation.',
       'The review column includes the post-evaluation holds. Withheld categories are evaluated here but excluded from workstation prompts.','']
    for split in ['test','external','validation']:
        rows=d[split]
        avg=mean(r['ap'] for r in rows.values() if r['ap'] is not None)
        print(split,round(avg,4))
        s.extend([f"## {split.capitalize()} · {next(iter(rows.values()))['total']} images · macro AP {avg:.3f}",'',
          '| Label | Positives | AP | Precision | Recall | F1 | Review |','|---|---:|---:|---:|---:|---:|---|'])
        for k,r in rows.items():
            vals=['—' if r[m] is None else format(r[m],'.3f') for m in ('ap','precision','recall','f1')]
            status='Enabled' if k not in ('Caries','Surgical device') and d['validation'][k]['enabled'] else 'Withheld'
            s.append('| '+' | '.join([k,str(r['positive']),*vals,status])+' |')
        s.append('')
    (root/'docs/RESULTS.md').write_text('\n'.join(s),encoding='utf8')
if __name__=='__main__':render()

