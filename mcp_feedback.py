"""MCP feedback shared by stdio and Streamable HTTP."""
from collections import Counter, deque
from contextlib import suppress
import json
from pathlib import Path
from studio import dependencies

import anyio
from mcp.server.fastmcp import FastMCP
from mcp.types import CallToolResult, TextContent
from pydantic_core import to_jsonable_python


def describe(name, data):
    if name == 'list_ail':
        count = len(data['canvases'])
        return f'找到 {count} 張畫布', '用 browse_ail 查看總覽' if count else '確認授權範圍或用 plan_ail 預覽新專案'
    if name == 'read_ail':
        doc = data['document']
        return f"{len(doc['entities'])} 個節點、{len(doc['relations'])} 條關係", '比對目標與節點內容，修改前使用此 revision 預覽'
    if name == 'browse_ail':
        if 'title' in data:
            return f"{len(data['relations'])} 條相關連線", '核對節點說明與前置條件'
        return f"{len(data['folders'])} 個子資料夾、{len(data['nodes'])} 個直屬節點", '指定 folder 或 title 查看細節'
    if name == 'import_code_project':
        return f"{data['modules']} 個模組、{data['imports']} 條引用", '檢查 analyzed 和 removed，確認模組說明是否需更新'
    return f"{len(data['dependencies'])} 個節點（含 START）", '用 browse_ail 核對儲存後的架構'


def review(name, data, read):
    observation, suggestion = describe(name, data)
    state = {k: data[k] for k in ('canvas', 'revision', 'path', 'title', 'pages_updated') if k in data}
    issues = []
    status, check = 'passed', '查詢完成，範圍限已儲存資料'
    if data.get('preview') or data.get('created') is False:
        state['mode'] = 'preview'
        check = '預覽通過，未驗證寫入'
        flag = 'create=true' if name == 'plan_ail' else 'preview=false'
        suggestion = f'核對預覽和授權後，使用 {flag} 才會寫入'
    elif name in ('plan_ail', 'update_ail', 'import_code_project'):
        state['mode'] = 'write'
        check = '已回讀並驗證畫布格式與版本'
        try:
            saved = read(data['canvas'])
            if name == 'plan_ail':
                check = '已回讀並核對畫布格式與相依關係'
                if saved['document']['project'] != Path(data['canvas']).stem or dependencies(saved['document']) != data['dependencies']:
                    raise ValueError('回讀結果與規劃不同')
                state['revision'] = saved['revision']
            elif saved['revision'] != data['revision']:
                raise ValueError('回讀版本不同')
        except Exception as exc:
            status, check = 'failed', '寫入後無法確認成果'
            issues.append(str(exc))
            suggestion = '先用 read_ail 比對磁碟內容，避免重複寫入'
    else:
        state['mode'] = 'read'
    if data.get('removed'):
        issues.append(f"來源已移除 {len(data['removed'])} 個模組，請檢查保留的說明")
    return dict(action=name, observation=observation, state=state,
                verification=dict(status=status, evidence=check), feedback=issues, suggestion=suggestion)


def failure(name, exc):
    error = str(exc)
    suggestion = '核對參數及授權範圍，重試前確認磁碟現況'
    if 'revision' in error.lower() or '已變更' in error:
        suggestion = '用 read_ail 重讀，合併差異後以最新 expected_revision 重新預覽'
    elif '--source' in error:
        suggestion = '設定允許分析的 --source 目錄並重新連線'
    elif '循環' in error:
        suggestion = '移除造成循環的 after 相依後再預覽'
    return dict(action=name, observation='工具執行失敗', state={'mode':'unconfirmed'},
                verification=dict(status='failed', evidence='未確認成果'),
                feedback=[error], suggestion=suggestion)


class FeedbackServer(FastMCP):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.recent = deque(maxlen=20)
        self.counts = Counter()

    async def call_tool(self, name, arguments):
        ctx = self.get_context()

        async def progress(step, message):
            if getattr(ctx, "_request_context", None) is not None:
                # A lost notification must not turn a committed write into a retry.
                with suppress(anyio.BrokenResourceError, anyio.ClosedResourceError):
                    await ctx.report_progress(step, 3, f'{name} · {message}')

        await progress(0, '開始')
        data = {}
        try:
            await progress(1, '檢查參數並執行')
            # Keep the validated Python result until both MCP representations are ready.
            data = await self._tool_manager.call_tool(name, arguments, context=ctx, convert_result=False)
            await progress(2, '核對成果')
            report = await anyio.to_thread.run_sync(review, name, data, self.read_saved)
        except Exception as exc:
            report = failure(name, exc)
        failed = report['verification']['status'] == 'failed'
        self.counts['failed' if failed else 'passed'] += 1
        # Validation errors can echo caller input. Keep them out of shared history.
        if not failed:
            self.counts[report['state']['mode']] += 1
        self.recent.append({**report, 'feedback': ['詳細錯誤見原始回應']} if failed else report)
        payload = to_jsonable_python({**data, 'reflection': report})
        await progress(3, '未通過' if failed else '完成')
        return CallToolResult(isError=failed, structuredContent=payload,
                              content=[TextContent(type='text', text=json.dumps(payload, ensure_ascii=False))])
