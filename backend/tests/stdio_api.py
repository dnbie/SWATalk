"""Bridge the frontend test harness to the real ASGI app without an HTTP listener."""
import base64
import json
import sys
from tempfile import TemporaryDirectory
from pathlib import Path
import os

from fastapi.testclient import TestClient
from raaji.main import app


with TemporaryDirectory() as directory:
    os.environ['RAAJI_DB_PATH'] = str(Path(directory) / 'journey.sqlite3')
    os.environ['RAAJI_MODE'] = 'demo'
    with TestClient(app) as client:
        for line in sys.stdin:
            request = json.loads(line)
            response = client.request(request['method'], request['path'], json=request.get('body'))
            print(json.dumps({'id': request['id'], 'status': response.status_code,
                              'headers': dict(response.headers), 'body': base64.b64encode(response.content).decode()}), flush=True)
