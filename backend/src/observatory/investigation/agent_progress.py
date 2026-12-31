"""Conservative analytical identity and run-local progress tracking."""
import hashlib
import json

from observatory.investigation.agent_runtime import as_json


def digest(value):
    canonical = json.dumps(json.loads(as_json(value)), sort_keys=True, ensure_ascii=False,
                           separators=(',', ':'), default=str, allow_nan=False)
    return hashlib.sha256(canonical.encode()).hexdigest()


def operation_identity(operation):
    # Include defaults, not just explicitly provided fields. Never fold text,
    # dates, thresholds, granularity, scope mode or other analytical parameters.
    data = operation.model_dump(mode='json', exclude_none=False)
    filters = data.get('filters')
    if operation.kind == 'source' and filters is None:
        # A source without a filter is the same unfiltered corpus as the
        # implicit source created by compile_graph.
        from observatory.corpus.filters import FilterSpec
        filters = data['filters'] = FilterSpec().model_dump(mode='json', exclude_none=False)
    if isinstance(filters, dict):
        for key in ('party', 'profile', 'topic'):
            if isinstance(filters.get(key), list):
                filters[key] = sorted(set(filters[key]))
    for facet in data.get('facets') or []:
        if isinstance(facet.get('values'), list):
            facet['values'] = sorted(set(facet['values']))
    return data


def node_identity(graph):
    """Fingerprint a compiled, topologically ordered Investigation GraphRequest.

    Implicit input stages are included; UUIDs and cosmetic titles are not.
    Keep parent order (difference/compare are not freely interchangeable).
    """
    identities = {}
    titles = {}
    for node in graph.nodes:
        parents = [identities[p] for p in node.parents]
        # Comparison labels are visible analytical output, not merely decoration.
        labels = [titles[p] for p in node.parents] if node.operation.kind == 'compare' else None
        identities[node.id] = digest([operation_identity(node.operation), parents, labels])
        titles[node.id] = node.title
    return identities[graph.target]


def report_identity(report):
    if report is None:
        return None
    # Distinct text, citations or snapshot can represent distinct deliverables.
    return digest([report.text.strip(), sorted(set(report.post_ids)), report.snapshot])


def reusable_node(candidate, nodes, compile_graph):
    """Reuse an equivalent analysis, allowing a different explicit chart."""
    wanted = node_identity(compile_graph([*nodes, candidate], candidate.id))
    report = report_identity(candidate.agentReport)
    for existing in nodes:
        if report_identity(existing.agentReport) != report:
            continue
        if candidate.view and candidate.view != existing.view:
            # An unspecified chart is not proof of an explicit representation.
            continue
        if node_identity(compile_graph(nodes, existing.id)) == wanted:
            return existing
    return None


class Progress:
    """Track novelty of *outcomes*, not number/order of tools or a fixed plan."""
    def __init__(self):
        self.seen = set()
        self.stalled = 0

    def observe(self, action, result, *, error=None):
        # A first failure may inform a different strategy; repeated identical
        # failures and results are stagnation. Different successful evidence
        # resets the counter, even if no graph mutation occurred.
        signature = digest([action, result, error])
        novel = signature not in self.seen
        self.seen.add(signature)
        self.stalled = 0 if novel else self.stalled + 1
        return novel

    @property
    def should_finalize(self):
        return self.stalled >= 4
