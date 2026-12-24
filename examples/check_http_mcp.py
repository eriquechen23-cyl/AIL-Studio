"""Native Streamable HTTP integration against a disposable project directory."""
import asyncio
from check_feedback import check_feedback
from dataclasses import replace
from datetime import datetime, timedelta, timezone
import json
from ipaddress import ip_address
from pathlib import Path
import socket
import sys
import ssl
from tempfile import TemporaryDirectory
from time import monotonic, sleep

import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
from http_mcp import HTTPService, HTTPSettings, load, new_token, save


def wait_for(service,status):
    deadline=monotonic()+12
    while monotonic()<deadline:
        state,error=service.status
        if state==status:return error
        if error:raise AssertionError(error)
        sleep(.03)
    raise AssertionError(service.status)


def free_port():
    with socket.socket() as listener:
        listener.bind(('127.0.0.1',0))
        return listener.getsockname()[1]


def check_tls(base,root):
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.x509.oid import NameOID

    key=ec.generate_private_key(ec.SECP256R1())
    subject=x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,'AIL disposable TLS check')])
    now=datetime.now(timezone.utc)
    cert=(x509.CertificateBuilder().subject_name(subject).issuer_name(subject).public_key(key.public_key())
          .serial_number(x509.random_serial_number()).not_valid_before(now-timedelta(minutes=1))
          .not_valid_after(now+timedelta(minutes=5))
          .add_extension(x509.SubjectAlternativeName([x509.IPAddress(ip_address('127.0.0.1'))]),critical=False)
          .sign(key,hashes.SHA256()))
    pem=base/'certificate.pem'
    private=base/'key.pem'
    pem.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    private.write_bytes(key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,
                                          serialization.NoEncryption()))
    context=ssl.create_default_context(cafile=str(pem))
    service=HTTPService()
    settings=HTTPSettings(enabled=True,port=free_port(),certificate=str(pem),private_key=str(private))
    try:
        service.start(settings,root)
        wait_for(service,'執行中')
        with httpx.Client(verify=context,trust_env=False,timeout=5) as client:
            reply=client.post(settings.url,headers={'Accept':'application/json, text/event-stream'},
                              json={'jsonrpc':'2.0','id':1,'method':'ping'})
            assert reply.status_code==200 and any(
                json.loads(line[5:]).get('result') == {} for line in reply.iter_lines() if line.startswith('data:'))
    finally:
        service.stop()
        if service.thread:service.thread.join(12)
    print('Direct HTTPS verified using a temporary trusted PEM certificate')


async def use_tools(url,token,private,shared):
    async with httpx.AsyncClient(headers={'Authorization':f'Bearer {token}'},trust_env=False) as http:
        async with streamable_http_client(url,http_client=http) as (rx,tx,_):
            async with ClientSession(rx,tx) as client:
                await client.initialize()
                await check_feedback(client)
                tools=await client.list_tools()
                assert {tool.name for tool in tools.tools}=={
                    'plan_ail','list_ail','read_ail','browse_ail','update_ail','import_code_project'}

                async def call(tool,**arguments):
                    reply=await client.call_tool(tool,arguments)
                    assert not reply.isError,reply.content
                    return reply.structuredContent or json.loads(reply.content[0].text)

                assert (await call('import_code_project',project='Code'))['preview']
                assert (await client.call_tool('read_ail',{'canvas':str(private)})).isError
                assert (await call('read_ail',canvas=str(shared)))['document']['project']=='Shared'
                generated=await call('plan_ail',project='HTTP Test',summary='Integration',
                                     nodes=[dict(title='Step',description='Check')],create=True)
                canvas=generated['canvas']
                assert any(Path(path).samefile(canvas) for path in (await call('list_ail'))['canvases'])
                view=await call('browse_ail',canvas=canvas)
                updated=await call('update_ail',canvas=canvas,expected_revision=view['revision'],
                                   changes=[],summary='Edited over HTTP')
                document=await call('read_ail',canvas=canvas)
                assert document['revision']==updated['revision']
                assert document['document']['summary']=='Edited over HTTP'


