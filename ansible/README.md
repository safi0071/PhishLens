# Ansible — container configuration management

Installs and verifies a standard diagnostic toolset (`htop`, `curl`,
`net-tools`) across every running PhishLens container in one execution.

## Why the `docker` connection and not SSH

Running an SSH daemon inside an application container to let a config-management
tool in is a security and image-size cost for no benefit. The
`community.docker.docker` plugin reaches each container through Docker's own
exec API, so the images stay minimal and nothing extra listens on a port.

## Run it

```bash
cd ansible
ansible-galaxy collection install -r requirements.yml
ansible-playbook install_monitoring.yml
```

The stack must be up first (`docker compose up -d --build`), since the
inventory targets containers by the names fixed in `compose.yaml`.

## Proving idempotency

Run it twice. The first execution installs; the second must report
`changed=0`:

```bash
ansible-playbook install_monitoring.yml            # changed=N
ansible-playbook install_monitoring.yml | tail -5  # changed=0
```

Both PLAY RECAP lines belong in the README as proof-of-work.

## Mixed base images

The three containers are not alike: `backend-php` is Debian (`php:8.3-apache`),
`ml-service` is Debian (`python:3.12-slim`), and `frontend` is Alpine
(`nginx:1.27-alpine`). The playbook probes `/etc/alpine-release` and
`/etc/debian_version` and branches, rather than assuming one package manager.

Alpine's nginx image also ships no Python, so the `apk` module cannot run there
and the `raw` module is used instead, with `changed_when` inspecting the output
so that a no-op re-run is still reported as unchanged.
