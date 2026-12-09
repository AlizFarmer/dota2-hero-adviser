Dota 2 Hero Adviser - rules plus BFS and UCS

RUN ON WINDOWS
1. Extract this package.
2. Open its code folder in VS Code.
3. Run: py main.py
No additional Python packages are required.

SEARCH DEMONSTRATION
Choose the following menu options in order:
1 - choose position directly
1 - Carry
2 - ranged attacks
1 - repeatedly attacking one enemy
4 - Explore closest alternatives using BFS and UCS
2 - preserving my first answer matters more

The program now compares actual search results:
BFS offers Ursa and Drow, each one change away.
UCS favours Drow because changing range costs 3 while changing style costs 1.
Both costs and the 3:1 convention are explicitly explained.
You may keep the original answers, review an alternative, or accept its changes.
There is no automatic mutation before acceptance.

WHAT IS SEARCHED
States: two known preferences within one fixed position.
Edges: replace exactly one preference with another allowed value.
Goals: profiles satisfying a hero rule.
BFS objective: minimise number of changes.
UCS objective: minimise accumulated positive revision cost.
User selects equal priority or which answer matters more; the developer mapping
is (1,1), (3,1) or (1,3). These are not probabilities or measured enjoyment.

ALGORITHMS
BFS uses collections.deque, FIFO expansion and a visited set.
UCS uses heapq, cumulative costs, best-known distances and stale-entry checks.
Both preserve all optimal goal-state ties and one optimal path per state.
Both report checked states, expanded states and maximum frontier size.
Unknown answers trigger clarification/comparison instead of invented facts.
The graph has only 6 or 9 states: an instructional, transparent application,
not a claim that graph search is necessary or faster than enumeration here.

TESTS
py test_adviser.py   (111 checks)
py test_search.py    (192 checks)
303 combined checks passed on Python 3.12.16.
The original user previously ran the prototype on Python 3.13.0.
Read TEST_RESULTS.txt, SEARCH_TEST_RESULTS.txt and SEARCH_COMPARISON.csv.
SEARCH_DEMO.json stores an actual trace. DEMO_TRANSCRIPT.txt stores a CLI run.
Expected search optima come from an independent weighted-distance oracle.
Software tests do not prove recommendations suit real beginners.

FILES
main.py: current full application, including both search algorithms.
main_before_search.py: prior checked application, without search.
main_original.py: uploaded baseline with the two documented edge-case defects.
The report in the package root includes updated implementation, tests and code.
