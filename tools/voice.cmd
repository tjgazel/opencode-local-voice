@echo off
rem Shortcut for voice_ctl.py (run "voice" with no arguments for the status). See voice_ctl.py for the commands.
"%~dp0.venv\Scripts\python.exe" "%~dp0voice_ctl.py" %*
