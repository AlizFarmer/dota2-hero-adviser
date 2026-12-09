"""Independent oracle and interaction checks for preference-state search.
Run: py test_search.py
The closed-form oracle is valid because any allowed value can replace one
preference per edge and all change costs are positive and fixed per field.
"""
from pathlib import Path
from itertools import product
from unittest.mock import patch
import contextlib
import csv
import importlib.util
import io
import json
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('adviser', ROOT / 'main.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
checks = []
measurements = []

def record(label, assertion):
    if not assertion:
        raise AssertionError(label)
    checks.append('PASS | ' + label)


def verify(profile, original, result, costs):
    # Compute all valid goal states without calling the matching function.
    domains = [tuple(options) for _, options in profile['questions']]
    goals = {tuple(h['needs']) for h in profile['heroes']
             if len(h['needs']) == 2
             and all(v in d for v, d in zip(h['needs'], domains))}
    distances = {goal: sum(c for a,b,c in zip(original, goal, costs) if a != b)
                 for goal in goals}
    expected_cost = min(distances.values(), default=None)
    expected_states = {g for g,d in distances.items() if d == expected_cost}
    assert result['best_cost'] == expected_cost
    actual_states = [solution['state'] for solution in result['solutions']]
    assert len(actual_states) == len(set(actual_states))
    assert set(actual_states) == expected_states
    for solution in result['solutions']:
        path = solution['path']
        assert path[0] == tuple(original)
        assert path[-1] == solution['state']
        assert solution['steps'] == len(path) - 1
        total = 0
        for before, after in zip(path, path[1:]):
            changes = [i for i in range(2) if before[i] != after[i]]
            assert len(changes) == 1
            i = changes[0]
            assert after[i] in domains[i]
            total += costs[i]
        assert total == solution['cost'] == expected_cost
        expected_heroes = {h['name'] for h in profile['heroes']
                           if tuple(h['needs']) == solution['state']}
        assert {h['name'] for h in solution['heroes']} == expected_heroes
    assert 0 <= result['expanded'] <= result['examined']


for position, profile in m.KNOWLEDGE_BASE.items():
    for state in product(*[list(o) for _,o in profile['questions']]):
        bfs = m.breadth_first_search(profile, state)
        verify(profile, state, bfs, (1,1))
        record('BFS exact optimum and paths: ' + position + ' ' + repr(state), True)
        for costs in ((1,1),(3,1),(1,3)):
            facts = list(state)
            ucs = m.uniform_cost_search(profile, facts, costs)
            verify(profile, state, ucs, costs)
            assert facts == list(state), 'Search mutated original facts'
            record('UCS exact optimum, ties, paths: ' + position
                   + ' ' + repr(state) + ' ' + repr(costs), True)
            if costs == (1,1):
                assert {x['state'] for x in bfs['solutions']} == {
                    x['state'] for x in ucs['solutions']}
            measurements.append({
                'position': position, 'start': repr(state),
                'costs': repr(costs),
                'bfs_min_changes': bfs['best_cost'],
                'ucs_min_cost': ucs['best_cost'],
                'bfs_examined': bfs['examined'],
                'ucs_examined': ucs['examined'],
                'bfs_expanded': bfs['expanded'],
                'ucs_expanded': ucs['expanded'],
                'bfs_goals': len(bfs['solutions']),
                'ucs_goals': len(ucs['solutions']),
            })

carry = m.KNOWLEDGE_BASE['1']
for algorithm in (m.breadth_first_search, m.uniform_cost_search):
    result = algorithm({**carry, 'heroes': []}, ['ranged','focus'])
    record(algorithm.__name__ + ': no reachable goal',
           result['solutions'] == [] and result['best_cost'] is None)
    two_step = {**carry, 'heroes': [carry['heroes'][2]]}
    result = algorithm(two_step, ['ranged','focus'])
    record(algorithm.__name__ + ': two-step path',
           result['solutions'][0]['steps'] == 2)
    for bad in ([], ['melee'], [None,'focus'], ['alien','focus']):
        try:
            algorithm(carry, bad)
        except ValueError:
            record(algorithm.__name__ + ': invalid start ' + repr(bad), True)
        else:
            raise AssertionError('Invalid start accepted')

for costs in ((0,1),(-1,1),(1,), (True,1),(1.5,1)):
    try:
        m.uniform_cost_search(carry, ['ranged','focus'], costs)
    except ValueError:
        record('Reject invalid change costs: ' + repr(costs), True)
    else:
        raise AssertionError('Invalid costs accepted')

# Exercise each explicit accept/reject choice while checking mutation.
for label, selections, expected in [
    ('Keep original after comparison', ['first','keep'], ['ranged','focus']),
    ('Keep original at selection', ['first','ucs','keep'], ['ranged','focus']),
    ('Reject displayed changes', ['first','ucs','0','no'], ['ranged','focus']),
    ('Accept weighted alternative', ['first','ucs','0','yes'], ['ranged','distance']),
    ('Accept BFS alternative', ['equal','bfs','0','yes'], ['melee','focus']),
]:
    facts = ['ranged','focus']
    with contextlib.redirect_stdout(io.StringIO()):
        with patch.object(m, 'ask_choice', side_effect=selections):
            result = m.explore_alternatives(carry, facts)
    assert facts == expected
    assert bool(result) == (expected != ['ranged','focus'])
    record(label, True)

# Full console journey, including the new no-match option.
seq = ['1','1','2','1','4','2','2','1','1','2']
r = subprocess.run([sys.executable,str(ROOT/'main.py')],
                   input='\n'.join(seq)+'\n', text=True,
                   capture_output=True, timeout=10)
record('End-to-end search, explicit acceptance, Drow R07',
       r.returncode == 0 and 'Matched rule: R07' in r.stdout
       and 'BFS search results' in r.stdout and 'UCS search results' in r.stdout
       and 'explicitly accepted' in r.stdout)
seq = ['1','1','2','1','4','2','3','2']
r = subprocess.run([sys.executable,str(ROOT/'main.py')],
                   input='\n'.join(seq)+'\n', text=True,
                   capture_output=True, timeout=10)
record('End-to-end search declined without recommendation',
       r.returncode == 0 and 'RECOMMENDATION RESULTS' not in r.stdout
       and 'No confirmed recommendation was made.' in r.stdout)

# A trace for the report: same initial facts, different search objectives.
start = ['ranged','focus']
bfs = m.breadth_first_search(carry,start)
ucs = m.uniform_cost_search(carry,start,(3,1))
def compact(result):
    return {**{k:v for k,v in result.items() if k != 'solutions'},
            'solutions': [
                {**{k:v for k,v in sol.items() if k != 'heroes'},
                 'heroes': [h['name'] for h in sol['heroes']]}
                for sol in result['solutions']]}
demo = {'start':start,'ucs_change_costs':[3,1],
        'bfs':compact(bfs),'ucs':compact(ucs)}
(ROOT/'SEARCH_DEMO.json').write_text(json.dumps(demo,indent=2))
with (ROOT/'SEARCH_COMPARISON.csv').open('w',newline='') as f:
    writer=csv.DictWriter(f,fieldnames=list(measurements[0]))
    writer.writeheader();writer.writerows(measurements)
report = ('Search verification on 1 December 2026\n' + sys.version
          + '\n\n42 complete starts; BFS plus UCS under three cost settings.\n'
          'Oracle: minimum positive weighted preference distance to valid goals.\n'
          'Search optimality is defined by this model, not player satisfaction.\n\n'
          + '\n'.join(checks) + f'\n\n{len(checks)} search checks passed.\n')
(ROOT/'SEARCH_TEST_RESULTS.txt').write_text(report)
print(f'{len(checks)} search checks passed.')
print(json.dumps(demo,indent=2))
