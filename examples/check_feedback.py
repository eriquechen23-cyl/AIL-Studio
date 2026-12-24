"""Protocol assertions shared by the stdio and HTTP smoke tests."""
import json


async def check_feedback(client):
    steps = []

    async def progress(value, total, message):
        assert total == 3 and 'list_ail' in message
        steps.append(value)

    reply = await client.call_tool('list_ail', {}, progress_callback=progress)
    assert steps == [0, 1, 2, 3], steps
    assert reply.structuredContent == json.loads(reply.content[0].text)
    report = reply.structuredContent['reflection']
    fields = {'action', 'observation', 'state', 'verification', 'feedback', 'suggestion'}
    assert set(report) == fields and report['verification']['status'] == 'passed'
    uri = 'ail://agent/state'
    assert uri in [str(r.uri) for r in (await client.list_resources()).resources]
    state = json.loads((await client.read_resource(uri)).contents[0].text)
    assert state['recent'][-1] == report and state['totals']['passed'] >= 1
    assert state['canvases'] == reply.structuredContent['canvases']
    assert 'reflect_ail' in [p.name for p in (await client.list_prompts()).prompts]
    prompt = await client.get_prompt('reflect_ail', {'goal': '驗收測試'})
    template = prompt.messages[0].content.text
    assert '驗收測試' in template and all(k.title() in template for k in fields)
    failed = await client.call_tool('read_ail', {})
    assert failed.isError and failed.structuredContent['reflection']['feedback']
    state = json.loads((await client.read_resource(uri)).contents[0].text)
    assert state['totals']['failed'] >= 1
    assert state['recent'][-1]['feedback'] == ['詳細錯誤見原始回應']
