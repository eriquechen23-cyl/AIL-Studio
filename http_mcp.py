"""Settings and lifecycle for the desktop's native Streamable HTTP server."""
from collections import deque
from dataclasses import asdict, dataclass, replace
from datetime import datetime
from hmac import compare_digest
from ipaddress import ip_address, ip_network
from pathlib import Path
from tempfile import NamedTemporaryFile
from threading import Lock, Thread
from urllib.parse import urlsplit
import json
import os
import re
import secrets
import socket


SETTINGS_PATH = Path.home()/'.ail-studio'/'http-mcp.json'


@dataclass(frozen=True)
class HTTPSettings:
    enabled: bool = False
    auto_start: bool = False
    allow_remote: bool = False
    host: str = '127.0.0.1'
    port: int = 8000
    endpoint: str = '/mcp'
    token: str = ''
    allowlist: str = ''
    public_url: str = ''
    certificate: str = ''
    private_key: str = ''
    canvas: str = ''
    source: str = ''

    @property
    def url(self):
        address = f'[{self.host}]' if ':' in self.host else self.host
        scheme = 'https' if self.certificate else 'http'
        return self.public_url or f'{scheme}://{address}:{self.port}{self.endpoint}'

    def networks(self):
        return tuple(ip_network(value, strict=False) for value in re.split(r'[\s,;]+', self.allowlist.strip()) if value)

    def checked(self):
        try:
            address = ip_address(self.host)
        except ValueError:
            raise ValueError('請選擇有效的本機 IP。') from None
        if address.is_unspecified or address.is_multicast or getattr(address,'scope_id',None):
            raise ValueError('請選擇有效的本機 IP。')
        if not address.is_loopback and not self.allow_remote:
            raise ValueError('使用非 localhost 位址時，請明確允許遠端連線。')
        if type(self.port) is not int or not 1 <= self.port <= 65535:
            raise ValueError('Port 必須介於 1 至 65535。')
        if not re.fullmatch(r'(/[A-Za-z0-9_~-][A-Za-z0-9._~-]*)+', self.endpoint):
            raise ValueError('請輸入有效端點，例如 /mcp。')
        if self.token and not re.fullmatch(r'[A-Za-z0-9._~+/=-]+',self.token):
            raise ValueError('Bearer Token 含有不支援的字元。')
        if (not address.is_loopback or self.public_url) and len(self.token)<24:
            raise ValueError('遠端連線需要至少 24 字元的 Bearer Token。')
        if self.public_url:
            if not self.allow_remote:
                raise ValueError('使用反向代理時，請明確允許遠端連線。')
            url=urlsplit(self.public_url)
            if (not address.is_loopback or url.scheme!='https' or not url.hostname or url.username
                or url.password or url.query or url.fragment or url.path!=self.endpoint
                or not re.fullmatch(r'[A-Za-z0-9.\-:\[\]]+',url.netloc)):
                raise ValueError('反向代理需使用 localhost 與含相同端點的 HTTPS 公開網址。')
            try:url.port
            except ValueError:
                raise ValueError('反向代理需使用 localhost 與含相同端點的 HTTPS 公開網址。') from None
        if bool(self.certificate) != bool(self.private_key):
            raise ValueError('HTTPS 憑證與私鑰必須一起設定。')
        try:self.networks()
        except ValueError:
            raise ValueError('白名單需要有效的 IP 或 CIDR。') from None
        return replace(self,host=str(address))

    def validate_files(self):
        for value in (self.certificate,self.private_key,self.canvas):
            if value and not Path(value).is_file():raise ValueError('找不到指定的檔案。')
        if self.canvas and Path(self.canvas).resolve().suffix.lower()!='.ail':
            raise ValueError('請選擇 .ail 檔案')
        if self.source and not Path(self.source).is_dir():
            raise ValueError('找不到指定的目錄。')


def load(path=None):
    try:
        data=json.loads((path or SETTINGS_PATH).read_text(encoding='utf8'))
        defaults=asdict(HTTPSettings())
        if not isinstance(data,dict):return HTTPSettings()
        if any(type(data[key]) is not type(value) for key,value in defaults.items() if key in data):
            return HTTPSettings()
        return HTTPSettings(**{key:data[key] for key in defaults if key in data}).checked()
    except (OSError,ValueError,TypeError):
        return HTTPSettings()


