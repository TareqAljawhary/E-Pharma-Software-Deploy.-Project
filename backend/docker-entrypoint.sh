#!/bin/sh
# Runs every time the backend container starts.
set -e
# Fill the database with the demo accounts and medicines. seed.py only adds what is missing,
# so running it on every start is safe.
python seed.py
# Then start the command from the Dockerfile (uvicorn).
exec "$@"
