"""Run with: py test_adviser.py. Tests software behaviour, not player suitability."""
import importlib.util
import itertools
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
results = []

def load(name):
    spec = importlib.util.spec_from_file_location('adviser', ROOT / name)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def run_cli(seq):
    result = subprocess.run(
        [sys.executable, str(ROOT / 'main.py')],
        input='\n'.join(seq) + '\n', text=True,
        capture_output=True, timeout=10,
    )
    assert result.returncode == 0, result.stderr
    return result.stdout

def record(label, condition):
    assert condition, label
    results.append('PASS | ' + label)

m = load('main.py')
for pos, profile in m.KNOWLEDGE_BASE.items():
    for hero in profile['heroes']:
        nums = [str(list(opts).index(want) + 1)
                for (_, opts), want in zip(profile['questions'], hero['needs'])]
        output = run_cli(['1', pos, *nums, '2'])
        record(hero['name'] + ' end-to-end recommendation',
               'Matched rule: ' + hero['rule'] in output)

count = 0
for profile in m.KNOWLEDGE_BASE.values():
    for pair in itertools.product(*[list(opts) + [None]
                                    for _, opts in profile['questions']]):
        expected = [h['name'] for h in profile['heroes']
                    if tuple(pair) == h['needs']]
        actual = [h['name'] for h in m.evaluate_rules(profile['heroes'], pair)]
        record('Preference combination ' + str(count + 1), actual == expected)
        count += 1

for i, rule in enumerate(m.POSITION_RULES):
    resource = '1' if rule['resources'] == 'core' else '2'
    profile = m.KNOWLEDGE_BASE[rule['position']]
    hero = profile['heroes'][0]
    nums = [str(list(opts).index(want) + 1)
            for (_, opts), want in zip(profile['questions'], hero['needs'])]
    output = run_cli(['2', resource, str(i + 1), '1', *nums, '2'])
    record('Guided position ' + rule['id'],
           'Matched rule: ' + rule['id'] in output
           and 'Matched rule: ' + hero['rule'] in output)

cases = [
    ('Invalid input recovery', ['abc','0','-1','','1','1','1','1','2'], 'Matched rule: R06'),
    ('Unknown answers show comparison', ['1','1','3','4','2','2'], 'not enough information'),
    ('Clarification reaches match', ['1','1','3','1','1','1','2'], 'Matched rule: R06'),
    ('Mixed preferences kept unmatched', ['1','1','2','1','3','2'], 'No confirmed recommendation was made.'),
    ('Explicit preference revision', ['1','1','2','1','2','2','2'], 'Matched rule: R07'),
    ('Guided uncertainty fallback', ['2','3','6','1','1','1','2'], 'Matched rule: R06'),
    ('Restart with another position', ['1','1','1','1','1','1','2','1','1','2'], 'Matched rule: R09'),
    ('Reject 5000-digit input safely', ['9'*5000,'1','1','1','1','2'], 'Matched rule: R06'),
]
for label, seq, expected in cases:
    record(label, expected in run_cli(seq))

heroes = m.KNOWLEDGE_BASE['1']['heroes']
for answers in ([], ['melee'], ['melee','focus','extra'], [None,None]):
    record('Reject incomplete/invalid fact shape ' + repr(answers),
           m.evaluate_rules(heroes, answers) == [])

# Synthetic tie: deliberately duplicate conditions to exercise otherwise
# unreachable future-proofing. This is not a naturally occurring catalogue tie.
from unittest.mock import patch
import contextlib
import io
with contextlib.redirect_stdout(io.StringIO()):
    with patch.object(m, 'ask_choice', return_value='all'):
        tied = m.handle_tie(heroes[:2])
record('Synthetic tie preserves both options', len(tied) == 2)

original = load('main_original.py')
record('Baseline reproduces empty-answer bug',
       len(original.evaluate_rules(original.KNOWLEDGE_BASE['1']['heroes'], [])) == 3)
baseline = subprocess.run([sys.executable, str(ROOT / 'main_original.py')],
                          input='9'*5000+'\n', text=True,
                          capture_output=True, timeout=10)
record('Baseline reproduces long-number crash',
       baseline.returncode != 0 and 'ValueError' in baseline.stderr)

header = ('Automated verification on 1 December 2026\n'
          + sys.version + '\n\n'
          'Scope: implementation correctness, not independent recommendation quality.\n'
          'Expected rule matches derive from the authored rule specification.\n'
          '76 preference combinations; 15 full-program hero paths; 5 guided paths.\n'
          'Synthetic tie coverage does not establish reachable natural ties.\n\n')
report = header + '\n'.join(results) + f'\n\n{len(results)} checks passed.\n'
(ROOT / 'TEST_RESULTS.txt').write_text(report)
print(report)
