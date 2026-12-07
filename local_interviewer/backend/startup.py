"""Idempotent loopback startup. Never kill processes or trust an arbitrary listener."""
import errno
import hashlib
import http.client
import json
import os
from pathlib import Path

APP_ID='ai-interviewer-local'


def workspace_identity(root):
    canonical=os.path.normcase(str(Path(root).resolve()))
    return hashlib.sha256(canonical.encode('utf-8')).hexdigest()


def probe_existing(port,workspace_id):
    connection=http.client.HTTPConnection('127.0.0.1',port,timeout=0.7)
    try:
        connection.request('GET','/api/health')
        response=connection.getresponse()
        raw=response.read(4097)
        if response.status!=200 or len(raw)>4096 or 'application/json' not in response.getheader('Content-Type',''):
            return None
        data=json.loads(raw)
        if (isinstance(data,dict) and data.get('app_id')==APP_ID and
                data.get('workspace_id')==workspace_id and data.get('port')==port):
            return data
    except (OSError,ValueError,http.client.HTTPException):
        return None
    finally:connection.close()
    return None


def start_or_reuse(preferred_port,factory,workspace_id,attempts=5,announce=print,reuse_existing=True):
    for port in range(preferred_port,min(preferred_port+attempts,65536)):
        url=f'http://127.0.0.1:{port}'
        existing=probe_existing(port,workspace_id)
        if existing and not reuse_existing:
            announce(f'Existing instance at {url} was left unchanged. Selecting another port for fresh provider/environment settings.')
            continue
        if existing:
            announce(f'Interview Studio is already running for this workspace: {url}')
            announce('No second server was started. The existing server keeps its original code and environment settings; new terminal settings are not applied to it.')
            return None,url
        try:
            server=factory(port)
            announce(f'Local practice: {url}')
            return server,url
        except OSError as error:
            if error.errno not in (errno.EADDRINUSE,errno.EACCES) and getattr(error,'winerror',None) not in (10048,10013):
                raise
            # Cover the race where another launcher bound just before this attempt.
            if reuse_existing and probe_existing(port,workspace_id):
                announce(f'Interview Studio is already running for this workspace: {url}')
                announce('No second server was started. Existing environment settings remain in effect.')
                return None,url
            announce(f'Port {port} is busy or unavailable. No process was stopped; trying another loopback port.')
    raise RuntimeError(f'No available loopback port in {preferred_port}-{min(preferred_port+attempts-1,65535)}. No program was stopped. Choose another --port value.')
