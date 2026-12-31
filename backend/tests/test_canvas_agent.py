"""Tool-loop tests with a scripted model; no OpenAI calls."""
import json
import time

import pytest
from fastapi.testclient import TestClient
from observatory.analyst.service import AnalystService
from observatory.llm import Completion, Prices
from observatory.main import create_app
from observatory.semantic.ledger import Ledger
from observatory.investigation.agent_models import RunRequest, VisualNode, validate_graph
from observatory.investigation.engine import Operation

class Scripted:
    def __init__(self, actions):
        self.actions=iter(actions)
        self.calls=0
    def complete(self,instructions,payload,max_output_tokens,name,schema,effort="none"):
        self.calls+=1
        action,args=next(self.actions)(json.loads(payload))
        return Completion(json.dumps(dict(action=action,arguments_json=json.dumps(args),message=action)),input_tokens=100,output_tokens=20)

def action(name,**args):
    return lambda ctx:(name,args)

def node(ctx,title):
    return next(n['id'] for n in ctx['canvas'] if n['title']==title)

def create(title,kind,**kwargs):
    return action('create',title=title,parents=[],operation=dict(kind=kind,**kwargs))

def build(engine,database,script,budget=1.):
    model=Scripted(script)
    app=create_app(engine=engine,database=database)
    app.state.analyst=AnalystService(database,model,Ledger(database,budget,purposes=('analyst',)),Prices(input=1.,cached_input=.1,cache_write=1.25,output=4.),'test',app.state.lab)
    return TestClient(app),model

def start(client,**kwargs):
    return client.post('/api/v1/investigation/agent/runs',json=dict(workspace_id='w',request_id='r',question='Indaga sul corpus',nodes=[],max_cost_usd=1.,**kwargs))

def wait(client,id,states=('completed','error','stopped')):
    for _ in range(500):
        r=client.get('/api/v1/investigation/agent/runs/'+id).json()
        if r['state'] in states:return r
        time.sleep(.025)
    pytest.fail('timeout '+str(r))

def test_adaptive_branching_and_report(engine,database):
    script=[
        action('catalog'),
        create('Corpus','source'),
        lambda c:('create',dict(title='Partiti',parents=[node(c,'Corpus')],operation=dict(kind='group',dimension='party',split='hate'),view='heatmap')),
        lambda c:('create',dict(title='A',parents=[node(c,'Partiti')],operation=dict(kind='filter',facets=[dict(dimension='party',values=['Partito A'])]))),
        lambda c:('create',dict(title='B',parents=[node(c,'Partiti')],operation=dict(kind='filter',facets=[dict(dimension='party',values=['Partito B'])]))),
        lambda c:('create',dict(title='Confronto',parents=[node(c,'A'),node(c,'B')],operation=dict(kind='compare'),view='bar')),
        lambda c:('read',dict(node_ids=[node(c,'A'),node(c,'B')],per_party=1)),
        lambda c:('report',dict(title='Sintesi',node_ids=[node(c,'A'),node(c,'B')],text='Sintesi qualitativa non rappresentativa.',post_ids=[e['post_id'] for e in c['recent_tools'][-1]['result']['samples']])),
        action('finish',text='Fatto.'),
    ]
    client,model=build(engine,database,script)
    response=start(client);assert response.status_code==202,response.text
    id=response.json()['id'];r=wait(client,id)
    assert r['state']=='completed',r
    assert not [e for e in r['events'] if e['kind']=='tool_error'],r
    patches=[e for e in r['events'] if e['kind']=='patch']
    assert len(patches)==6
    assert patches[0]['result']['posts']==4
    assert patches[2]['result']['posts']>0 and patches[3]['result']['posts']>0
    assert len(patches[-2]['node']['parents'])==2
    assert patches[-1]['node']['agentReport']['post_ids']
    assert client.get('/api/v1/investigation/agent/lookup?workspace_id=w&request_id=r').json()['id']==id
    assert client.get('/api/v1/investigation/agent/runs/'+id+'?after='+str(r['cursor'])).json()['events']==[]
    assert model.calls==len(script)