def save(settings,path=None):
    path=path or SETTINGS_PATH
    path.parent.mkdir(parents=True,exist_ok=True)
    with NamedTemporaryFile(mode='w',encoding='utf8',dir=path.parent,delete=False) as output:
        tmp=Path(output.name)
        try:
            json.dump(asdict(settings),output,indent=2)
        except BaseException:
            output.close()
            tmp.unlink(missing_ok=True)
            raise
    try:os.replace(tmp,path)
    finally:tmp.unlink(missing_ok=True)


def local_addresses():
    values={'127.0.0.1','::1'}
    addresses=(windows_addresses() if os.name=='nt'
               else (info[4][0] for info in socket.getaddrinfo(socket.gethostname(),None,type=socket.SOCK_STREAM)))
    for value in addresses:
        address=ip_address(value.split('%',1)[0])
        if not (address.is_loopback or address.is_link_local or address.is_unspecified or address.is_multicast):
            values.add(str(address))
    return sorted(values,key=lambda value:(value not in ('127.0.0.1','::1'),ip_address(value).version,value))


def windows_addresses():
    """Read unicast addresses from the Windows IP Helper API."""
    import ctypes as c

    class SocketAddress(c.Structure):
        _fields_=[('address',c.c_void_p),('length',c.c_int)]

    class Unicast(c.Structure):pass
    Unicast._fields_=[('alignment',c.c_uint64),('next',c.POINTER(Unicast)),('socket',SocketAddress)]

    class Adapter(c.Structure):pass
    Adapter._fields_=[('alignment',c.c_uint64),('next',c.POINTER(Adapter)),
                      ('name',c.c_void_p),('first_unicast',c.POINTER(Unicast))]

    get_addresses=c.windll.iphlpapi.GetAdaptersAddresses
    get_addresses.argtypes=[c.c_ulong,c.c_ulong,c.c_void_p,c.c_void_p,c.POINTER(c.c_ulong)]
    get_addresses.restype=c.c_ulong
    size=c.c_ulong(15000)
    for _ in range(3):
        buffer=c.create_string_buffer(size.value)
        # Skip anycast, multicast and DNS server records.
        result=get_addresses(socket.AF_UNSPEC,0x02|0x04|0x08,None,buffer,c.byref(size))
        if result!=111:break  # ERROR_BUFFER_OVERFLOW
    if result==232:return  # ERROR_NO_DATA
    if result:raise c.WinError(result)

    adapter=c.cast(buffer,c.POINTER(Adapter))
    while adapter:
        unicast=adapter.contents.first_unicast
        while unicast:
            address=unicast.contents.socket
            if address.address and address.length>=2:
                raw=c.string_at(address.address,address.length)
                family=int.from_bytes(raw[:2],'little')
                if family==socket.AF_INET and len(raw)>=8:
                    yield socket.inet_ntop(family,raw[4:8])
                elif family==socket.AF_INET6 and len(raw)>=24:
                    yield socket.inet_ntop(family,raw[8:24])
            unicast=unicast.contents.next
        adapter=adapter.contents.next


def new_token():
    return secrets.token_urlsafe(32)


class RequestPolicy:
    """Authorize every request before routing or inspecting its payload."""
    def __init__(self,app,settings,hosts,origins,record):
        self.app=app
        self.hosts=hosts
        self.origins=origins
        self.networks=settings.networks()
        self.token=settings.token.encode('ascii')
        self.record=record

    async def __call__(self,scope,receive,send):
        if scope['type']!='http':
            return await self.app(scope,receive,send)
        from starlette.datastructures import Headers
        from starlette.responses import PlainTextResponse

        headers=Headers(scope=scope)
        peer=scope.get('client')
        try:address=ip_address(peer[0].split('%',1)[0]) if peer else None
        except ValueError:address=None
        method=scope['method'] if scope['method'] in ('GET','POST','DELETE','HEAD','OPTIONS') else 'HTTP'
        response=None
        if headers.get('host','').lower() not in self.hosts:
            response=PlainTextResponse('Invalid Host',421)
        elif 'origin' in headers and headers['origin'].lower() not in self.origins:
            response=PlainTextResponse('Origin not allowed',403)
        elif address is None or (self.networks and not any(address in network for network in self.networks)):
            response=PlainTextResponse('Source IP not allowed',403)
        elif self.token:
            auth=headers.getlist('authorization')
            scheme,_,token=auth[0].partition(' ') if len(auth)==1 else ('','','')
            if scheme.lower()!='bearer' or not compare_digest(token.encode('latin-1'),self.token):
                response=PlainTextResponse('Unauthorized',401,headers={'WWW-Authenticate':'Bearer'})

        async def log_response(message):
            if message['type']=='http.response.start':
                self.record(f'{address or "-"}  {method}  {message["status"]}')
            await send(message)

        await (response if response is not None else self.app)(scope,receive,log_response)


