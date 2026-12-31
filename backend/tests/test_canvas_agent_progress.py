"""Pure progress/identity regression tests, no services or paid calls."""
from dataclasses import dataclass, field
from types import SimpleNamespace
import unittest

from observatory.investigation.agent_progress import Progress, node_identity, reusable_node


@dataclass
class Op:
    kind: str = 'source'
    filters: dict = field(default_factory=dict)
    facets: list = field(default_factory=list)
    mode: str = 'preview'
    dimension: str = 'party'
    def model_dump(self, **kwargs):
        # Like Pydantic's JSON dump, return independent lists/dicts.
        import copy
        return copy.deepcopy(vars(self))


@dataclass
class Node:
    id: str
    title: str
    operation: Op
    parents: list = field(default_factory=list)
    view: str | None = None
    agentReport: object = None


def compile_graph(nodes, target):
    by_id = {node.id: node for node in nodes}
    order = []
    def visit(id):
        if any(node.id == id for node in order):
            return
        n = by_id[id]
        for p in n.parents:
            visit(p)
        order.append(n)
    visit(target)
    return SimpleNamespace(nodes=order, target=target)


class IdentityTests(unittest.TestCase):
    def test_title_and_duplicate_parent_ids_do_not_change_identity(self):
        a = Node('a', 'Corpus', Op(filters={'party':['A','B']}))
        b = Node('b', 'Altro titolo', Op(filters={'party':['B','A','A']}))
        group = Node('g', 'Autori', Op('group'), ['a'], 'bar')
        other = Node('h', 'Distribuzione', Op('group'), ['b'], 'bar')
        self.assertIs(reusable_node(other,[a,b,group],compile_graph),group)

    def test_distinct_filters_granularity_mode_and_views_survive(self):
        a = Node('a','Corpus',Op(filters={'q':'immigrazione'}))
        b = Node('b','Corpus',Op(filters={'q':'lavoro'}))
        g = Node('g','Gruppi',Op('group'),['a'],'bar')
        for candidate in [
            Node('i','Gruppi',Op('group'),['b'],'bar'),
            Node('j','Gruppi',Op('group',mode='full'),['a'],'bar'),
            Node('k','Gruppi',Op('group',dimension='profile'),['a'],'bar'),
            Node('l','Gruppi',Op('group'),['a'],'pie'),
            Node('m','Gruppi',Op('group',facets=[{'dimension':'hate','values':['offensive']}]),['a'],'bar'),
        ]:
            self.assertIsNone(reusable_node(candidate,[a,b,g],compile_graph))
        self.assertIs(reusable_node(Node('z','Gruppi',Op('group'),['a']),[a,b,g],compile_graph),g)

    def test_order_of_difference_is_not_collapsed(self):
        a = Node('a','A',Op(filters={'party':['A']}))
        b = Node('b','B',Op(filters={'party':['B']}))
        x = Node('x','A meno B',Op('difference'),['a','b'])
        y = Node('y','B meno A',Op('difference'),['b','a'])
        self.assertNotEqual(node_identity(compile_graph([a,b,x,y],'x')),
                            node_identity(compile_graph([a,b,x,y],'y')))

    def test_report_and_ordinary_visual_are_distinct(self):
        a = Node('a','Corpus',Op())
        g = Node('g','Gruppi',Op('group'),['a'],'table')
        report = SimpleNamespace(text='Sintesi',post_ids=['p1'],snapshot='rev')
        candidate=Node('r','Sintesi',Op('group'),['a'],'table',report)
        self.assertIsNone(reusable_node(candidate,[a,g],compile_graph))
        other=Node('r2','Altra sintesi',Op('group'),['a'],'table',report)
        self.assertIs(reusable_node(other,[a,g,candidate],compile_graph),candidate)


class ProgressTests(unittest.TestCase):
    def test_repeated_alternating_actions_trigger_finalization(self):
        p = Progress()
        for i in range(6):
            p.observe('create' if i%2==0 else 'inspect', {'id':'existing'})
            self.assertEqual(p.should_finalize,i==5)

    def test_novel_evidence_resets_stall_without_a_new_node(self):
        p = Progress()
        for _ in range(4):p.observe('inspect',{'count':12})
        self.assertEqual(p.stalled,3)
        p.observe('read',{'samples':['new']})
        self.assertEqual(p.stalled,0)
        self.assertFalse(p.should_finalize)

    def test_repeated_failure_detected_but_new_strategy_allowed(self):
        p = Progress()
        for _ in range(4):p.observe('search',None,error='Index unavailable')
        self.assertFalse(p.should_finalize)
        p.observe('index_status',{'state':'ready'})
        self.assertEqual(p.stalled,0)


if __name__ == '__main__':
    unittest.main()
