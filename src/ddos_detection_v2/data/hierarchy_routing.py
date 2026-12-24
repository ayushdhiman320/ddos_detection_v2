"""Taxonomy-independent hard routing and conditional support accounting."""
from collections import Counter
from itertools import islice


class HierarchyRouter:
    """A supplied tree defines stage IDs and their allowed outputs. Leaves are opaque."""

    def __init__(self, root, routes, *, leaf_ids):
        self.root = root
        self.routes = {stage: dict(edges) for stage, edges in routes.items()}
        self.leaves = frozenset(leaf_ids)
        self.paths = {}
        seen = set()

        def visit(node, prefix):
            if not isinstance(node, str) or not node or node in seen:
                raise ValueError("cycle, duplicate path, or invalid hierarchy node")
            seen.add(node)
            if node in self.leaves:
                self.paths[node] = prefix
                return
            edges = self.routes.get(node)
            if not edges or any(not isinstance(choice, str) or not choice for choice in edges):
                raise ValueError("unresolved hierarchy route")
            for choice, child in edges.items():
                visit(child, (*prefix, (node, choice)))

        if root not in self.routes or not self.leaves or self.leaves & self.routes.keys():
            raise ValueError("disjoint stage and terminal identities are required")
        visit(root, ())
        if seen != self.leaves | self.routes.keys():
            raise ValueError("unreachable hierarchy components")

    def route(self, predict_stage):
        """Get one hard decision per visited stage. No calibration or confidence fallback."""
        node = self.root
        trace = []
        while node not in self.leaves:
            choice = predict_stage(node)
            if not isinstance(choice, str) or choice not in self.routes[node]:
                raise ValueError("stage prediction is outside the supplied route table")
            trace.append((node, choice))
            node = self.routes[node][choice]
        return node, tuple(trace)


class HierarchyCounts:
    """Keep full routed results and correct-parent conditional stage counts."""

    def __init__(self, router):
        self.router = router
        self.expected = Counter()
        self.routed = Counter()
        self.conditional = Counter()
        self.correct = Counter()
        self.end_to_end = Counter()

    def update(self, true_leaf, predicted_leaf, trace):
        if true_leaf not in self.router.paths or self.router.paths.get(predicted_leaf) != tuple(trace):
            raise ValueError("unmapped true leaf or inconsistent predicted trace")
        expected = self.router.paths[true_leaf]
        self.expected.update(stage for stage, _ in expected)
        self.routed.update(stage for stage, _ in trace)
        self.end_to_end[(true_leaf, predicted_leaf)] += 1
        for (stage, target), (actual_stage, prediction) in zip(expected, trace):
            if stage != actual_stage:
                break
            self.conditional[stage] += 1
            if target != prediction:
                break
            self.correct[stage] += 1

    def report(self):
        return {"stages": {stage: {"expected_support": self.expected[stage], "routed_support": self.routed[stage],
                                   "correct_parent_support": self.conditional[stage], "conditional_correct": self.correct[stage]}
                           for stage in sorted(self.router.routes)},
                "end_to_end": [{"true_leaf": actual, "predicted_leaf": predicted, "rows": count}
                               for (actual, predicted), count in sorted(self.end_to_end.items())]}


def evaluate_generated_hierarchy(router, observations, *, raw_to_leaf):
    """Stream labeled decisions from explicitly supplied generated stage callbacks."""
    if not raw_to_leaf or any(not isinstance(raw, str) or not raw or leaf not in router.leaves
                              for raw, leaf in raw_to_leaf.items()):
        raise ValueError("invalid explicit hierarchy mapping")
    counts = HierarchyCounts(router)
    raw_support = Counter()
    raw_correct = Counter()
    for raw, predict_stage in observations:
        if raw not in raw_to_leaf:
            raise ValueError("unmapped raw hierarchy label")
        expected = raw_to_leaf[raw]
        predicted, trace = router.route(predict_stage)
        counts.update(expected, predicted, trace)
        raw_support[raw] += 1
        raw_correct[raw] += predicted == expected
    if not raw_support:
        raise ValueError("no generated hierarchy observations")
    return {"scope": "generated_hard_routing_only", **counts.report(),
            "raw_end_to_end": {raw: {"support": rows, "correct": raw_correct[raw]}
                               for raw, rows in sorted(raw_support.items())}}


def generated_stage_targets(router, labels, *, raw_to_leaf, fit_partition):
    """Stream teacher-forced stage targets from supplied fit observations and routes."""
    if fit_partition != "inner_fit" or not raw_to_leaf or any(leaf not in router.leaves for leaf in raw_to_leaf.values()):
        raise ValueError("hierarchy stage preparation requires an explicit fit-only mapping")
    for raw_label, value in labels:
        if raw_label not in raw_to_leaf:
            raise ValueError("unmapped raw hierarchy fit label")
        for stage, decision in router.paths[raw_to_leaf[raw_label]]:
            yield stage, decision, raw_label, value


def evaluate_generated_specialists(router, observations, *, raw_to_leaf, specialists, batch_size):
    """Batch only observations routed to each specialist, then report end-to-end counts."""
    if set(specialists) != set(router.routes) or not all(callable(p) for p in specialists.values()):
        raise ValueError("every supplied stage requires exactly one specialist interface")
    if type(batch_size) is not int or batch_size < 1:
        raise ValueError("specialist batch size must be bounded and positive")

    def decisions():
        source = iter(observations)
        while rows := list(islice(source, batch_size)):
            if any(raw not in raw_to_leaf for raw, _ in rows):
                raise ValueError("unmapped raw hierarchy label")
            trace = [{} for _ in rows]
            active = {router.root: list(range(len(rows)))}
            while active:
                stage, indices = active.popitem()
                predictions = iter(specialists[stage]([rows[i][1] for i in indices]))
                choices = list(islice(predictions, len(indices) + 1))
                if len(choices) != len(indices):
                    raise ValueError("specialist returned a different number of decisions than routed inputs")
                for index, choice in zip(indices, choices):
                    if not isinstance(choice, str) or choice not in router.routes[stage]:
                        raise ValueError("specialist decision is outside the supplied route table")
                    trace[index][stage] = choice
                    child = router.routes[stage][choice]
                    if child in router.routes:
                        active.setdefault(child, []).append(index)
            for (raw, _), path in zip(rows, trace):
                yield raw, path.__getitem__

    return evaluate_generated_hierarchy(router, decisions(), raw_to_leaf=raw_to_leaf)
