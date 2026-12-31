from types import SimpleNamespace
from unittest.mock import Mock
import pytest
from observatory.llm import OpenAIStructured
from observatory.semantic.provider import Uncertain

def adapter(response):
    client=OpenAIStructured.__new__(OpenAIStructured)
    client.model="test"
    client._client=SimpleNamespace(responses=SimpleNamespace(create=Mock(return_value=response)))
    return client

def response(**kwargs):
    return SimpleNamespace(**dict(dict(
        status="completed", incomplete_details=None, output=[], output_text="",
        usage=SimpleNamespace(input_tokens=42,output_tokens=2000,input_tokens_details=None),
    ),**kwargs))

def test_incomplete_response_keeps_usage_and_reason():
    c=adapter(response(status="incomplete",incomplete_details=SimpleNamespace(reason="max_output_tokens")))
    out=c.complete("i","p",2200,"action",{})
    assert out.status=="incomplete" and out.incomplete_reason=="max_output_tokens"
    assert out.text=="" and out.output_tokens==2000

def test_refusal_keeps_usage():
    c=adapter(response(output=[SimpleNamespace(type="message",content=[SimpleNamespace(type="refusal",refusal="refused")])]))
    out=c.complete("i","p",2200,"action",{})
    assert out.refused and out.output_tokens==2000

def test_no_usage_is_uncertain():
    c=adapter(response(usage=None))
    with pytest.raises(Uncertain):c.complete("i","p",2200,"action",{})

def test_native_tool_calls_do_not_depend_on_output_text():
    import json
    call=SimpleNamespace(type="function_call",name="create",arguments=json.dumps({
        "title":"Immigrazione","parents":[],"operation":{"kind":"source","filters":{"q":"immigrazione"}}
    }))
    c=adapter(response(output=[SimpleNamespace(type="reasoning"),call]))
    tools=[{"type":"function","name":"create","parameters":{"type":"object"},"strict":False}]
    out=c.call_tool("instructions","context",6000,tools)
    assert out.text==""
    assert out.tool_calls==( ("create",call.arguments), )
    assert out.output_types==("reasoning","function_call")
    request=c._client.responses.create.call_args.kwargs
    assert request["tools"]==tools and request["tool_choice"]=="required"
    assert request["parallel_tool_calls"] is False
    assert "text" not in request
