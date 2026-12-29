"""No service, database, or external worker is launched by these supervisor tests."""
import os
import unittest
from threading import Thread
from http.server import HTTPServer
from unittest.mock import Mock,patch
import requests
import start_services
from bootstrap_http import BootstrapHandler


class RuntimeStartupTests(unittest.TestCase):
    def supervisor(self,environment):
        with patch.dict(os.environ,environment,clear=True),patch.object(start_services.signal,'signal'),\
                patch.object(start_services.subprocess,'run') as preflight,\
                patch.object(start_services.subprocess,'Popen') as spawn:
            spawn.return_value=Mock(poll=Mock(return_value=0))
            self.assertEqual(start_services.main(),1)
            return preflight.call_count,[call.args[0] for call in spawn.call_args_list]

    def test_default_startup_is_http_only_after_preflight(self):
        checks,commands=self.supervisor({})
        self.assertEqual(checks,1); self.assertEqual(len(commands),1)
        self.assertIn('uvicorn',commands[0])

    def test_bootstrap_never_starts_workers_or_business_app(self):
        checks,commands=self.supervisor({'ONBORA_CORE_BOOTSTRAP_ONLY':'True','ONBORA_CORE_WORKER_ENABLED':'True'})
        self.assertEqual(checks,0); self.assertEqual(len(commands),1)
        self.assertEqual(commands[0][-1],'bootstrap_http.py')

    def test_worker_requires_explicit_operator_and_dedicated_command(self):
        checks,commands=self.supervisor({'ONBORA_CORE_WORKER_ENABLED':'True','ONBORA_CORE_WORKER_USER_ID':'12'})
        self.assertEqual(checks,1); self.assertEqual(len(commands),2)
        self.assertIn('run_core_background',commands[1])
        self.assertNotIn('run_ai_jobs',commands[1])

    def test_bootstrap_never_serves_files_or_application_data(self):
        server=HTTPServer(('127.0.0.1',0),BootstrapHandler)
        worker=Thread(target=server.serve_forever,daemon=True); worker.start()
        try:
            origin=f'http://127.0.0.1:{server.server_port}'
            response=requests.get(origin+'/api/',timeout=3)
            self.assertEqual(response.status_code,200)
            self.assertEqual(response.json(),{'status':'configuration_required'})
            response=requests.get(origin+'/etc/secrets',timeout=3)
            self.assertEqual(response.status_code,503)
            self.assertEqual(response.json(),{'status':'configuration_required'})
        finally:
            server.shutdown(); worker.join(timeout=3); server.server_close()