def test_approval_and_stop(engine,database):
    client,model=build(engine,database,[create('Corpus','source')])
    id=start(client,autonomy='assisted').json()['id']
    r=wait(client,id,('waiting_approval',))
    assert not [e for e in r['events'] if e['kind']=='patch']
    client.post('/api/v1/investigation/agent/runs/'+id+'/stop',json={})
    assert wait(client,id)['state']=='stopped'

def test_budget_blocks_provider(engine,database):
    client,model=build(engine,database,[],budget=0.)
    assert start(client).status_code==503
    assert model.calls==0

def test_cycle_rejected():
    with pytest.raises(ValueError):
        validate_graph([VisualNode(id='a',title='a',parents=['b'],operation=Operation(kind='filter')),VisualNode(id='b',title='b',parents=['a'],operation=Operation(kind='filter'))])

def test_agent_semantic_search_and_cell_selection(engine,database,tmp_path):
    from test_concepts import write, vector
    from observatory.corpus.sources import LocalSource
    from observatory.semantic.concepts import ConceptIndex, MODEL, DATASET_VERSION
    phrases=write(tmp_path/'phrases-agent.parquet',[
        dict(post__id='new',keyphrases_keyphrase='Lavoro',keyphrases_embedding=vector(1),embedding_model=MODEL,dataset_version=DATASET_VERSION),
        dict(post__id='b1',keyphrases_keyphrase='Lavoratori',keyphrases_embedding=vector(.9,.2),embedding_model=MODEL,dataset_version=DATASET_VERSION),
    ])
    sentences=write(tmp_path/'sentences-agent.parquet',[
        dict(post__id='new',embeddings_sentences_sentence='Il lavoro in città',embeddings_sentences_embedding=vector(1),embeddings_sentences_sentence_idx=0,embedding_model=MODEL,dataset_version=DATASET_VERSION),
        dict(post__id='b1',embeddings_sentences_sentence='Tutela del lavoro',embeddings_sentences_embedding=vector(.9,.1),embeddings_sentences_sentence_idx=0,embedding_model=MODEL,dataset_version=DATASET_VERSION),
    ])
    core={}
    for kind in ('sentiment','hate_speech'):
        core[f'post_{kind}_saliency']=[write(tmp_path/f'agent-{kind}.parquet',[{'post__id':'new',f'{kind}_saliency_term':'lavoro',f'{kind}_saliency_score':.2,'dataset_version':DATASET_VERSION}])]
    engine.core=LocalSource(core,revision='agent-core')
    engine.embeddings=LocalSource({'post_keyphrase_embeddings':[phrases],'post_sentence_embeddings':[sentences]},revision='agent-emb')
    index=ConceptIndex(tmp_path,True);index.build(engine);index.state='ready'
    script=[
        action('search',q='Lavoro',kind='keyphrase'),
        lambda c:('create',dict(title='Concetto',parents=[],operation=dict(kind='concept',anchor=c['recent_tools'][-1]['result'][0]['id'],threshold=.7),view='concept')),
        lambda c:('create',dict(title='Frasi',parents=[node(c,'Concetto')],operation=dict(kind='units',granularity='sentence'),view='table')),
        lambda c:('create',dict(title='Autori',parents=[node(c,'Frasi')],operation=dict(kind='group',dimension='party',split='hate'),view='heatmap')),
        lambda c:('create',dict(title='Cella',parents=[node(c,'Autori')],input=dict(facets=c['recent_tools'][-1]['result']['rows'][0]['facets']),operation=dict(kind='group',dimension='profile'))),
        lambda c:('read',dict(node_ids=[node(c,'Cella')],per_party=1)),
        action('finish',text='Fatto.'),
    ]
    client,_=build(engine,database,script)
    client.app.state.concepts['preview']=index
    id=start(client).json()['id'];r=wait(client,id)
    assert r['state']=='completed',r
    assert not [e for e in r['events'] if e['kind']=='tool_error'],r
    patches=[e for e in r['events'] if e['kind']=='patch']
    assert patches[0]['result']['posts']==2
    assert patches[1]['result']['unit_count']==2
    assert patches[3]['result']['posts']==1

