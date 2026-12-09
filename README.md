## cloudconvert-python

This is the official Python SDK for the [CloudConvert](https://cloudconvert.com/api/v2) **API v2**.

[![Tests](https://github.com/cloudconvert/cloudconvert-python/actions/workflows/run-tests.yml/badge.svg)](https://github.com/cloudconvert/cloudconvert-python/actions/workflows/run-tests.yml)
![PyPI](https://img.shields.io/pypi/v/cloudconvert)
![PyPI - Downloads](https://img.shields.io/pypi/dm/cloudconvert)

## Installation

```
 pip install cloudconvert
```

## Creating API Client

```py
import cloudconvert

client = cloudconvert.Client(api_key='API_KEY', sandbox=False)
```

Each client keeps its own API key and settings, so you can use several of them side by side, e.g. one per account
or one for the sandbox.

## Creating Jobs

```py
job = client.jobs.create(payload={
    "tasks": {
        'import-my-file': {
            'operation': 'import/url',
            'url': 'https://my-url'
        },
        'convert-my-file': {
            'operation': 'convert',
            'input': 'import-my-file',
            'output_format': 'pdf',
            'some_other_option': 'value'
        },
        'export-my-file': {
            'operation': 'export/url',
            'input': 'convert-my-file'
        }
    }
})

job = client.jobs.wait(job['id'])  # Wait for job completion
```

`client.jobs` offers `create`, `find`, `wait`, `all` and `delete`. `client.tasks` offers the same and additionally
`cancel`, `retry` and `upload`.

## Downloading Files

CloudConvert can generate public URLs for using `export/url` tasks. You can use these URLs to download output files.

```py
exported_url_task_id = "84e872fc-d823-4363-baab-eade2e05ee54"
res = client.tasks.wait(exported_url_task_id)  # Wait for task completion
file = res.get("result").get("files")[0]
res = client.download(filename=file['filename'], url=file['url'])
print(res)
```

## Uploading Files

Uploads to CloudConvert are done via `import/upload` tasks (see
the [docs](https://cloudconvert.com/api/v2/import#import-upload-tasks)). This SDK offers a convenient upload method:

```py
job = client.jobs.create(payload={
    'tasks': {
        'upload-my-file': {
            'operation': 'import/upload'
        }
    }
})

upload_task_id = job['tasks'][0]['id']

upload_task = client.tasks.find(upload_task_id)
res = client.tasks.upload(file_name='path/to/sample.pdf', task=upload_task)

res = client.tasks.find(upload_task_id)
```

## Global Client

Instead of creating a client, you can configure one global client and use the `Job` and `Task` classes, which offer
the same methods:

```py
import cloudconvert

cloudconvert.configure(api_key='API_KEY', sandbox=False)

job = cloudconvert.Job.create(payload={...})
task = cloudconvert.Task.find(id='84e872fc-d823-4363-baab-eade2e05ee54')
```

Without `configure()`, the global client is created from the environment variable `CLOUDCONVERT_API_KEY`, and uses
the sandbox if `CLOUDCONVERT_SANDBOX` is `true`.

## Webhook Signing

The node SDK allows to verify webhook requests received from CloudConvert.

```py
payloadString = '...';  # The JSON string from the raw request body.
signature = '...';  # The value of the "CloudConvert-Signature" header.
signingSecret = '...';  # You can find it in your webhook settings.

isValid = cloudconvert.Webhook.verify(payloadString, signature, signingSecret);  # returns true or false
```

## Signed URLs

Signed URLs allow converting files on demand only using URL query parameters. The Python SDK allows to generate such
URLs. Therefore, you need to obtain a signed URL base and a signing secret on
the [CloudConvert Dashboard](https://cloudconvert.com/dashboard/api/v2/signed-urls).

```py
base = 'https://s.cloudconvert.com/...'  # You can find it in your signed URL settings.
signing_secret = '...'  # You can find it in your signed URL settings.
cache_key = 'cache-key'  # Allows caching of the result file for 24h

job = {
    "tasks": {
        "import-file": {
            "operation": "import/url",
            "url": "https://github.com/cloudconvert/cloudconvert-php/raw/master/tests/Integration/files/input.pdf"
        },
        "export-file": {
            "operation": "export/url",
            "input": "import-file"
        }
    }
}

url = cloudconvert.SignedUrl.sign(base, signing_secret, job, cache_key);  # returns the URL
```

## Unit Tests

```
python -m unittest discover -s tests/unit
 
```

## Integration Tests

```
python -m unittest discover -s tests/integration 

```

## Resources

* [API v2 Documentation](https://cloudconvert.com/api/v2)
* [CloudConvert Blog](https://cloudconvert.com/blog)
