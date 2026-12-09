"""
Dota 2 Hero Adviser

A beginner-focused, rule-based prototype.

Hero suitability profiles are developer judgments.
They are not rankings or guarantees of winning.
"""


from collections import deque
from heapq import heappop, heappush
from itertools import count

POSITIONS = {
    "1": "Carry",
    "2": "Mid",
    "3": "Offlane",
    "4": "Soft Support",
    "5": "Hard Support",
}


# Each position has:
# - two preference questions
# - three hero rules
#
# "needs" contains the answers required to match a hero rule.
# None means the user has no preference or is unsure.

KNOWLEDGE_BASE = {
    "1": {
        "questions": [
            (
                "Where would you prefer to deal damage?",
                {
                    "melee": "Close to enemies",
                    "ranged": "From a distance",
                },
            ),
            (
                "Which fighting style sounds most enjoyable?",
                {
                    "focus": "Repeatedly attacking one enemy",
                    "distance": "Maintaining distance behind teammates",
                    "sustain": "Combining close combat with healing utility",
                },
            ),
        ],
        "heroes": [
            {
                "name": "Ursa",
                "rule": "R06",
                "needs": ("melee", "focus"),
                "reason": "Close combat and repeated attacks on one target.",
                "warning": "Avoid chasing too far or forcing unsuitable fights.",
            },
            {
                "name": "Drow Ranger",
                "rule": "R07",
                "needs": ("ranged", "distance"),
                "reason": "Ranged damage with careful positioning.",
                "warning": "Maintain distance and avoid being caught.",
            },
            {
                "name": "Juggernaut",
                "rule": "R08",
                "needs": ("melee", "sustain"),
                "reason": "Close combat combined with healing utility.",
                "warning": "Practise ability timing and Healing Ward control.",
            },
        ],
    },
    "2": {
        "questions": [
            (
                "How would you prefer to deal damage?",
                {
                    "attacks": "Mainly through normal attacks",
                    "spells": "Mainly through damaging spells",
                    "enhanced": "Through attacks enhanced by abilities",
                },
            ),
            (
                "Which responsibility sounds most enjoyable?",
                {
                    "distance": "Maintaining long distance while attacking",
                    "global": "Contributing damage to distant fights",
                    "control": "Timing abilities to save allies or control enemies",
                },
            ),
        ],
        "heroes": [
            {
                "name": "Sniper",
                "rule": "R09",
                "needs": ("attacks", "distance"),
                "reason": "Normal-attack damage from long distance.",
                "warning": "Long range does not protect you if enemies reach you.",
            },
            {
                "name": "Zeus",
                "rule": "R10",
                "needs": ("spells", "global"),
                "reason": "Spell damage and involvement in distant fights.",
                "warning": "Manage mana and account for enemy defensive items.",
            },
            {
                "name": "Outworld Destroyer",
                "rule": "R11",
                "needs": ("enhanced", "control"),
                "reason": "Enhanced attacks and targeted save/control abilities.",
                "warning": "Poor Astral timing can disrupt teammates.",
            },
        ],
    },
    "3": {
        "questions": [
            (
                "Which offlane activity sounds most enjoyable?",
                {
                    "engage": "Starting close-range fights",
                    "hunt": "Moving around to hunt individual enemies",
                    "front": "Being a durable front-line presence",
                },
            ),
            (
                "What would you like to contribute?",
                {
                    "kills": "Creating opportunities for focused kills",
                    "night": "Planning aggression around night-time opportunities",
                    "group": "Setting up fights involving several teammates",
                },
            ),
        ],
        "heroes": [
            {
                "name": "Axe",
                "rule": "R12",
                "needs": ("engage", "kills"),
                "reason": "Close-range initiation and kill opportunities.",
                "warning": "Choose engagements carefully and consider item readiness.",
            },
            {
                "name": "Night Stalker",
                "rule": "R13",
                "needs": ("hunt", "night"),
                "reason": "Hunting targets and planning night-time aggression.",
                "warning": "Plan around day/night conditions and avoid overchasing.",
            },
            {
                "name": "Tidehunter",
                "rule": "R14",
                "needs": ("front", "group"),
                "reason": "Front-line durability and setting up group fights.",
                "warning": "Manage mana and coordinate your ultimate with teammates.",
            },
        ],
    },
    "4": {
        "questions": [
            (
                "How would you prefer to support your team?",
                {
                    "damage": "Pressure enemies with offensive spells",
                    "control": "Slow or hold enemies for teammates",
                    "save": "Save or reposition teammates",
                },
            ),
            (
                "Which additional contribution appeals to you?",
                {
                    "burst": "Concentrating spell damage on one target",
                    "area": "Adding area damage when an opportunity appears",
                    "setup": "Setting up fights through repositioning and control",
                },
            ),
        ],
        "heroes": [
            {
                "name": "Skywrath Mage",
                "rule": "R15",
                "needs": ("damage", "burst"),
                "reason": "Offensive spellcasting and focused spell damage.",
                "warning": "Careful positioning matters because escape options are limited.",
            },
            {
                "name": "Crystal Maiden",
                "rule": "R16",
                "needs": ("control", "area"),
                "reason": "Enemy control combined with area spell damage.",
                "warning": "Avoid exposure while looking for useful ability opportunities.",
            },
            {
                "name": "Vengeful Spirit",
                "rule": "R17",
                "needs": ("save", "setup"),
                "reason": "Saving allies and setting up fights through repositioning.",
                "warning": "A poorly chosen Swap can put teammates in danger.",
            },
        ],
    },
    "5": {
        "questions": [
            (
                "Which support responsibility appeals to you?",
                {
                    "disable": "Disabling enemies to help secure kills",
                    "heal_damage": "Combining healing with fight damage",
                    "protect": "Protecting teammates and structures",
                },
            ),
            (
                "What would you most enjoy practising?",
                {
                    "burst": "Timing enemy control and burst damage",
                    "group": "Positioning for damage in crowded fights",
                    "catch": "Catching enemies while watching for protection needs",
                },
            ),
        ],
        "heroes": [
            {
                "name": "Lion",
                "rule": "R18",
                "needs": ("disable", "burst"),
                "reason": "Enemy disables combined with burst damage.",
                "warning": "Avoid wasting control duration through unnecessary overlap.",
            },
            {
                "name": "Witch Doctor",
                "rule": "R19",
                "needs": ("heal_damage", "group"),
                "reason": "Healing combined with group-fight damage.",
                "warning": "Practise targeting, positioning, and ability timing.",
            },
            {
                "name": "Treant Protector",
                "rule": "R20",
                "needs": ("protect", "catch"),
                "reason": "Protection responsibilities combined with catching enemies.",
                "warning": "Avoid becoming passive or overlooking allies and structures.",
            },
        ],
    },
}