@pytest.mark.parametrize("bad", [
    Completion("",100,2200,status="incomplete",incomplete_reason="max_output_tokens"),
    Completion("",100,5,status="completed"),
    Completion("null",100,5,status="completed"),
    Completion('{"action":"create"',100,5,status="completed"),
])
def test_agent_recovers_once_from_invalid_billed_response(engine,database,bad):
    class Recovering:
        def __init__(self):self.limits=[]
        def complete(self,instructions,payload,max_output_tokens,name,schema,effort="none"):
            self.limits.append(max_output_tokens)
            if len(self.limits)==1:return bad
            action,args=("create",dict(title="Immigrazione",parents=[],operation=dict(kind="source",filters=dict(q="clima")))) if len(self.limits)==2 else ("finish",dict(text="Fatto"))
            return Completion(json.dumps(dict(action=action,arguments_json=json.dumps(args),message=action)),100,20,status="completed")
    client,_=build(engine,database,[])
    model=Recovering();client.app.state.analyst.client=model
    r=wait(client,start(client).json()["id"])
    assert r["state"]=="completed",r
    assert len([e for e in r["events"] if e["kind"]=="patch"])==1
    assert model.limits[1]>model.limits[0]
    assert len(model.limits)==3
    assert r["cost_usd"]==pytest.approx(client.app.state.analyst.ledger.spent(),abs=1e-7)

@pytest.mark.parametrize("bad,expected_calls", [
    (Completion("",100,5,status="completed",refused=True),1),
    (Completion("",100,2200,status="incomplete",incomplete_reason="content_filter"),1),
    (Completion("",100,5,status="failed"),1),
    (Completion("",100,5,status="completed"),2),
])
def test_agent_bad_provider_terminates_without_inventing_nodes(engine,database,bad,expected_calls):
    class BadModel:
        calls=0
        def complete(self,*args,**kwargs):self.calls+=1;return bad
    client,_=build(engine,database,[])
    model=BadModel();client.app.state.analyst.client=model
    r=wait(client,start(client).json()["id"])
    assert r["state"]=="error",r
    assert not [e for e in r["events"] if e["kind"]=="patch"]
    assert model.calls==expected_calls
    assert "validation error" not in r["events"][-1]["message"]
    assert r["cost_usd"]==pytest.approx(client.app.state.analyst.ledger.spent(),abs=1e-7)

def test_agent_recovery_respects_budget(engine,database):
    class Empty:
        calls=0
        def complete(self,*args,**kwargs):
            self.calls+=1
            return Completion("",100,5,status="completed")
    client,_=build(engine,database,[])
    model=Empty();client.app.state.analyst.client=model
    response=client.post('/api/v1/investigation/agent/runs',json=dict(workspace_id='w',request_id='r',question='Recupera post sull’immigrazione',nodes=[],max_cost_usd=.035))
    r=wait(client,response.json()["id"])
    assert r["state"]=="error" and model.calls==1
    assert "spesa" in r["events"][-1]["message"].lower()
    assert r["cost_usd"]==pytest.approx(client.app.state.analyst.ledger.spent(),abs=1e-7)

@pytest.mark.parametrize("kind",["uncertain","not_billed"])
def test_agent_does_not_retry_provider_rejection_or_unknown_billing(engine,database,kind):
    from observatory.semantic.provider import Uncertain,NotBilled
    class Failed:
        calls=0
        def complete(self,*args,**kwargs):
            self.calls+=1
            raise Uncertain("timeout") if kind=="uncertain" else NotBilled("quota")
    client,_=build(engine,database,[])
    model=Failed();client.app.state.analyst.client=model
    r=wait(client,start(client).json()["id"])
    assert r["state"]=="error" and model.calls==1
    assert not [e for e in r["events"] if e["kind"]=="patch"]
    assert r["cost_usd"]==pytest.approx(client.app.state.analyst.ledger.spent(),abs=1e-7)

