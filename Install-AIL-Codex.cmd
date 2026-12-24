@echo off
setlocal
where codex >nul 2>&1 || goto failed
call codex plugin marketplace add "%~dp0codex-local" || goto failed
call codex plugin add ail-studio@ail-local || goto failed
if not exist "%~dp0AIL-Studio.exe" goto manual
call codex mcp get ail-studio >nul 2>&1 && goto manual
call codex mcp add ail-studio -- "%~dp0AIL-Studio.exe" --mcp || goto failed
echo Installed AIL Studio plugin and MCP. Restart Codex.
goto done
:manual
echo Plugin installed. Check your MCP settings using the MCP button in AIL Studio.
:done
if /i not "%~1"=="--quiet" pause
exit /b 0
:failed
echo Setup incomplete. Check Codex CLI and the messages above.
if /i not "%~1"=="--quiet" pause
exit /b 1
