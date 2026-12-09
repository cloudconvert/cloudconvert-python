###################################################################
##      Test cases for clients that do not use global state      ##
##                                                               ##
## How to run ? :                                                ##
##                $ python tests/unit/testClient.py              ##
###################################################################

import sys
import os

sys.path.append(os.getcwd())

import json
import tempfile
import unittest
from unittest import mock

import requests_mock

import cloudconvert
import cloudconvert.cloudconvertrestclient as restclient

LIVE = "https://api.cloudconvert.com"
LIVE_SYNC = "https://sync.api.cloudconvert.com"
SANDBOX = "https://api.sandbox.cloudconvert.com"
SANDBOX_SYNC = "https://sync.api.sandbox.cloudconvert.com"

ENV_VARS = ("CLOUDCONVERT_API_KEY", "CLOUDCONVERT_SANDBOX", "API_KEY", "REQUESTS_CA_BUNDLE")


class NoGlobalStateTestCase(unittest.TestCase):
    """Base class: no global client and no configuration in the environment"""

    def setUp(self):
        self.responses_path = os.path.join(os.path.dirname(os.path.realpath(__file__)), "responses")

        env = {key: value for key, value in os.environ.items() if key not in ENV_VARS}
        env_patch = mock.patch.dict(os.environ, env, clear=True)
        env_patch.start()
        self.addCleanup(env_patch.stop)

        client_patch = mock.patch.object(restclient, "__client__", None)
        client_patch.start()
        self.addCleanup(client_patch.stop)

    def response(self, name):
        with open(os.path.join(self.responses_path, name)) as f:
            return json.load(f)


