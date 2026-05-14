# Dockerized FastAPI on EC2

A minimal but production-flavored FastAPI starter, containerized with a
multi-stage Dockerfile, and a step-by-step recipe for deploying it to a
single EC2 instance over plain HTTP on port 80.

## What's inside

```
fastapi-ec2/
├── app/
│   ├── __init__.py
│   ├── main.py          # FastAPI app, routes
│   ├── models.py        # Pydantic request/response models
│   └── store.py         # In-memory item store (swap for a real DB later)
├── tests/
│   └── test_api.py      # pytest + TestClient
├── Dockerfile           # multi-stage, non-root user, healthcheck
├── docker-compose.yml   # maps host :80 -> container :8000
├── requirements.txt
├── requirements-dev.txt
├── .dockerignore
└── .gitignore
```

Endpoints:

- `GET  /health` — liveness probe with version and uptime
- `GET  /items` — list items
- `POST /items` — create item
- `GET  /items/{id}` — fetch one
- `PATCH /items/{id}` — partial update
- `DELETE /items/{id}` — remove
- `GET  /docs` — Swagger UI (auto-generated)
- `GET  /redoc` — ReDoc UI

The store is in-memory, so data resets when the container restarts. Replace
`app/store.py` with a real database client (SQLAlchemy + Postgres, DynamoDB,
etc.) when you're ready.

---

## 1. Run locally (Windows / PowerShell)

```powershell
# from inside fastapi-ec2/
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt

uvicorn app.main:app --reload --port 8000
# open http://127.0.0.1:8000/docs
```

Run the tests:

```powershell
pytest -q
```

If activation is blocked with an execution-policy error, run once:
`Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned`.

## 2. Run with Docker locally

```powershell
docker compose up --build
# API now on http://localhost/  (host port 80 -> container 8000)
curl http://localhost/health
```

To rebuild and restart after a code change:

```powershell
docker compose up --build -d
```

Stop and clean up:

```powershell
docker compose down
```

---

## 3. Provision an EC2 instance

Do this once in the AWS Console.

1. **Launch an instance** — Amazon Linux 2023 or Ubuntu 22.04, `t3.micro`
   is plenty to start. Pick (or create) an SSH key pair you have the
   `.pem` file for.
2. **Security group** — allow inbound:
   - TCP **22** from *your* IP (SSH)
   - TCP **80** from `0.0.0.0/0` (public HTTP)
   Do **not** open port 8000 — the container is reachable via the host's
   port 80 mapping.
3. **Note the public IPv4 address** of the instance. We'll call it
   `EC2_HOST` below.

## 4. Install Docker on the instance

SSH in:

```bash
ssh -i /path/to/your-key.pem ec2-user@EC2_HOST    # Amazon Linux
# or
ssh -i /path/to/your-key.pem ubuntu@EC2_HOST      # Ubuntu
```

**Amazon Linux 2023:**

```bash
sudo dnf update -y
sudo dnf install -y docker
sudo systemctl enable --now docker
sudo usermod -aG docker ec2-user
# log out and back in so the group change takes effect, then:
docker --version
docker compose version
```

**Ubuntu 22.04:**

```bash
sudo apt-get update
sudo apt-get install -y ca-certificates curl gnupg
sudo install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg \
  | sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg
sudo chmod a+r /etc/apt/keyrings/docker.gpg
echo \
  "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] \
  https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo $VERSION_CODENAME) stable" \
  | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
sudo apt-get update
sudo apt-get install -y docker-ce docker-ce-cli containerd.io \
  docker-buildx-plugin docker-compose-plugin
sudo usermod -aG docker ubuntu
# log out / back in
```

## 5. Get the code onto the instance

### Option A — `git clone` on the instance

```bash
sudo dnf install -y git    # or: sudo apt-get install -y git
git clone <your-repo-url> fastapi-ec2
cd fastapi-ec2
```

### Option B — `scp` from Windows PowerShell

```powershell
scp -i C:\path\to\your-key.pem -r C:\aws\docker-on-ec2\fastapi-ec2 ec2-user@EC2_HOST:~/
ssh -i C:\path\to\your-key.pem ec2-user@EC2_HOST
cd ~/fastapi-ec2
```

## 6. Build and run the container on EC2

```bash
docker compose up --build -d
docker compose ps                 # should show "healthy" within ~15s
docker compose logs -f api        # tail logs; Ctrl-C to stop tailing
```

Smoke-test from your laptop:

```powershell
curl http://EC2_HOST/health
curl -X POST http://EC2_HOST/items -H "content-type: application/json" -d "{\"name\":\"widget\",\"price_cents\":1999}"
curl http://EC2_HOST/items
```

Open Swagger UI: <http://EC2_HOST/docs>

## 7. Deploying updates

After changes:

```powershell
# on your laptop
scp -i C:\path\to\your-key.pem -r C:\aws\docker-on-ec2\fastapi-ec2 ec2-user@EC2_HOST:~/
```

```bash
# on the instance
cd ~/fastapi-ec2
docker compose up --build -d
```

---

## Operational notes

- **Logs.** `docker compose logs --tail=200 -f api` for live logs.
- **Healthcheck.** `docker compose ps` shows `healthy` / `unhealthy`.
- **Non-root.** The container runs as the `app` user.
- **State.** The in-memory store loses data on restart. Add a database
  before you put anything real in this.

## Troubleshooting

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| `curl: connection refused` from laptop | Security group missing port 80 | Add inbound TCP 80 from `0.0.0.0/0` |
| `permission denied` running `docker` | User not yet in `docker` group | Log out / log back in after `usermod -aG docker` |
| `bind: address already in use` on :80 | Something else listening on 80 | Stop the other service, or change the compose port mapping |
| Container marked `unhealthy` | App crashed or import error | `docker compose logs api` to read the traceback |
