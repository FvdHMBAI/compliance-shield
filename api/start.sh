#!/bin/bash
# DSGVO Shield API starten
cd "$(dirname "$0")"
exec uvicorn server:app --host 127.0.0.1 --port 8042 --log-level warning
