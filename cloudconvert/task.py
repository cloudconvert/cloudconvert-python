import os

import requests

from cloudconvert.resource import List, Find, Create, Delete, Wait, Show, Resource, ResourceService, unwrap
from cloudconvert.cloudconvertrestclient import default_client, get_existing_client
import cloudconvert.utils as util


def upload_file(file_name, task, **options):
    """Uploads a file for the given import/upload task, returns True or False
    """
    if not (task.get('operation') == 'import/upload'):
        raise Exception("The task operation is not import/upload")

    if not os.path.exists(file_name):
        raise Exception("Does not find the exact path of the file: {}".format(file_name))

    form = task.get('result').get('form')
    port_url = form.get('url')
    params = form.get('parameters')
    try:
        with open(file_name, 'rb') as file:
            res = requests.request(method='POST', url=port_url, files={'file': file}, data=params, **options)
        return True if res.status_code == 201 else False

    except Exception as e:
        print("got exception while uploading file")
        print(e)

    return False


class Tasks(ResourceService):
    """Tasks of a client, wrapping the REST v2/tasks endpoint.

    Usage::
        >>> client = cloudconvert.Client(api_key='API_KEY')
        >>> tasks = client.tasks.all({"page": 5})
        >>> task = client.tasks.find("<TASK_ID>")
        >>> client.tasks.create(operation="import/url", payload={"url": "https://my-url"})
        >>> client.tasks.delete("<TASK_ID>")     # return True or False
        >>> client.tasks.cancel("<TASK_ID>")     # return True or False
    """
    path = "v2/tasks"

    def create(self, operation=None, payload=None):
        """Creates a task with the given operation, e.g. import/url
        """
        return self.create_operation(operation=operation, payload=payload)

    def cancel(self, id):
        """Cancel the task with the given id, returns True or False
        """
        return self.succeeded(self.api_client.post(util.join_url(self.path, str(id), "cancel"), {}, {}))

    def retry(self, id):
        """Retry the task with the given id, returns the new task
        """
        return unwrap(self.api_client.post(util.join_url(self.path, str(id), "retry")))

    def upload(self, file_name, task):
        """Upload a file for the given import/upload task, returns True or False
        """
        return upload_file(file_name, task, **self.api_client.transport_options())


class Upload(Resource):

    @classmethod
    def upload(cls, file_name, task):
        """Upload a resource e.g.
        """
        # Uploading needs no API key, so this works without a configured client
        api_client = get_existing_client()
        if api_client is None:
            return upload_file(file_name, task)
        return api_client.tasks.upload(file_name, task)


class Cancel(Resource):
    @classmethod
    def cancel(cls, id):
        """Cancel a resource for given Id e.g. task
        Usage::
            >>> Task.cancel("4534d-34gsf-54cxv-9cxv") # return True or False
        """
        return cls.default_service().cancel(id)


class Retry(Resource):
    @classmethod
    def retry(cls, id):
        """Retry a resource for given Id e.g. task
        Usage::
            >>> Task.retry("4534d-34gsf-54cxv-9cxv")
        """
        return cls.default_service().retry(id)


class Task(List, Find, Create, Wait, Cancel, Retry, Show, Delete, Upload):
    """Task class wrapping the REST v2/tasks endpoint for the globally configured client. Enabling New Task
    Creation, Showing a task, Waiting for task, Finding a task, Deleting a task, Cancelling a running task.

    Usage::
        >>> tasks = Task.all({"page": 5})
        >>> task = Task.find("<TASK_ID>")
        >>> Task.create(name="import/url")
        >>> Task.delete(<TASK_ID>)     # return True or False
        >>> Task.cancel(<TASK_ID>)     # return True or False
    """

    path = "v2/tasks"
    service_class = Tasks


Task.convert_resources['tasks'] = Task
Task.convert_resources['task'] = Task