# Position rules R01-R05:
# Each requires a matching resource preference AND responsibility.
POSITION_RULES = [
    {
        "id": "R01",
        "position": "1",
        "resources": "core",
        "responsibility": "later",
    },
    {
        "id": "R02",
        "position": "2",
        "resources": "core",
        "responsibility": "solo",
    },
    {
        "id": "R03",
        "position": "3",
        "resources": "core",
        "responsibility": "front",
    },
    {
        "id": "R04",
        "position": "4",
        "resources": "support",
        "responsibility": "roam",
    },
    {
        "id": "R05",
        "position": "5",
        "resources": "support",
        "responsibility": "protect",
    },
]


def ask_choice(question, options):
    """Display numbered options and return the selected key."""

    print("\n" + question)
    keys = list(options)

    for number, key in enumerate(keys, start=1):
        print(f"{number}. {options[key]}")

    while True:
        answer = input("Enter an option number: ").strip()

        if (
            answer.isascii()
            and answer.isdigit()
            and len(answer) <= len(str(len(keys)))
        ):
            index = int(answer) - 1

            if 0 <= index < len(keys):
                return keys[index]

        print(f"Please enter a number from 1 to {len(keys)}.")


def show_hero(hero):
    """Display a hero's proposed fit and learning challenge."""

    print(f"\n{hero['name']}")
    print("Style:", hero["reason"])
    print("Learning focus:", hero["warning"])


def show_comparison(heroes):
    """Show all available profiles without claiming a match."""

    print("\nCompare the available options:")

    for hero in heroes:
        show_hero(hero)


