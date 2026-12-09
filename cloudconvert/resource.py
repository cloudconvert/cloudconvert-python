import uuid
import cloudconvert.utils as util
from cloudconvert.cloudconvertrestclient import default_client, get_existing_client


class Resource(object):
    """Base class for all REST services
    """
    list_class = None
    convert_resources = {}
    service_class = None

    @classmethod
    def default_service(cls):
        """Service of this resource, bound to the default (global) client
        """
        service_class = cls.service_class or ResourceService
        return service_class(default_client(), path=getattr(cls, 'path', None), list_class=cls.list_class)

    def __init__(self, attributes=None, api_client=None):
        attributes = attributes or {}
        self.__dict__['api_client'] = api_client or default_client()

        super(Resource, self).__setattr__('__data__', {})
        super(Resource, self).__setattr__('error', None)
        super(Resource, self).__setattr__('headers', {})
        super(Resource, self).__setattr__('header', {})
        super(Resource, self).__setattr__('request_id', None)
        self.merge(attributes)

    def generate_request_id(self):
        """Generate uniq request id
        """
        if self.request_id is None:
            self.request_id = str(uuid.uuid4())
        return self.request_id

    def http_headers(self):
        """Generate HTTP header
        """
        return util.merge_dict(self.header, self.headers,
                               {'CloudConvert-Request-Id': self.generate_request_id()})

    def __str__(self):
        return self.__data__.__str__()

    def __repr__(self):
        return self.__data__.__str__()

    def __getattr__(self, name):
        return self.__data__.get(name)

    def __setattr__(self, name, value):
        try:
            # Handle attributes(error, header, request_id)
            super(Resource, self).__getattribute__(name)
            super(Resource, self).__setattr__(name, value)
        except AttributeError:
            self.__data__[name] = self.convert(name, value)

    def __contains__(self, item):
        return item in self.__data__

    def success(self):
        return self.error is None

    def merge(self, new_attributes):
        """Merge new attributes e.g. response from a post to Resource
        """
        for k, v in new_attributes.items():
            setattr(self, k, v)

    def convert(self, name, value):
        """Convert the attribute values to configured class
        """
        if isinstance(value, dict):
            cls = self.convert_resources.get(name, Resource)
            return cls(value, api_client=self.api_client)
        elif isinstance(value, list):
            new_list = []
            for obj in value:
                new_list.append(self.convert(name, obj))
            return new_list
        else:
            return value

    def __getitem__(self, key):
        return self.__data__[key]

    def __setitem__(self, key, value):
        self.__data__[key] = self.convert(key, value)

    def to_dict(self):

        def parse_object(value):
            if isinstance(value, Resource):
                return value.to_dict()
            elif isinstance(value, list):
                return list(map(parse_object, value))
            else:
                return value

        return dict((key, parse_object(value)) for (key, value) in self.__data__.items())

    def to_json(self):

        def parse_object(value):
            if isinstance(value, Resource):
                return value.to_dict()
            elif isinstance(value, list):
                return list(map(parse_object, value))
            else:
                return value

        return dict((key, parse_object(value)) for (key, value) in self.__data__.items())


def unwrap(response):
    """Returns the "data" of a response, or the response itself if there is none
    """
    try:
        return response["data"]
    except:
        return response


class ResourceService(object):
    """Operations on one kind of resource, e.g. jobs, using the given client.

    Usage::
        >>> client = cloudconvert.Client(api_key='API_KEY')
        >>> client.jobs.find("s9fsf9-s9f9sf9s-ggfgf9-fg9fg")
    """
    path = None
    list_class = Resource

    def __init__(self, api_client, path=None, list_class=None):
        self.api_client = api_client
        self.path = path or self.path
        self.list_class = list_class or self.list_class

    def find(self, id):
        """Locate resource e.g. job with given id
        """
        return unwrap(self.api_client.get(util.join_url(self.path, str(id))))

    def show(self, id):
        """Show resource e.g. job with given id
        """
        return self.find(id)

    def wait(self, id):
        """Wait for resource e.g. job with given id, using the sync API
        """
        return unwrap(self.api_client.get_sync(util.join_url(self.path, str(id))))

    def all(self, params=None):
        """Get list of resources e.g. as on
        https://cloudconvert.com/api/v2/tasks#tasks-list
        Usage::
            >>> client.tasks.all({'status': 'waiting'})
        """
        api_client = self.api_client

        if params is None:
            url = self.path
        else:
            url = util.join_url_params(self.path, params)

        try:
            response = api_client.get(url)
            res = self.list_class(response, api_client=api_client)
            try:
                return res.to_json().get("data")
            except:
                return res.to_json()
        except AttributeError:
            # To handle the case when response is JSON Array
            if isinstance(response, list):
                new_resp = [self.list_class(elem, api_client=api_client) for elem in response]
                return new_resp

    def delete(self, id):
        """Deletes a resource e.g. task, returns True or False
        """
        return self.succeeded(self.api_client.delete(util.join_url(self.path, str(id))))

    def create_operation(self, operation=None, payload=None):
        """Creates a resource by posting the payload to the given operation
        """
        url = util.join_url('v2', operation or '')
        return unwrap(self.api_client.post(url, payload if payload is not None else {}, headers={}))

    def succeeded(self, response):
        api_resource = Resource(api_client=self.api_client)
        api_resource.error = None
        api_resource.merge(response)
        return api_resource.success()


class Find(Resource):
    @classmethod
    def find(cls, id):
        """Locate resource e.g. job with given id
        Usage::
            >>> job = Job.find("s9fsf9-s9f9sf9s-ggfgf9-fg9fg")
        """
        return cls.default_service().find(id)


class List(Resource):
    list_class = Resource

    @classmethod
    def all(cls, params=None):
        """Get list of payments as on
        https://cloudconvert.com/api/v2/tasks#tasks-list
        Usage::
            >>> tasks_list = tasks.all({'status': 'waiting'})
        """
        return cls.default_service().all(params)


class Create(Resource):

    @classmethod
    def create(cls, operation=None, payload={}):
        """Creates a resource e.g. task
        Usage::
            >>> task = Task({})
            >>> task.create(name=TASK_NAME) # return newly created task
        """
        return cls.default_service().create_operation(operation=operation, payload=payload)


class Wait(Resource):
    @classmethod
    def wait(cls, id):
        """Wait resource e.g. job with given id
        Usage::
            >>> job = job.wait("s9fsf9-s9f9sf9s-ggfgf9-fg9fg")
        """
        return cls.default_service().wait(id)


class Show(Resource):
    @classmethod
    def show(cls, id):
        """show resource e.g. job with given id
        Usage::
            >>> job = Job.show("s9fsf9-s9f9sf9s-ggfgf9-fg9fg")
        """
        return cls.default_service().show(id)


class Delete(Resource):
    @classmethod
    def delete(cls, id):
        """Deletes a resource e.g. task
        Usage::
            >>> Task.delete(TASK_ID)
        """
        return cls.default_service().delete(id)
