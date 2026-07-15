# Deployment Guide

## Local Development

### Prerequisites
- Python 3.12+
- [uv](https://docs.astral.sh/uv/)
- Docker & Docker Compose

### Quick Start

```bash
# Start infrastructure
docker compose up -d mongodb redis kafka

# Install dependencies
uv sync
uv sync --extra dev

# Run the API
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Run the frontend
cd frontend && npm install && npm run dev
```

### URLs

| Service    | URL                          |
|------------|------------------------------|
| API        | http://localhost:8000         |
| Swagger    | http://localhost:8000/docs    |
| ReDoc      | http://localhost:8000/redoc   |
| Frontend   | http://localhost:3000         |
| Grafana    | http://localhost:3001         |
| Prometheus | http://localhost:9090         |
| Kafka UI   | http://localhost:8080         |

## Docker Compose

### Development Stack

```bash
# Start everything
docker compose up --build

# Start in background
docker compose up --build -d

# View logs
docker compose logs -f

# Stop
docker compose down
```

Services included:
- **api** - FastAPI application
- **frontend** - React dashboard (Vite dev server)
- **mongodb** - Event store
- **redis** - Cache layer
- **zookeeper** - Kafka coordinator
- **kafka** - Event streaming
- **kafka-ui** - Kafka management console

### Production Stack

```bash
docker compose -f docker-compose.prod.yml up --build -d
```

Additional production services:
- **nginx** - Reverse proxy with SSL termination
- **prometheus** - Metrics collection
- **grafana** - Monitoring dashboards
- Auto-scaling with Docker Swarm replicas
- Resource limits and reservations

## Reverse Proxy (Nginx)

Production deployment uses Nginx as a reverse proxy:

```nginx
# docker/nginx/nginx.conf
server {
    listen 80;
    server_name chronos.dev;

    location /api/ {
        proxy_pass http://api:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }

    location /ws {
        proxy_pass http://api:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }

    location / {
        proxy_pass http://frontend:3000;
    }
}
```

## SSL/TLS

Place certificates in `docker/nginx/ssl/`:
- `fullchain.pem`
- `privkey.pem`

Or use Let's Encrypt with certbot.

## Environment Variables

See [`.env.example`](../.env.example) for all available variables.

**Required for production:**
| Variable | Description |
|----------|-------------|
| `MONGO_URI` | MongoDB connection string |
| `REDIS_HOST` | Redis hostname |
| `KAFKA_BOOTSTRAP_SERVERS` | Kafka broker list |
| `JWT_SECRET_KEY` | 32+ char random string |
| `CORS_ORIGINS` | Allowed origins JSON array |

## Scaling

### Horizontal Scaling (API)
```bash
docker compose -f docker-compose.prod.yml up --scale api=3 -d
```

### Kafka Partitioning
- Increase partitions for `product-events` topic
- Adjust consumer group for parallel processing

### MongoDB Replica Set
Configure MongoDB replica set for high availability:
```yaml
mongodb:
  command: ["mongod", "--replSet", "rs0"]
```

## Monitoring Stack

Start the full monitoring stack:

```bash
docker compose -f docker/monitoring/docker-compose.monitoring.yml up -d
```

Includes:
- **Prometheus** - Metrics scraping
- **Grafana** - Pre-provisioned dashboards
- **Jaeger** - Distributed tracing
- **node-exporter** - Host metrics
- **cAdvisor** - Container metrics

## Cloud Deployment

### Azure Container Apps

```bash
az containerapp up \
  --name chronos \
  --resource-group chronos-rg \
  --environment chronos-env \
  --source . \
  --ingress external \
  --target-port 8000 \
  --env-vars MONGO_URI="..." REDIS_HOST="..." KAFKA_BOOTSTRAP_SERVERS="..."
```

### AWS ECS Fargate

```bash
aws ecs create-cluster --cluster-name chronos
aws ecs register-task-definition --cli-input-json file://aws-task-def.json
aws ecs create-service --cluster chronos --service-name chronos-api --task-definition chronos
```

### Kubernetes (Helm)

```bash
helm repo add chronos https://charts.chronos.dev
helm install chronos chronos/chronos \
  --set mongo.uri=$MONGO_URI \
  --set redis.host=$REDIS_HOST \
  --set kafka.bootstrapServers=$KAFKA_SERVERS
```

**Example `aws-task-def.json`:**
```json
{
  "family": "chronos-api",
  "networkMode": "awsvpc",
  "containerDefinitions": [{
    "name": "chronos-api",
    "image": "chronos-api:latest",
    "portMappings": [{"containerPort": 8000}],
    "environment": [
      {"name": "ENVIRONMENT", "value": "production"},
      {"name": "MONGO_URI", "value": "mongodb://..."},
      {"name": "REDIS_HOST", "value": "..."},
      {"name": "KAFKA_BOOTSTRAP_SERVERS", "value": "..."}
    ],
    "logConfiguration": {
      "logDriver": "awslogs",
      "options": {"awslogs-group": "/ecs/chronos"}
    }
  }]
}
```

## CI/CD Pipeline

The project includes GitHub Actions CI/CD (see `.github/workflows/ci.yml`):

| Stage | Description |
|-------|-------------|
| lint | Ruff and Black checks |
| typecheck | Mypy strict mode |
| test | Pytest with coverage |
| security | Safety and Bandit scans |
| build | Build Python package |