def choose_position():
    """Select a position directly or use position rules."""

    route = ask_choice(
        "Do you know which position you want to try?",
        {
            "direct": "Yes, let me choose",
            "guided": "No, help me explore the positions",
        },
    )

    # R21: respect explicit position selection.
    if route == "direct":
        print("\nRoute: R21 — direct position selection.")
        return ask_choice("Choose your position:", POSITIONS)

    resources = ask_choice(
        "Which approach sounds more enjoyable?",
        {
            "core": "Prioritise farming to develop my hero's strength",
            "support": "Play with fewer resources to help teammates",
            None: "Not sure",
        },
    )

    responsibility_options = {
        "later": "Develop into a major damage dealer later",
        "solo": "Start in a mostly solo lane and influence other areas",
        "front": "Pressure opponents and take front-line responsibilities",
        "roam": "Move between areas to create opportunities for teammates",
        "protect": "Prioritise helping a lane partner and protecting allies",
    }

    responsibility = ask_choice(
        "Which responsibility appeals to you most?",
        {
            **responsibility_options,
            None: "Not sure",
        },
    )

    matches = []

    for rule in POSITION_RULES:
        if (
            resources == rule["resources"]
            and responsibility == rule["responsibility"]
        ):
            matches.append(rule)

    if len(matches) == 1:
        rule = matches[0]
        position = rule["position"]

        print(f"\nSuggested position: {POSITIONS[position]}")
        print("Matched rule:", rule["id"])
        print("Reason:", responsibility_options[responsibility])

        decision = ask_choice(
            "Would you like to try this position?",
            {
                "accept": "Use the suggested position",
                "change": "Choose a different position",
            },
        )

        if decision == "accept":
            return position

    elif len(matches) > 1:
        # R22: clarify multiple matching position profiles.
        print("\nMore than one position matched your preferences.")

        options = {
            rule["position"]: POSITIONS[rule["position"]]
            for rule in matches
        }

        return ask_choice("Which would you like to try?", options)

    else:
        # R25: do not infer a position from insufficient evidence.
        print("\nYour answers do not establish one position.")
        print("That is fine. These are simplified starting options.")

    descriptions = {
        "1": "Carry — farm and develop into a major damage dealer",
        "2": "Mid — a mostly solo lane with damage and map responsibility",
        "3": "Offlane — pressure opponents and help create fights",
        "4": "Soft Support — create opportunities with fewer resources",
        "5": "Hard Support — prioritise a lane partner and team protection",
    }

    return ask_choice(
        "After comparing these roles, which would you like to try?",
        descriptions,
    )


def evaluate_rules(heroes, answers):
    """Return every hero whose two rule conditions are satisfied."""

    matches = []

    # Reject incomplete fact lists before using zip/all.
    if len(answers) != 2 or any(answer is None for answer in answers):
        return matches

    for hero in heroes:
        if len(hero["needs"]) != len(answers):
            continue
        if all(
            answer == required
            for answer, required in zip(answers, hero["needs"])
        ):
            matches.append(hero)

    return matches


def resolve_missing_answers(profile, answers):
    """Ask about required preferences that are still unknown."""

    if None not in answers:
        return answers

    clarify = ask_choice(
        "Would you like to clarify your uncertain answers?",
        {
            "yes": "Yes, ask me again",
            "no": "No, show me the hero comparison",
        },
    )

    if clarify == "yes":
        for index, answer in enumerate(answers):
            if answer is None:
                question, options = profile["questions"][index]

                answers[index] = ask_choice(
                    question,
                    {
                        **options,
                        None: "Still not sure",
                    },
                )

    return answers


def search_start(profile, answers):
    """Validate complete preferences; unknown answers are not search actions."""
    domains = [tuple(options) for _, options in profile["questions"]]
    start = tuple(answers)
    if len(start) != 2 or len(domains) != 2:
        raise ValueError("Search requires exactly two preferences.")
    if any(value not in domain for value, domain in zip(start, domains)):
        raise ValueError("Clarify unknown preferences before searching.")
    return start, domains


def neighbours(state, domains):
    """An edge changes exactly one preference to another allowed value."""
    for index, domain in enumerate(domains):
        for value in domain:
            if value != state[index]:
                updated = list(state)
                updated[index] = value
                yield tuple(updated), index


def search_solution(profile, state, path, cost):
    """Keep the goal, one shortest path to it, and its matching rules."""
    return {
        "state": state,
        "path": path,
        "steps": len(path) - 1,
        "cost": cost,
        "heroes": evaluate_rules(profile["heroes"], state),
    }


