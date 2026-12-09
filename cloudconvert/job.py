from cloudconvert.resource import List, Find, Delete, Wait, Show, Create, ResourceService


class Jobs(ResourceService):
    """Jobs of a client, wrapping the REST v2/jobs endpoint.

    Usage::
        >>> client = cloudconvert.Client(api_key='API_KEY')
        >>> jobs = client.jobs.all({"page": 5})
        >>> job = client.jobs.create(payload={"tasks": {}})
        >>> job = client.jobs.wait("<JOB_ID>")
        >>> client.jobs.delete("<JOB_ID>")     # return True or False
    """
    path = "v2/jobs"

    def create(self, payload=None):
        """Creates a job with the given payload
        """
        return self.create_operation(operation="jobs", payload=payload)


class Job(List, Find, Wait, Show, Delete):
    """Job class wrapping the REST v2/jobs endpoint for the globally configured client. Enabling New Job
    Creation, Showing a job, Waiting for job, Finding a job, Deleting a job.

    Usage::
        >>> jobs = Job.list({"page": 5})
        >>> job = Job.find("<Job_ID>")
        >>> Job.create()
        >>> Job.delete()<Job_ID>)     # return True or False
    """
    path = "v2/jobs"
    service_class = Jobs

    @classmethod
    def create(cls, payload={}):
        res = cls.default_service().create(payload=payload)
        try:
            return res['data']
        except:
            return res


Job.convert_resources['jobs'] = Job
Job.convert_resources['job'] = Job