def main(base):
    from studio import project
    root=base/'projects'
    source=base/'source'
    source.mkdir()
    (source/'demo.py').write_text('def demo(): pass\n',encoding='utf8')
    shared=base/'shared.ail'
    shared.write_text(json.dumps(project('Shared')),encoding='utf8')
    private=base/'private.ail'
    private.write_bytes(shared.read_bytes())
    settings=HTTPSettings(enabled=True,port=free_port(),endpoint='/custom/mcp',
                          token=new_token(),allowlist='127.0.0.1/32',canvas=str(shared),source=str(source))
    file=base/'config.json'
    save(settings,file)
    assert load(file)==settings
    for invalid in (replace(settings,host='192.0.2.77'),
                    replace(settings,host='192.0.2.77',allow_remote=True,token=''),
                    replace(settings,allow_remote=True,public_url='https://example.test/custom/mcp',token='')):
        try:invalid.checked()
        except ValueError:pass
        else:raise AssertionError('Unsafe setting was accepted')

    service=HTTPService()
    competing=HTTPService()
    try:
        service.start(settings,root)
        wait_for(service,'執行中')
        competing.start(settings,root)
        occupied=wait_for(competing,'啟動失敗')
        assert occupied[0].startswith('Port ') and occupied[1]==str(settings.port),occupied
        with httpx.Client(trust_env=False,timeout=5) as client:
            assert client.get(settings.url).status_code==401
            assert client.get(settings.url,headers={'Authorization':'Bearer wrong'}).status_code==401
            headers={'Authorization':f'Bearer {settings.token}'}
            assert client.get(settings.url,headers={**headers,'Host':'untrusted.example'}).status_code==421
            assert client.get(settings.url,headers={**headers,'Origin':'https://untrusted.example'}).status_code==403
            assert client.get(settings.url+'/missing',headers=headers).status_code==404
        asyncio.run(use_tools(settings.url,settings.token,private,shared))
        assert any('401' in line for line in service.logs())
        assert all(settings.token not in line for line in service.logs())
        service.stop()
        wait_for(service,'已停止')

        # Restart on the same port, using the socket peer rather than forwarded headers.
        service.start(replace(settings,allowlist='192.0.2.7'),root)
        wait_for(service,'執行中')
        with httpx.Client(trust_env=False,timeout=5) as client:
            denied=client.get(settings.url,headers={**headers,'X-Forwarded-For':'192.0.2.7'})
            assert denied.status_code==403,denied
        service.stop()
        wait_for(service,'已停止')

        # After stopping, an unrelated process can acquire the listening port.
        with socket.socket() as released:
            if sys.platform=='win32':released.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
            else:released.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
            released.bind((settings.host,settings.port))

        proxy=replace(settings,allow_remote=True,public_url='https://ail.example.test/custom/mcp')
        service.start(proxy,root)
        wait_for(service,'執行中')
        with httpx.Client(trust_env=False,timeout=5) as client:
            reply=client.post(settings.url,headers={**headers,'Host':'ail.example.test',
                                                     'Accept':'application/json, text/event-stream'},
                              json={'jsonrpc':'2.0','id':1,'method':'ping'})
            assert reply.status_code==200 and any(
                json.loads(line[5:]).get('result') == {} for line in reply.iter_lines() if line.startswith('data:'))
    finally:
        for entry in (competing,service):
            entry.stop()
            if entry.thread:
                entry.thread.join(12)
                assert not entry.thread.is_alive()
    print('HTTP tools, scope, Bearer, Host and Origin checks, IP allowlist, logs and port release verified')
    check_tls(base,root)


if __name__=='__main__':
    with TemporaryDirectory() as tmp:
        main(Path(tmp))