def breadth_first_search(profile, answers):
    """Find ALL nearest goal states when each answer change costs one."""
    start, domains = search_start(profile, answers)
    frontier = deque([(start, (start,))])
    visited = {start}
    solutions = []
    best_depth = None
    examined = expanded = 0
    peak = 1

    while frontier:
        state, path = frontier.popleft()
        depth = len(path) - 1
        if best_depth is not None and depth > best_depth:
            break
        examined += 1

        if evaluate_rules(profile["heroes"], state):
            best_depth = depth
            solutions.append(search_solution(profile, state, path, depth))
            continue

        # After a goal is found, only check the rest of its depth layer.
        if best_depth is not None:
            continue
        expanded += 1
        for next_state, _ in neighbours(state, domains):
            if next_state not in visited:
                visited.add(next_state)
                frontier.append((next_state, path + (next_state,)))
        peak = max(peak, len(frontier))

    return {
        "algorithm": "BFS",
        "solutions": solutions,
        "best_cost": best_depth,
        "examined": examined,
        "expanded": expanded,
        "frontier_peak": peak,
    }


def uniform_cost_search(profile, answers, change_costs=(1, 1)):
    """Find ALL cheapest goal states for positive per-preference costs."""
    start, domains = search_start(profile, answers)
    if (
        len(change_costs) != 2
        or any(type(cost) is not int or cost <= 0 for cost in change_costs)
    ):
        raise ValueError("Use two positive integer change costs.")

    sequence = count()
    frontier = [(0, next(sequence), start, (start,))]
    cheapest = {start: 0}
    solutions = []
    best_cost = None
    examined = expanded = 0
    peak = 1

    while frontier:
        cost, _, state, path = heappop(frontier)
        if cost != cheapest[state]:
            continue  # A cheaper path superseded this entry.
        if best_cost is not None and cost > best_cost:
            break
        examined += 1

        if evaluate_rules(profile["heroes"], state):
            best_cost = cost
            solutions.append(search_solution(profile, state, path, cost))
            continue

        if best_cost is not None:
            continue
        expanded += 1
        for next_state, changed_index in neighbours(state, domains):
            next_cost = cost + change_costs[changed_index]
            if next_cost < cheapest.get(next_state, float("inf")):
                cheapest[next_state] = next_cost
                heappush(
                    frontier,
                    (next_cost, next(sequence), next_state,
                     path + (next_state,)),
                )
        peak = max(peak, len(frontier))

    return {
        "algorithm": "UCS",
        "solutions": solutions,
        "best_cost": best_cost,
        "examined": examined,
        "expanded": expanded,
        "frontier_peak": peak,
    }


def show_search_result(profile, original, result):
    """Explain alternative states without changing any user answers."""
    print(f"\n{result['algorithm']} search results")
    print(
        f"States checked: {result['examined']}; "
        f"expanded: {result['expanded']}; "
        f"largest frontier: {result['frontier_peak']}"
    )
    if not result["solutions"]:
        print("No reachable matching profile was found.")
        return

    for number, solution in enumerate(result["solutions"], start=1):
        names = ", ".join(hero["name"] for hero in solution["heroes"])
        print(
            f"{number}. {names}: {solution['steps']} change(s), "
            f"search cost {solution['cost']}"
        )
        for index, (before, after) in enumerate(
            zip(original, solution["state"])
        ):
            if before != after:
                options = profile["questions"][index][1]
                print(f"   Preference {index + 1}:")
                print(f"   From: {options[before]}")
                print(f"   To:   {options[after]}")


def explore_alternatives(profile, answers):
    """Compare two searches; revise facts only with explicit acceptance."""
    original = tuple(answers)
    print("\nSearch explores different preference profiles, not game moves.")
    print("Your position stays fixed. Your original answers stay unchanged.")
    print("Preference 1:", profile["questions"][0][0])
    print("Preference 2:", profile["questions"][1][0])

    priority = ask_choice(
        "Which answer is more important to preserve?",
        {
            "equal": "Both are equally important",
            "first": "My first answer",
            "second": "My second answer",
        },
    )
    costs = {"equal": (1, 1), "first": (3, 1), "second": (1, 3)}[priority]
    print("\nBFS counts every change equally.")
    print(f"UCS change costs: preference 1 = {costs[0]}, preference 2 = {costs[1]}.")
    print("The 3:1 weighting is a design choice, not a measured probability.")
    print("A higher cost discourages changing an answer; it does not forbid it.")

    bfs = breadth_first_search(profile, original)
    ucs = uniform_cost_search(profile, original, costs)
    for result in (bfs, ucs):
        show_search_result(profile, original, result)

    method = ask_choice(
        "Which alternatives would you like to explore?",
        {
            "bfs": "BFS — fewest changes",
            "ucs": "UCS — lowest change cost",
            "keep": "Keep my original answers; do not recommend",
        },
    )
    if method == "keep":
        return []

    result = bfs if method == "bfs" else ucs
    if not result["solutions"]:
        return []

    options = {
        str(index): ", ".join(h["name"] for h in solution["heroes"])
        for index, solution in enumerate(result["solutions"])
    }
    options["keep"] = "Keep my original answers"
    selection = ask_choice("Choose an alternative to review:", options)
    if selection == "keep":
        return []

    solution = result["solutions"][int(selection)]
    show_search_result(profile, original, {
        **result, "solutions": [solution],
    })
    consent = ask_choice(
        "Apply the displayed changes to your answers?",
        {"yes": "Yes, apply these changes", "no": "No, keep my answers"},
    )
    if consent == "no":
        return []

    answers[:] = solution["state"]
    print("\nYou explicitly accepted the displayed preference changes.")
    return evaluate_rules(profile["heroes"], answers)


