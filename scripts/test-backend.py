"""Run only against the isolated seismoscope-test Compose database."""
import os
import subprocess
import sys
import uuid
from pathlib import Path

from dotenv import dotenv_values

root = Path(__file__).resolve().parents[1]
credentials = dotenv_values(root / '.env')
env = dict(os.environ)
env['DATABASE_URL'] = f"postgresql+psycopg://seismo_migrator:{credentials['MIGRATOR_PASSWORD']}@127.0.0.1:55432/seismoscope"
env['TEST_API_URL'] = f"postgresql+psycopg://seismo_api:{credentials['API_PASSWORD']}@127.0.0.1:55432/seismoscope"
env['TEST_WORKER_URL'] = f"postgresql+psycopg://seismo_worker:{credentials['WORKER_PASSWORD']}@127.0.0.1:55432/seismoscope"
env['TEST_ISOLATED'] = '1'
env['APP_MODE'] = 'live'
result = subprocess.run([sys.executable, '-m', 'pytest', 'backend/tests', '-q',
    f'--basetemp=.tools/pytest-db-{uuid.uuid4().hex}', '-p', 'no:cacheprovider',
    '--junitxml=docs/evidence/backend-all.xml'],cwd=root,env=env)
sys.exit(result.returncode)
