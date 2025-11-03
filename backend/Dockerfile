ARG PYTHON_BASE=3.12-slim
# build stage
FROM python:$PYTHON_BASE AS builder

# install PDM
RUN pip install -U pdm
# disable update check
ENV PDM_CHECK_UPDATE=false
# copy files
COPY . /app/
WORKDIR /app

# install dependencies and project into the local packages directory
RUN pdm install --check --prod --no-editable


# run stage
FROM python:$PYTHON_BASE
WORKDIR /app

# retrieve packages from build stage
COPY --from=builder /app/.venv/ /app/.venv
ENV PATH="/app/.venv/bin:$PATH"
# set command/entrypoint, adapt to fit your needs
COPY --from=builder /app /app
CMD ["python", "wsgi.py"]
