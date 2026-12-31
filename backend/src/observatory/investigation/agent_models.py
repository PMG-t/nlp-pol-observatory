"""Browser/agent contract. Visual nodes compile to the same Investigation DAG."""
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator
from observatory.investigation.engine import Facet, Granularity, Layer, Mode, Node, Operation, GraphRequest
from observatory.corpus.filters import FilterSpec

View = Literal['table','bar','line','scatter','heatmap','network','sankey','treemap','pie','map','concept']
Autonomy = Literal['consultative','assisted','autonomous']

class Strict(BaseModel):
    model_config = ConfigDict(extra='forbid')

class InputScope(Strict):
    facets: list[Facet] = Field(default_factory=list, max_length=12)
    granularity: Granularity | None = None
    mode: Mode | None = None
    context: bool = False
    filters: FilterSpec | None = None
    rectangle: list[float] | None = Field(default=None,min_length=4,max_length=4)
    layer: Layer | None = None
    anchor: str | None = Field(default=None,max_length=100)

class Report(Strict):
    text: str = Field(max_length=14000)
    node_ids: list[str] = Field(max_length=12)
    post_ids: list[str] = Field(max_length=100)
    evidence_scopes: list[dict] = Field(default_factory=list,max_length=24)
    snapshot: str

class VisualNode(Strict):
    id: str = Field(min_length=1,max_length=75,pattern=r'^[A-Za-z0-9_-]+$')
    title: str = Field(min_length=1,max_length=200)
    parents: list[str] = Field(default_factory=list,max_length=12)
    operation: Operation
    input: InputScope | None = None
    view: View | None = None
    agentReport: Report | None = None

class NodeDraft(Strict):
    duplicate: bool = Field(default=False, description='Copia identica intenzionale, solo su richiesta esplicita e con conferma.')
    title: str = Field(min_length=1,max_length=200)
    parents: list[str] = Field(default_factory=list,max_length=12)
    operation: Operation
    input: InputScope | None = None
    view: View | None = None

class Message(Strict):
    role: Literal['user','assistant']
    text: str = Field(max_length=12000)

class Selection(Strict):
    parents: list[str] = Field(default_factory=list,max_length=12)
    input: InputScope | None = None
    label: str | None = Field(default=None,max_length=1000)

class RunRequest(Strict):
    workspace_id: str = Field(min_length=1,max_length=100)
    request_id: str = Field(min_length=1,max_length=100)
    question: str = Field(min_length=3,max_length=4000)
    nodes: list[VisualNode] = Field(max_length=100)
    selected: Selection = Field(default_factory=Selection)
    history: list[Message] = Field(default_factory=list,max_length=16)
    autonomy: Autonomy = 'autonomous'
    max_cost_usd: float = Field(default=.10,gt=0,le=5,allow_inf_nan=False)
    max_steps: int = Field(default=30,ge=4,le=60)

    @model_validator(mode='after')
    def valid(self):
        validate_graph(self.nodes)
        if not set(self.selected.parents) <= {n.id for n in self.nodes}:
            raise ValueError('Selezione non più disponibile.')
        return self

def compact(model):
    return model.model_dump(mode='json',exclude_unset=True,exclude_none=True)

def wire_node(node: VisualNode) -> dict:
    # Compact tool arguments and browser graph snapshots have different contracts.
    # A model may omit parents for a root: Pydantic supplies [], but exclude_unset
    # would remove the key again. Every visual node must expose its adjacency list.
    return {**compact(node), 'parents': list(node.parents)}