def authorities(settings):
    host=f'[{settings.host}]' if ':' in settings.host else settings.host
    names={host}
    if ip_address(settings.host).is_loopback:names.add('localhost')
    hosts={authority for name in names for authority in (name,f'{name}:{settings.port}')}
    scheme='https' if settings.certificate else 'http'
    origins={f'{scheme}://{authority}' for authority in hosts}
    if settings.public_url:
        public=urlsplit(settings.public_url)
        hosts.add(public.netloc.lower())
        origins.add('https://'+public.netloc.lower())
    return hosts,origins


class HTTPService:
    def __init__(self):
        self.thread=None
        self.server=None
        self.settings=None
        self._stopping=False
        self._error=None
        self._lock=Lock()
        self._logs=deque(maxlen=250)

    def record(self,message):
        with self._lock:self._logs.append(f'{datetime.now():%H:%M:%S}  {message}')

    def logs(self):
        with self._lock:return tuple(self._logs)

    @property
    def status(self):
        if self.thread and self.thread.is_alive():
            if self._stopping:return '正在停止',None
            if self.server and self.server.started:return '執行中',None
            return '正在啟動',None
        return ('啟動失敗',self._error) if self._error else ('已停止',None)

    def start(self,settings,projects=None):
        if self.thread and self.thread.is_alive():raise ValueError('請先停止目前的 HTTP 伺服器。')
        settings=settings.checked()
        if not settings.enabled:raise ValueError('請先啟用 HTTP MCP 伺服器。')
        self._stopping=False
        self._error=None
        self.server=None
        self.settings=settings
        self.thread=Thread(target=self._run,args=(settings,projects),name='AIL HTTP MCP')
        self.thread.start()

    def stop(self):
        self._stopping=True
        if self.server:self.server.should_exit=True

    def _run(self,settings,projects):
        try:
            self._serve(settings,projects)
        except (Exception,SystemExit) as ex:
            if not self._stopping:
                self._error=('無法啟動 HTTP MCP 伺服器。',str(ex).replace(settings.token,'[redacted]')
                             if settings.token else str(ex))
        finally:
            self.record('Server stopped' if self._error is None else 'Server startup failed')

    def _serve(self,settings,projects):
        import uvicorn
        from mcp.server.transport_security import TransportSecuritySettings
        from ail_mcp import AccessScope, ROOT, make_server

        settings.validate_files()
        hosts,origins=authorities(settings)
        access=AccessScope(projects or ROOT,
                           Path(settings.canvas).resolve() if settings.canvas else None,
                           Path(settings.source).resolve() if settings.source else None)
        mcp=make_server(access,streamable_http_path=settings.endpoint,json_response=False,stateless_http=True,
                        transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=True,
                                                                     allowed_hosts=sorted(hosts),
                                                                     allowed_origins=sorted(origins)))
        app=RequestPolicy(mcp.streamable_http_app(),settings,hosts,origins,self.record)
        family=socket.AF_INET6 if ':' in settings.host else socket.AF_INET
        with socket.socket(family,socket.SOCK_STREAM) as listener:
            if os.name=='nt':
                listener.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
            else:
                listener.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
            try:listener.bind((settings.host,settings.port))
            except OSError as ex:
                if ex.errno in (98,10048) or getattr(ex,'winerror',None)==10048:
                    self._error=('Port 已被占用。',str(settings.port))
                    return
                if ex.errno in (13,10013):
                    self._error=('Port 已被占用或由系統保留。',str(settings.port))
                    return
                raise
            listener.setblocking(False)
            config=uvicorn.Config(app,host=settings.host,port=settings.port,loop='asyncio',http='h11',
                                  ws='none',lifespan='on',access_log=False,log_config=None,
                                  proxy_headers=False,timeout_graceful_shutdown=5,
                                  ssl_certfile=settings.certificate or None,ssl_keyfile=settings.private_key or None)
            self.server=uvicorn.Server(config)
            if self._stopping:return
            self.record(f'Listening on {settings.host}:{settings.port}')
            self.server.run(sockets=[listener])
