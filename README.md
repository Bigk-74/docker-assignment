# DevOps Task Tracker

A containerized multi-service task tracker application built with **Python (Flask)** and **PostgreSQL**, orchestrated with **Docker Compose**, using a **named Docker volume** for persistent storage and a **custom bridge network** for container-to-container communication.

## Docker Hub Repository

- **Public Image URL:** https://hub.docker.com/r/bigk74/devops-task-tracker
- **Pull Command:**
  ```bash
  docker pull bigk74/devops-task-tracker:latest
  # or pinned version:
  docker pull bigk74/devops-task-tracker:1.0
  ```

---

## What This Application Does

DevOps Task Tracker is a web app that allows users to:
- Add new tasks
- Mark tasks as **Done** or **Undo**
- Delete tasks
- View live counts (**Total**, **Done**, **Pending**)
- Check database connectivity via the `/health` JSON endpoint (`http://localhost:5000/health`)

The UI displays `Connected to DB host: db` to confirm live communication with the PostgreSQL container over Docker's internal DNS.

---

## Architecture & Project Structure

- **`web` (`task-tracker-web`)** — Python 3.12 Flask app built from `Dockerfile`, running as a non-root user (`appuser`) and exposed on host port `5000`.
- **`db` (`task-tracker-db`)** — `postgres:16-alpine` database running on internal port `5432` (not published to the host).

```text
docker-assignment/
├── app.py
├── requirements.txt
├── Dockerfile
├── .dockerignore
├── compose.yaml
├── README.md
└── screenshots/
    ├── docker-build.png
    ├── docker-images.png
    ├── dockerhub-repository.png
    ├── docker-volumes.png
    ├── docker-network.png
    ├── docker-compose.png
    ├── docker-compose-up-and-logs.png
    ├── app-running.png
    ├── health-endpoint.png
    └── persistence-test.png
```

---

## How to Build and Run

### Option 1: Build the Docker image manually
```bash
git clone https://github.com/BigK-74/docker-assignment.git
cd docker-assignment
docker build -t bigk74/devops-task-tracker:1.0 .
docker images devops-task-tracker
```
*(Because this app uses PostgreSQL for persistence, running the full stack with Docker Compose below starts both the app and the database together.)*

### Option 2: Start the Full Stack with Docker Compose (Recommended)
```bash
# Start all services in detached mode
docker compose up -d

# Check running containers and health status
docker compose ps

# View application logs
docker compose logs web
```

Open your browser at:
- **App:** http://localhost:5000
- **Health Check:** http://localhost:5000/health

To stop the stack **without** deleting your data:
```bash
docker compose down
```

---

## How the Docker Volume Works

PostgreSQL stores its data inside `/var/lib/postgresql/data` inside the `db` container. Because container filesystems are ephemeral, `compose.yaml` mounts a **named Docker volume** called `pgdata` to that path:

```yaml
volumes:
  - pgdata:/var/lib/postgresql/data
```

When containers are destroyed and recreated with `docker compose down` followed by `docker compose up -d`, all tasks remain intact because the data lives in the Docker-managed volume (`docker-assignment-app_pgdata`), not inside the container layer.

*(Only running `docker compose down -v` would delete the volume.)*

---

## How Containers Communicate (Docker Networking)

Both `web` and `db` attach to a custom **user-defined bridge network** called `task_network`:

```yaml
networks:
  task_network:
    driver: bridge
```

- Docker's embedded DNS server resolves service names automatically inside `task_network`.
- The Flask app connects to PostgreSQL using `DB_HOST=db` and `DB_PORT=5432` — no hardcoded IP addresses.
- Port `5432` is **not** exposed to the host machine; only `web` can reach the database inside the private network, while host traffic reaches `web` through `5000:5000`.
- A `healthcheck` (`pg_isready`) combined with `depends_on: condition: service_healthy` ensures `web` waits until PostgreSQL is ready to accept connections.

---

## Screenshots

### Application Build
![Docker Build](screenshots/docker-build.png)

### Docker Image in Terminal
![Docker Images](screenshots/docker-images.png)

### Docker Hub Public Repository
![Docker Hub Repository](screenshots/dockerhub-repository.png)

### Docker Compose Running & Images
![Docker Compose](screenshots/docker-compose.png)
![Docker Compose Up and Logs](screenshots/docker-compose-up-and-logs.png)

### Application Running & Health Check
![App Running](screenshots/app-running.png)
![Health Endpoint](screenshots/health-endpoint.png)

### Docker Volume & Persistence Verification
![Docker Volumes](screenshots/docker-volumes.png)
![Persistence Test](screenshots/persistence-test.png)

### Docker Network
![Docker Network](screenshots/docker-network.png)