def resolve_no_match(profile, answers):
    """Let users explicitly revise a preference or remain unmatched."""

    heroes = profile["heroes"]

    print("\nNo complete rule matches your current answers.")
    print("This does not mean your preferences are wrong.")
    print("Our catalogue contains only three heroes for this position.")

    show_comparison(heroes)

    # R24: never silently discard a preference.
    while True:
        action = ask_choice(
            "Would you like to reconsider one answer?",
            {
                "first": "Reconsider my first preference",
                "second": "Reconsider my second preference",
                "finish": "Keep my answers and finish without a match",
                "search": "Explore closest alternatives using BFS and UCS",
            },
        )

        if action == "finish":
            return []

        if action == "search":
            return explore_alternatives(profile, answers)

        index = 0 if action == "first" else 1
        question, options = profile["questions"][index]

        answers[index] = ask_choice(
            question,
            {
                **options,
                None: "No preference / not sure",
            },
        )

        if None in answers:
            print("\nA required preference is still unknown.")
            print("No confirmed recommendation will be made.")
            return []

        matches = evaluate_rules(heroes, answers)

        if matches:
            return matches

        print("\nThere is still no complete match.")
        print("You may reconsider another answer or finish.")


def handle_tie(matches):
    """R23: distinguish tied candidates or preserve the tie."""

    print("\nSeveral rules match. We will not pick the first automatically.")
    show_comparison(matches)

    selection = ask_choice(
        "Which matching style would you like to explore?",
        {
            **{
                str(index): hero["name"] + " — " + hero["reason"]
                for index, hero in enumerate(matches)
            },
            "all": "Keep all matching options",
        },
    )

    if selection == "all":
        return matches

    return [matches[int(selection)]]


def recommend_heroes(position):
    """Collect facts, evaluate hero rules, and explain the result."""

    profile = KNOWLEDGE_BASE[position]
    heroes = profile["heroes"]
    answers = []

    print(f"\nSelected position: {POSITIONS[position]}")

    for question, options in profile["questions"]:
        answer = ask_choice(
            question,
            {
                **options,
                None: "No preference / not sure",
            },
        )

        answers.append(answer)

    # R25: clarify missing information before inferring a match.
    answers = resolve_missing_answers(profile, answers)

    if None in answers:
        print("\nThere is not enough information for a confirmed match.")
        show_comparison(heroes)
        print("\nYou can explore these options without a recommendation.")
        return

    matches = evaluate_rules(heroes, answers)

    if not matches:
        matches = resolve_no_match(profile, answers)

    if not matches:
        print("\nNo confirmed recommendation was made.")
        return

    if len(matches) > 1:
        matches = handle_tie(matches)

    print("\n" + "=" * 45)
    print("RECOMMENDATION RESULTS")
    print("=" * 45)

    for hero in matches:
        show_hero(hero)
        print("Matched rule:", hero["rule"])
        print("Your current matching preferences:")

        for index, answer in enumerate(answers):
            options = profile["questions"][index][1]
            print("-", options[answer])

    print(
        "\nThis is a preference match within our selected catalogue, "
        "not a guarantee of winning or an objective difficulty ranking."
    )


def main():
    print("=" * 45)
    print("DOTA 2 HERO ADVISER")
    print("=" * 45)
    print("Explore 15 selected heroes across five positions.")
    print("Questions use simplified beginner preference profiles.")

    while True:
        position = choose_position()
        recommend_heroes(position)

        again = ask_choice(
            "Would you like to try another profile?",
            {
                "yes": "Yes",
                "no": "No, finish",
            },
        )

        if again == "no":
            print("\nThank you for using Dota 2 Hero Adviser.")
            break


if __name__ == "__main__":
    main()