def test_corpus_loading_prevents_paid_start(engine,database,monkeypatch):
    client,model=build(engine,database,[])
    engine.stages["posts"].state="loading"
    monkeypatch.setattr(engine,"start",lambda **kwargs:None)
    r=start(client)
    assert r.status_code==503 and r.json()["code"]=="corpus_loading"
    assert model.calls==0
    r=client.post('/api/v1/investigation/evaluate',json={'nodes':[{'id':'root','title':'Corpus','parents':[],'operation':{'kind':'source'}}],'target':'root'})
    assert r.status_code==503 and r.json()["stage"]=="posts"

def test_native_responses_tool_loop_creates_real_nodes_despite_empty_output_text(engine,database):
    """The actual OpenAI adapter reads function_call items, not output_text."""
    from types import SimpleNamespace
    from unittest.mock import Mock
    from observatory.llm import OpenAIStructured
    from observatory.investigation.agent import NATIVE_TOOLS
    client,_=build(engine,database,[])
    provider=OpenAIStructured.__new__(OpenAIStructured)
    provider.model="gpt-6-luna"
    calls=[]
    def create_response(**kwargs):
        calls.append(kwargs)
        ctx=json.loads(kwargs["input"])
        assert kwargs["tool_choice"]=="required"
        assert kwargs["tools"]==NATIVE_TOOLS
        assert kwargs["parallel_tool_calls"] is False
        assert "text" not in kwargs
        assert "arguments_json è un oggetto" not in kwargs["instructions"]
        if not ctx["canvas"]:
            name,args="create",dict(title="Clima",operation=dict(kind="source",filters=dict(q="clima")))
        elif len(ctx["canvas"])==1:
            name,args="create",dict(title="Post",parents=[ctx["canvas"][0]["id"]],operation=dict(kind="units",granularity="post"),view="table")
        else:
            name,args="finish",dict(text="Post recuperati.")
        return SimpleNamespace(status="completed",incomplete_details=None,output_text="",
            output=[SimpleNamespace(type="reasoning"),SimpleNamespace(type="function_call",name=name,arguments=json.dumps(args))],
            usage=SimpleNamespace(input_tokens=100,output_tokens=25,input_tokens_details=None))
    provider._client=SimpleNamespace(responses=SimpleNamespace(create=Mock(side_effect=create_response)))
    client.app.state.analyst.client=provider
    r=wait(client,start(client).json()["id"])
    assert r["state"]=="completed",r
    patches=[e for e in r["events"] if e["kind"]=="patch"]
    assert len(patches)==2 and patches[-1]["result"]["posts"]>0
    assert patches[0]["node"]["parents"]==[]
    assert patches[1]["node"]["parents"]==[patches[0]["node"]["id"]]
    assert patches[-1]["result"]["records"]
    assert len(calls)==3
    assert r["cost_usd"]==pytest.approx(client.app.state.analyst.ledger.spent(),abs=1e-7)

@pytest.mark.parametrize("bad_calls", [(),(('create','{}'),('delete','{}')), (('unknown','{}'),)])
def test_native_invalid_function_response_recovers_before_execution(engine,database,bad_calls):
    class Native:
        def __init__(self):self.calls=0
        def call_tool(self,*args,**kwargs):
            self.calls+=1
            if self.calls==1:
                return Completion("",100,20,status="completed",tool_calls=bad_calls)
            return Completion("",100,20,status="completed",tool_calls=(("finish",'{"text":"Fine"}'),))
    client,_=build(engine,database,[])
    model=Native();client.app.state.analyst.client=model
    r=wait(client,start(client).json()["id"])
    assert r["state"]=="completed",r
    assert model.calls==2
    assert not [e for e in r["events"] if e["kind"]=="patch"]