def compile_graph(nodes: list[VisualNode],target: str,page: int=1) -> GraphRequest:
    by_id={n.id:n for n in nodes}; seen=set(); visiting=set(); out=[]
    def visit(id):
        if id in visiting or id not in by_id: raise ValueError('Dipendenza mancante o ciclica.')
        if id in seen:return
        visiting.add(id); n=by_id[id]
        for p in n.parents:visit(p)
        parents=list(n.parents); scope=n.input
        def step(suffix,op,title):
            nonlocal parents
            sid=id+'~'+suffix;out.append(Node(id=sid,title=title,parents=parents,operation=Operation(**op)));parents=[sid]
        if not parents and n.operation.kind!='source':
            step('source',{'kind':'source','filters':scope.filters if scope and scope.filters else FilterSpec(),
                           'mode':(scope.mode if scope else None) or n.operation.mode},'Corpus di partenza')
        if scope:
            if scope.rectangle:step('region',{'kind':'atlas','rectangle':scope.rectangle,'layer':scope.layer or 'caption_sample'},'Regione della mappa')
            if scope.facets:step('selection',{'kind':'filter','facets':scope.facets},'Selezione del grafico')
            if scope.anchor:step('anchor',{'kind':'concept','anchor':scope.anchor,'mode':scope.mode or 'preview','exact':True,'context':True},'Concetto selezionato')
            if scope.granularity:step('units',{'kind':'units','granularity':scope.granularity,'mode':scope.mode or 'preview','context':scope.context},'Unità di analisi')
        out.append(Node(id=id,title=n.title,parents=parents,operation=n.operation));seen.add(id);visiting.remove(id)
    visit(target)
    return GraphRequest(nodes=out,target=target,page=page)

def validate_graph(nodes:list[VisualNode]):
    if len(nodes)>100 or len({n.id for n in nodes})!=len(nodes):raise ValueError('Limite o ID duplicati nel Canvas.')
    for n in nodes:
        k=n.operation.kind
        if len(set(n.parents))!=len(n.parents):raise ValueError('Genitori duplicati.')
        if k=='source' and (n.parents or (n.input and n.input.model_dump(exclude_unset=True))):raise ValueError('Sorgente: nessun genitore o stadio di input.')
        if k in ('union','intersection','difference','compare') and (len(n.parents)<2 or (n.input and n.input.model_dump(exclude_unset=True))):raise ValueError('Convergenza: almeno due genitori, senza input intermedio.')
        if k not in ('source','union','intersection','difference','compare') and len(n.parents)>1:raise ValueError('Usa una convergenza per più genitori.')
        if k=='group' and n.operation.dimension==n.operation.split:raise ValueError('Dimensioni identiche.')
        if k=='concept' and not n.operation.anchor:raise ValueError('Concetto senza riferimento reale.')
        if k=='lab' and not n.operation.run_id:raise ValueError('Laboratorio senza esecuzione.')
        if k=='similarity' and n.operation.dimension not in ('topic','cluster','party','profile'):raise ValueError('Dimensione di similarità non supportata.')
        compile_graph(nodes,n.id)

class Decision(Strict):
    action: Literal['catalog','inspect','search','read','create','update','delete','report','index_status','index_prepare','lab_estimate','lab_start','finish']
    arguments_json: str = Field(max_length=24000)
    message: str = Field(max_length=1000)

class Target(Strict):
    node_id: str
    page: int = Field(default=1,ge=1,le=100000)

class SearchArgs(Strict):
    node_id: str | None = None
    q: str = Field(min_length=1,max_length=300)
    kind: Literal['keyphrase','sentence']='keyphrase'
    mode: Mode='preview'
    global_search: bool=False

class ReadArgs(Strict):
    node_ids: list[str] = Field(min_length=1,max_length=12)
    per_party: int = Field(default=3,ge=1,le=5)

class UpdateArgs(Strict):
    node_id: str
    title: str | None = Field(default=None,min_length=1,max_length=200)
    parents: list[str] | None = Field(default=None,max_length=12)
    operation: Operation | None = None
    input: InputScope | None = None
    view: View | None = None

class ReportArgs(Strict):
    title: str = Field(min_length=1,max_length=200)
    node_ids: list[str] = Field(min_length=1,max_length=12)
    text: str = Field(min_length=1,max_length=14000)
    post_ids: list[str] = Field(default_factory=list,max_length=100)

class IndexArgs(Strict):
    index: Literal['concept_preview','concept_full','comment_saliency','caption_sample','caption_full','sentences','keyphrases','comments','comment_keyphrases']

class LabArgs(Strict):
    node_id: str
    version_id: str

class FinishArgs(Strict):
    text: str = Field(min_length=1,max_length=12000)