class ClientTestCase(NoGlobalStateTestCase):

    def setUp(self):
        super().setUp()
        self.live = cloudconvert.Client(api_key="live-key")
        self.sandbox = cloudconvert.Client(api_key="sandbox-key", sandbox=True)

    def assertSentBy(self, request, host, api_key):
        self.assertEqual(request.url.split("/v2/")[0], host)
        self.assertEqual(request.headers["Authorization"], "Bearer " + api_key)

    def testClientsAreIndependent(self):
        """Every client uses its own API key and host for every operation"""
        job_id = "cd82535b-0614-4b23-bbba-b24ab0e892f7"
        task_id = "4c80f1ae-5b3a-43d5-bb58-1a5c4eb4e46b"

        for client, host, sync_host, api_key in (
                (self.live, LIVE, LIVE_SYNC, "live-key"),
                (self.sandbox, SANDBOX, SANDBOX_SYNC, "sandbox-key")):
            with requests_mock.mock() as m:
                m.post(host + "/v2/jobs", json=self.response("job_created.json"))
                m.get(host + "/v2/jobs", json=self.response("jobs.json"))
                m.get(host + "/v2/jobs/" + job_id, json=self.response("job.json"))
                m.get(sync_host + "/v2/jobs/" + job_id, json=self.response("job.json"))
                m.delete(host + "/v2/jobs/" + job_id, json={})
                m.post(host + "/v2/import/url", json=self.response("task_created.json"))
                m.get(host + "/v2/tasks", json=self.response("tasks.json"))
                m.get(host + "/v2/tasks/" + task_id, json=self.response("task.json"))
                m.get(sync_host + "/v2/tasks/" + task_id, json=self.response("task.json"))
                m.post(host + "/v2/tasks/" + task_id + "/cancel", json={})
                m.post(host + "/v2/tasks/" + task_id + "/retry", json=self.response("retry.json"))
                m.delete(host + "/v2/tasks/" + task_id, json={})

                payload = {"tasks": {"import-it": {"operation": "import/url", "url": "https://my-url"}}}
                self.assertEqual(client.jobs.create(payload=payload)["id"], "5da371b0-0e43-41c4-94a1-1e04de2d2e29")
                self.assertEqual(m.last_request.json(), payload)
                self.assertIsInstance(client.jobs.all(), list)
                self.assertEqual(client.jobs.find(job_id)["id"], job_id)
                self.assertEqual(client.jobs.show(job_id)["id"], job_id)
                self.assertEqual(client.jobs.wait(job_id)["id"], job_id)
                self.assertTrue(client.jobs.delete(job_id))

                created = client.tasks.create(operation="import/url", payload={"url": "https://my-url"})
                self.assertEqual(created["id"], "2f901289-c9fe-4c89-9c4b-98be526bdfbf")
                self.assertIsInstance(client.tasks.all({"status": "waiting"}), list)
                self.assertEqual(m.last_request.qs, {"status": ["waiting"]})
                self.assertEqual(client.tasks.find(task_id)["id"], task_id)
                self.assertEqual(client.tasks.show(task_id)["id"], task_id)
                self.assertEqual(client.tasks.wait(task_id)["id"], task_id)
                self.assertTrue(client.tasks.cancel(task_id))
                self.assertEqual(client.tasks.retry(task_id)["retry_of_task_id"],
                                 "66bd538e-1500-4e4b-b908-0e429b357e77")
                self.assertTrue(client.tasks.delete(task_id))

                self.assertEqual(m.call_count, 14)
                for request in m.request_history:
                    expected_host = sync_host if request.hostname.startswith("sync.") else host
                    self.assertSentBy(request, expected_host, api_key)

        # None of this created or needed a global client
        self.assertIsNone(restclient.get_existing_client())

    def testClientIsNotTheGlobalClient(self):
        """The module level API keeps using the configured client, not the last one created"""
        cloudconvert.configure(api_key="global-key", sandbox=True)
        task_id = "4c80f1ae-5b3a-43d5-bb58-1a5c4eb4e46b"

        with requests_mock.mock() as m:
            m.get(LIVE + "/v2/tasks/" + task_id, json=self.response("task.json"))
            m.get(SANDBOX + "/v2/tasks/" + task_id, json=self.response("task.json"))

            self.live.tasks.find(task_id)
            self.assertSentBy(m.last_request, LIVE, "live-key")

            cloudconvert.Task.find(id=task_id)
            self.assertSentBy(m.last_request, SANDBOX, "global-key")

    def testErrorsAreReturnedLikeTheModuleLevelApi(self):
        with requests_mock.mock() as m:
            m.delete(LIVE + "/v2/tasks/unknown", status_code=400, json={"message": "No", "code": "INVALID"})
            self.assertFalse(self.live.tasks.delete("unknown"))

    def testSslAndProxyOptionsArePerClient(self):
        proxies = {"https": "http://proxy.local:3128"}
        custom = cloudconvert.Client(api_key="custom-key", ssl_options={"cert": "/path/to/ca.pem"}, proxies=proxies)

        with requests_mock.mock() as m:
            m.get(LIVE + "/v2/tasks/1", json={})

            custom.tasks.find("1")
            self.assertEqual(m.last_request.verify, "/path/to/ca.pem")
            self.assertEqual(m.last_request.proxies["https"], proxies["https"])

            self.live.tasks.find("1")
            self.assertIs(m.last_request.verify, True)
            self.assertNotIn("https", m.last_request.proxies)

        self.assertNotIn("REQUESTS_CA_BUNDLE", os.environ)

    def testUpload(self):
        """Uploads use the options of the client, but do not send its API key to the storage"""
        proxies = {"https": "http://proxy.local:3128"}
        client = cloudconvert.Client(api_key="custom-key", ssl_options={"cert": "/path/to/ca.pem"}, proxies=proxies)
        task = self.response("upload_task_created.json")["data"]
        url = task["result"]["form"]["url"]

        with requests_mock.mock() as m:
            m.post(url, status_code=201)
            self.assertTrue(client.tasks.upload(file_name=os.path.realpath(__file__), task=task))

            self.assertNotIn("Authorization", m.last_request.headers)
            self.assertEqual(m.last_request.verify, "/path/to/ca.pem")
            self.assertEqual(m.last_request.proxies["https"], proxies["https"])
            self.assertIn(b"Test cases for clients", m.last_request.body)

            m.post(url, status_code=403)
            self.assertFalse(client.tasks.upload(file_name=os.path.realpath(__file__), task=task))

        with self.assertRaises(Exception):
            client.tasks.upload(file_name=os.path.realpath(__file__), task={"operation": "import/url"})

    def testDownload(self):
        with tempfile.TemporaryDirectory() as directory:
            filename = os.path.join(directory, "output.pdf")

            with requests_mock.mock() as m:
                m.get("https://storage.cloudconvert.com/output.pdf", content=b"%PDF-1.7")
                self.assertEqual(self.live.download(url="https://storage.cloudconvert.com/output.pdf",
                                                    filename=filename), filename)
                self.assertNotIn("Authorization", m.last_request.headers)

            with open(filename, "rb") as f:
                self.assertEqual(f.read(), b"%PDF-1.7")


class ModuleLevelApiTestCase(NoGlobalStateTestCase):

    def testUploadNeedsNoClient(self):
        task = self.response("upload_task_created.json")["data"]

        with requests_mock.mock() as m:
            m.post(task["result"]["form"]["url"], status_code=201)
            self.assertTrue(cloudconvert.Task.upload(file_name=os.path.realpath(__file__), task=task))

        self.assertIsNone(restclient.get_existing_client())


if __name__ == '__main__':
    unittest.main()