def test_wire_node_includes_default_adjacency_list():
    from observatory.investigation.agent_models import NodeDraft, VisualNode, compact, wire_node
    draft=NodeDraft(title="Immigrazione",operation=Operation(kind="source"))
    assert "parents" not in compact(draft)
    node=VisualNode(id="root",**compact(draft))
    assert node.parents==[]
    assert "parents" not in compact(node)
    assert wire_node(node)["parents"]==[]
    child=VisualNode(id="child",title="Frasi",parents=["root"],operation=Operation(kind="units"))
    assert wire_node(child)["parents"]==["root"]


def test_followup_reuses_existing_nodes_and_allows_distinct_chart(engine,database):
    existing=[
        dict(id='corpus',title='Clima',operation=dict(kind='source',filters=dict(q='clima'))),
        dict(id='partiti',title='Partiti',parents=['corpus'],operation=dict(kind='group',dimension='party'),view='bar'),
    ]
    script=[
        create('Riparto dal clima','source',filters=dict(q='clima')),
        lambda c:('create',dict(title='Nuovi partiti',parents=[c['recent_tools'][-1]['result']['id']],operation=dict(kind='group',dimension='party'),view='bar')),
        lambda c:('create',dict(title='Distribuzione alternativa',parents=['corpus'],operation=dict(kind='group',dimension='party'),view='pie')),
        lambda c:('create',dict(title='Tono',parents=['corpus'],operation=dict(kind='group',dimension='party',split='hate'),view='heatmap')),
        action('finish',text='Ho riutilizzato i dati e aggiunto due visualizzazioni.'),
    ]
    client,model=build(engine,database,script)
    response=client.post('/api/v1/investigation/agent/runs',json=dict(workspace_id='w',request_id='followup',
        question='Confronta anche il tono dei partiti',nodes=existing,max_cost_usd=1.))
    assert response.status_code==202,response.text
    r=wait(client,response.json()['id'])
    assert r['state']=='completed',r
    patches=[e for e in r['events'] if e['kind']=='patch']
    assert len(patches)==2
    assert {e['node']['view'] for e in patches}=={'pie','heatmap'}
    reused=[e['summary']['id'] for e in r['events'] if e['kind']=='tool_result' and e.get('summary',{}).get('reused')]
    assert reused==['corpus','partiti']
    assert model.calls==len(script)


def test_native_agent_finalizes_repeated_cycle_without_cloning(engine,database):
    class Cycling:
        def __init__(self):self.calls=0
        def call_tool(self,instructions,payload,max_output_tokens,tools,effort):
            self.calls+=1
            ctx=json.loads(payload)
            if self.calls==7:
                assert [t['name'] for t in tools]==['finish']
                assert ctx['progress']['consecutive_repeated_outcomes']==4
                name,args='finish',dict(text='Corpus disponibile, analisi ulteriore non completata.')
            elif self.calls%2:
                name,args='create',dict(title='Corpus '+str(self.calls),operation=dict(kind='source'))
            else:
                name,args='inspect',dict(node_id=ctx['canvas'][0]['id'])
            return Completion("",100,20,status="completed",tool_calls=((name,json.dumps(args)),))
    client,_=build(engine,database,[])
    model=Cycling();client.app.state.analyst.client=model
    r=wait(client,start(client).json()['id'])
    assert r['state']=='stopped',r
    assert len([e for e in r['events'] if e['kind']=='patch'])==1
    assert model.calls==7
    assert 'non completata' in r['events'][-1]['message']


def test_equivalent_input_stages_and_default_values():
    from observatory.investigation.agent_models import compile_graph
    from observatory.investigation.agent_progress import reusable_node
    a=VisualNode(id='a',title='Corpus',operation=Operation(kind='source'))
    b=VisualNode(id='b',title='Partiti',parents=['a'],operation=Operation(kind='group',dimension='party'),view='bar')
    c=VisualNode(id='c',title='Partiti (radice implicita)',operation=Operation(kind='group',dimension='party'),view='bar')
    assert reusable_node(c,[a,b],compile_graph)==b
