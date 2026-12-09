###################################################################
##      Test case for the default client (environment variables) ##
##                                                               ##
## How to run ? :                                                ##
##                $ python testDefaultClient.py                  ##
###################################################################

import sys
import os
sys.path.append(os.getcwd())

import unittest
import warnings
from unittest import mock

import cloudconvert
import cloudconvert.cloudconvertrestclient as restclient
from cloudconvert.exceptions import exceptions


class TestDefaultClient(unittest.TestCase):

    def setUp(self):
        self._saved_client = restclient.__client__
        restclient.__client__ = None

    def tearDown(self):
        restclient.__client__ = self._saved_client

    def testReadsCloudConvertApiKey(self):
        with mock.patch.dict(os.environ, {"CLOUDCONVERT_API_KEY": "my-key"}, clear=True):
            client = restclient.default_client()

        self.assertEqual(client.token_hash["access_token"], "my-key")
        self.assertEqual(client.mode, "live")

    def testDefaultConfiguresClient(self):
        with mock.patch.dict(os.environ, {"CLOUDCONVERT_API_KEY": "my-key"}, clear=True):
            cloudconvert.default()

        self.assertEqual(restclient.get_existing_client().token_hash["access_token"], "my-key")

    def testReadsCloudConvertSandbox(self):
        env = {"CLOUDCONVERT_API_KEY": "my-key", "CLOUDCONVERT_SANDBOX": "true"}
        with mock.patch.dict(os.environ, env, clear=True):
            client = restclient.default_client()

        self.assertEqual(client.mode, "sandbox")

    def testMissingApiKeyRaises(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(exceptions.MissingConfig):
                restclient.default_client()

    def testLegacyApiKeyStillWorksWithWarning(self):
        with mock.patch.dict(os.environ, {"API_KEY": "legacy-key"}, clear=True):
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter("always")
                client = restclient.default_client()

        self.assertEqual(client.token_hash["access_token"], "legacy-key")
        self.assertTrue(any(issubclass(w.category, DeprecationWarning) for w in caught))

    def testCloudConvertApiKeyWinsOverLegacy(self):
        env = {"CLOUDCONVERT_API_KEY": "my-key", "API_KEY": "legacy-key"}
        with mock.patch.dict(os.environ, env, clear=True):
            client = restclient.default_client()

        self.assertEqual(client.token_hash["access_token"], "my-key")


if __name__ == '__main__':
    unittest.main()
