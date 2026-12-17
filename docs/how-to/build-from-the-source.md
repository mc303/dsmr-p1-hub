# Build from the source and run the tests

You need a checkout of this repository and Docker. Nothing else: the build and the
tests run in containers.

## Build the image

From the root of the checkout:

```bash
docker build -t p1-usb-reader:local src/
```

`src/` holds the Dockerfile. You get the same image as the GitHub workflow publishes,
built for the processor of your machine.

## Run the tests

Also from the root of the checkout:

```bash
docker run --rm --user "$(id -u):$(id -g)" -e HOME=/tmp -v "$PWD/src:/app" -w /app python:3.13-slim \
  sh -c "python -m venv /tmp/venv && /tmp/venv/bin/pip install -q -e '.[dev]' && /tmp/venv/bin/pytest -q -p no:cacheprovider"
```

The last line of its output is the result, for example `25 passed in 0.23s`. The
tests need no meter: they read the example telegram from the DSMR standard, which
`src/tests/make_fixture.py` builds.
