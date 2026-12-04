"""Business logic for the API.

Routers handle HTTP concerns only (parsing input, auth dependencies, response
models). Services own the rules and the database work, and raise
`api.services.errors.ServiceError` subclasses that `api.main` turns into HTTP
responses. Services never import FastAPI, so they can be reused from Celery
tasks, scripts and tests.
"""
