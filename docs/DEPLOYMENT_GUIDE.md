# Network Troubleshooting Agent - Deployment Guide

**Version:** 1.0.0
**Last Updated:** 2026-01-23

---

## Table of Contents

1. [Pre-Deployment Checklist](#pre-deployment-checklist)
2. [Local Development Deployment](#local-development-deployment)
3. [Docker Deployment](#docker-deployment)
4. [Kubernetes Deployment](#kubernetes-deployment)
5. [AWS ECS Deployment](#aws-ecs-deployment)
6. [Azure Container Instances Deployment](#azure-container-instances-deployment)
7. [Configuration Management](#configuration-management)
8. [Monitoring & Logging](#monitoring--logging)
9. [High Availability Setup](#high-availability-setup)
10. [Backup & Disaster Recovery](#backup--disaster-recovery)

---

## 1. Pre-Deployment Checklist

### 1.1 Infrastructure Requirements

- [ ] **Compute**: Minimum 2 vCPU, 4GB RAM
- [ ] **Storage**: 10GB disk space
- [ ] **Network**: Outbound HTTPS (443) to:
  - api.anthropic.com
  - *.atlassian.net
  - management.azure.com (if using Azure)
  - *.amazonaws.com (if using AWS)
- [ ] **Python**: Version 3.8 or higher

### 1.2 Access & Permissions

- [ ] Anthropic Claude AI API key with sufficient quota
- [ ] JIRA Service Desk API token with permissions:
  - Read issues
  - Add comments
  - Update issues
  - Transition issues
- [ ] Confluence API token with permissions:
  - Read pages
  - Search spaces
- [ ] Azure Service Principal (if using Azure) with role:
  - Network Contributor (or custom read-only role)
- [ ] AWS IAM credentials (if using AWS) with policies:
  - AmazonEC2ReadOnlyAccess
  - AmazonVPCReadOnlyAccess

### 1.3 Security Requirements

- [ ] Secrets management solution (AWS Secrets Manager, Azure Key Vault, HashiCorp Vault)
- [ ] TLS/SSL certificates (if exposing webhooks)
- [ ] Network security groups/firewalls configured
- [ ] Audit logging enabled
- [ ] Backup strategy defined

---

## 2. Local Development Deployment

### 2.1 Setup

```bash
# Clone repository
git clone https://github.com/your-org/3E.git
cd 3E

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # Linux/macOS
# venv\Scripts\activate   # Windows

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your credentials
nano .env
```

### 2.2 Validate Configuration

```bash
# Test configuration loading
python -c "from src.config import get_settings; settings = get_settings(); print('Configuration OK')"

# Run connectivity tests
python <<EOF
from src.config import get_settings
from src.integrations import JiraServiceDeskClient, ConfluenceClient

settings = get_settings()

# Test JIRA
try:
    jira = JiraServiceDeskClient(
        url=settings.jira_url,
        email=settings.jira_email,
        api_token=settings.jira_api_token,
        project_key=settings.jira_project_key
    )
    print("✓ JIRA connection OK")
except Exception as e:
    print(f"✗ JIRA connection failed: {e}")

# Test Confluence
try:
    confluence = ConfluenceClient(
        url=settings.confluence_url,
        email=settings.confluence_email,
        api_token=settings.confluence_api_token,
        space_key=settings.confluence_space_key
    )
    print("✓ Confluence connection OK")
except Exception as e:
    print(f"✗ Confluence connection failed: {e}")

print("\nConfiguration validation complete!")
EOF
```

### 2.3 Run Development Server

```bash
# Process a test ticket
python main.py --ticket NETOPS-TEST-001 --dry-run --verbose

# Interactive mode
python main.py --ticket NETOPS-TEST-001 --interactive
```

---

## 3. Docker Deployment

### 3.1 Create Dockerfile

```dockerfile
# Dockerfile
FROM python:3.10-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    git \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create logs directory
RUN mkdir -p /app/logs

# Set Python path
ENV PYTHONPATH=/app

# Create non-root user
RUN useradd -m -u 1000 agent && \
    chown -R agent:agent /app
USER agent

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD python -c "from src.config import get_settings; get_settings()" || exit 1

# Default command
ENTRYPOINT ["python", "main.py"]
CMD ["--help"]
```

### 3.2 Build Image

```bash
# Build image
docker build -t network-troubleshoot-agent:latest .

# Tag for registry
docker tag network-troubleshoot-agent:latest \
    your-registry.azurecr.io/network-troubleshoot-agent:1.0.0

# Push to registry
docker push your-registry.azurecr.io/network-troubleshoot-agent:1.0.0
```

### 3.3 Run Container

```bash
# Run with env file
docker run -it --rm \
    --name network-agent \
    --env-file .env \
    -v $(pwd)/logs:/app/logs \
    network-troubleshoot-agent:latest \
    --ticket NETOPS-123

# Run as daemon
docker run -d \
    --name network-agent \
    --restart unless-stopped \
    --env-file .env \
    -v $(pwd)/logs:/app/logs \
    network-troubleshoot-agent:latest \
    --ticket NETOPS-123
```

### 3.4 Docker Compose

```yaml
# docker-compose.yml
version: '3.8'

services:
  agent:
    build: .
    image: network-troubleshoot-agent:latest
    container_name: network-agent
    restart: unless-stopped
    env_file:
      - .env
    volumes:
      - ./logs:/app/logs
      - ./config:/app/config:ro
    networks:
      - agent-network
    healthcheck:
      test: ["CMD", "python", "-c", "from src.config import get_settings; get_settings()"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 40s
    logging:
      driver: "json-file"
      options:
        max-size: "10m"
        max-file: "3"

  # Optional: Add monitoring
  prometheus:
    image: prom/prometheus:latest
    container_name: prometheus
    ports:
      - "9090:9090"
    volumes:
      - ./monitoring/prometheus.yml:/etc/prometheus/prometheus.yml
      - prometheus-data:/prometheus
    networks:
      - agent-network

  grafana:
    image: grafana/grafana:latest
    container_name: grafana
    ports:
      - "3000:3000"
    environment:
      - GF_SECURITY_ADMIN_PASSWORD=admin
    volumes:
      - grafana-data:/var/lib/grafana
    networks:
      - agent-network

networks:
  agent-network:
    driver: bridge

volumes:
  prometheus-data:
  grafana-data:
```

Deploy with Docker Compose:

```bash
# Start services
docker-compose up -d

# View logs
docker-compose logs -f agent

# Stop services
docker-compose down

# Rebuild and restart
docker-compose up -d --build
```

---

## 4. Kubernetes Deployment

### 4.1 Create Namespace

```yaml
# k8s/namespace.yaml
apiVersion: v1
kind: Namespace
metadata:
  name: network-automation
  labels:
    name: network-automation
```

```bash
kubectl apply -f k8s/namespace.yaml
```

### 4.2 Create Secrets

```bash
# Create from .env file
kubectl create secret generic agent-credentials \
    --from-env-file=.env \
    -n network-automation

# Or create manually
kubectl create secret generic agent-credentials \
    --from-literal=ANTHROPIC_API_KEY='your-key' \
    --from-literal=JIRA_API_TOKEN='your-token' \
    --from-literal=JIRA_EMAIL='your-email' \
    --from-literal=JIRA_URL='https://company.atlassian.net' \
    --from-literal=CONFLUENCE_API_TOKEN='your-token' \
    --from-literal=CONFLUENCE_EMAIL='your-email' \
    --from-literal=CONFLUENCE_URL='https://company.atlassian.net/wiki' \
    -n network-automation
```

### 4.3 Create ConfigMap

```yaml
# k8s/configmap.yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: agent-config
  namespace: network-automation
data:
  LOG_LEVEL: "INFO"
  AGENT_MODE: "autonomous"
  DRY_RUN: "false"
  AUTO_REMEDIATE: "false"
  JIRA_PROJECT_KEY: "NETOPS"
  CONFLUENCE_SPACE_KEY: "NETDOCS"
  AWS_DEFAULT_REGION: "us-east-1"
```

```bash
kubectl apply -f k8s/configmap.yaml
```

### 4.4 Create Persistent Volume

```yaml
# k8s/pvc.yaml
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: agent-logs-pvc
  namespace: network-automation
spec:
  accessModes:
    - ReadWriteOnce
  resources:
    requests:
      storage: 10Gi
  storageClassName: standard  # Adjust based on your cluster
```

```bash
kubectl apply -f k8s/pvc.yaml
```

### 4.5 Create Deployment

```yaml
# k8s/deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: network-troubleshoot-agent
  namespace: network-automation
  labels:
    app: network-agent
spec:
  replicas: 1
  selector:
    matchLabels:
      app: network-agent
  template:
    metadata:
      labels:
        app: network-agent
    spec:
      serviceAccountName: network-agent-sa
      containers:
      - name: agent
        image: your-registry.azurecr.io/network-troubleshoot-agent:1.0.0
        imagePullPolicy: Always
        envFrom:
        - secretRef:
            name: agent-credentials
        - configMapRef:
            name: agent-config
        resources:
          requests:
            memory: "512Mi"
            cpu: "250m"
          limits:
            memory: "2Gi"
            cpu: "1000m"
        volumeMounts:
        - name: logs
          mountPath: /app/logs
        livenessProbe:
          exec:
            command:
            - python
            - -c
            - "from src.config import get_settings; get_settings()"
          initialDelaySeconds: 30
          periodSeconds: 30
          timeoutSeconds: 10
          failureThreshold: 3
        readinessProbe:
          exec:
            command:
            - python
            - -c
            - "from src.config import get_settings; get_settings()"
          initialDelaySeconds: 10
          periodSeconds: 10
          timeoutSeconds: 5
          failureThreshold: 3
      volumes:
      - name: logs
        persistentVolumeClaim:
          claimName: agent-logs-pvc
      restartPolicy: Always
```

```bash
kubectl apply -f k8s/deployment.yaml
```

### 4.6 Create Service (Optional - for webhook)

```yaml
# k8s/service.yaml
apiVersion: v1
kind: Service
metadata:
  name: network-agent-service
  namespace: network-automation
spec:
  selector:
    app: network-agent
  ports:
  - protocol: TCP
    port: 8080
    targetPort: 8080
  type: ClusterIP
---
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: network-agent-ingress
  namespace: network-automation
  annotations:
    cert-manager.io/cluster-issuer: letsencrypt-prod
spec:
  rules:
  - host: network-agent.company.com
    http:
      paths:
      - path: /webhook
        pathType: Prefix
        backend:
          service:
            name: network-agent-service
            port:
              number: 8080
  tls:
  - hosts:
    - network-agent.company.com
    secretName: network-agent-tls
```

```bash
kubectl apply -f k8s/service.yaml
```

### 4.7 Create CronJob (Scheduled Processing)

```yaml
# k8s/cronjob.yaml
apiVersion: batch/v1
kind: CronJob
metadata:
  name: network-agent-scheduler
  namespace: network-automation
spec:
  schedule: "*/15 * * * *"  # Every 15 minutes
  jobTemplate:
    spec:
      template:
        spec:
          serviceAccountName: network-agent-sa
          containers:
          - name: agent
            image: your-registry.azurecr.io/network-troubleshoot-agent:1.0.0
            command:
            - python
            - scripts/process_open_tickets.py
            envFrom:
            - secretRef:
                name: agent-credentials
            - configMapRef:
                name: agent-config
            resources:
              requests:
                memory: "512Mi"
                cpu: "250m"
              limits:
                memory: "2Gi"
                cpu: "1000m"
          restartPolicy: OnFailure
```

```bash
kubectl apply -f k8s/cronjob.yaml
```

### 4.8 Monitor Deployment

```bash
# Check deployment status
kubectl get deployments -n network-automation
kubectl get pods -n network-automation

# View logs
kubectl logs -f deployment/network-troubleshoot-agent -n network-automation

# Describe pod for issues
kubectl describe pod <pod-name> -n network-automation

# Execute commands in pod
kubectl exec -it <pod-name> -n network-automation -- /bin/bash
```

---

## 5. AWS ECS Deployment

### 5.1 Create ECS Task Definition

```json
{
  "family": "network-troubleshoot-agent",
  "networkMode": "awsvpc",
  "requiresCompatibilities": ["FARGATE"],
  "cpu": "512",
  "memory": "1024",
  "executionRoleArn": "arn:aws:iam::ACCOUNT_ID:role/ecsTaskExecutionRole",
  "taskRoleArn": "arn:aws:iam::ACCOUNT_ID:role/networkAgentTaskRole",
  "containerDefinitions": [
    {
      "name": "network-agent",
      "image": "ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com/network-agent:1.0.0",
      "essential": true,
      "logConfiguration": {
        "logDriver": "awslogs",
        "options": {
          "awslogs-group": "/ecs/network-agent",
          "awslogs-region": "us-east-1",
          "awslogs-stream-prefix": "ecs"
        }
      },
      "secrets": [
        {
          "name": "ANTHROPIC_API_KEY",
          "valueFrom": "arn:aws:secretsmanager:us-east-1:ACCOUNT_ID:secret:network-agent/anthropic-key"
        },
        {
          "name": "JIRA_API_TOKEN",
          "valueFrom": "arn:aws:secretsmanager:us-east-1:ACCOUNT_ID:secret:network-agent/jira-token"
        }
      ],
      "environment": [
        {"name": "LOG_LEVEL", "value": "INFO"},
        {"name": "DRY_RUN", "value": "false"}
      ]
    }
  ]
}
```

### 5.2 Create ECS Service

```bash
# Register task definition
aws ecs register-task-definition \
    --cli-input-json file://task-definition.json

# Create service
aws ecs create-service \
    --cluster network-automation \
    --service-name network-agent-service \
    --task-definition network-troubleshoot-agent:1 \
    --desired-count 1 \
    --launch-type FARGATE \
    --network-configuration "awsvpcConfiguration={subnets=[subnet-xxx],securityGroups=[sg-xxx],assignPublicIp=DISABLED}"
```

### 5.3 Create EventBridge Rule (Scheduled)

```bash
# Create rule
aws events put-rule \
    --name network-agent-scheduler \
    --schedule-expression "rate(15 minutes)" \
    --state ENABLED

# Add ECS target
aws events put-targets \
    --rule network-agent-scheduler \
    --targets "Id"="1","Arn"="arn:aws:ecs:us-east-1:ACCOUNT_ID:cluster/network-automation","RoleArn"="arn:aws:iam::ACCOUNT_ID:role/ecsEventsRole","EcsParameters"="{TaskDefinitionArn=arn:aws:ecs:us-east-1:ACCOUNT_ID:task-definition/network-troubleshoot-agent:1,TaskCount=1,LaunchType=FARGATE,NetworkConfiguration={awsvpcConfiguration={Subnets=[subnet-xxx],SecurityGroups=[sg-xxx],AssignPublicIp=DISABLED}}}"
```

---

## 6. Azure Container Instances Deployment

### 6.1 Create Azure Resources

```bash
# Create resource group
az group create \
    --name network-agent-rg \
    --location eastus

# Create container registry
az acr create \
    --resource-group network-agent-rg \
    --name yourregistryname \
    --sku Basic

# Push image
az acr login --name yourregistryname
docker tag network-troubleshoot-agent:latest \
    yourregistryname.azurecr.io/network-agent:1.0.0
docker push yourregistryname.azurecr.io/network-agent:1.0.0
```

### 6.2 Create Container Instance

```bash
# Create container instance
az container create \
    --resource-group network-agent-rg \
    --name network-agent \
    --image yourregistryname.azurecr.io/network-agent:1.0.0 \
    --cpu 1 \
    --memory 2 \
    --restart-policy OnFailure \
    --environment-variables \
        LOG_LEVEL=INFO \
        DRY_RUN=false \
    --secure-environment-variables \
        ANTHROPIC_API_KEY=$ANTHROPIC_API_KEY \
        JIRA_API_TOKEN=$JIRA_API_TOKEN \
    --registry-login-server yourregistryname.azurecr.io \
    --registry-username <registry-username> \
    --registry-password <registry-password>
```

### 6.3 Use Azure Key Vault for Secrets

```bash
# Create Key Vault
az keyvault create \
    --name network-agent-kv \
    --resource-group network-agent-rg \
    --location eastus

# Add secrets
az keyvault secret set \
    --vault-name network-agent-kv \
    --name anthropic-api-key \
    --value $ANTHROPIC_API_KEY

# Create managed identity
az identity create \
    --name network-agent-identity \
    --resource-group network-agent-rg

# Grant access to Key Vault
az keyvault set-policy \
    --name network-agent-kv \
    --object-id <identity-object-id> \
    --secret-permissions get list
```

---

## 7. Configuration Management

### 7.1 AWS Systems Manager Parameter Store

```bash
# Store secrets
aws ssm put-parameter \
    --name /network-agent/anthropic-api-key \
    --value "sk-ant-xxx" \
    --type SecureString

# Retrieve in application
import boto3
ssm = boto3.client('ssm')
response = ssm.get_parameter(
    Name='/network-agent/anthropic-api-key',
    WithDecryption=True
)
api_key = response['Parameter']['Value']
```

### 7.2 Azure Key Vault

```python
from azure.identity import DefaultAzureCredential
from azure.keyvault.secrets import SecretClient

credential = DefaultAzureCredential()
client = SecretClient(
    vault_url="https://network-agent-kv.vault.azure.net/",
    credential=credential
)

api_key = client.get_secret("anthropic-api-key").value
```

### 7.3 HashiCorp Vault

```python
import hvac

client = hvac.Client(url='https://vault.company.com')
client.auth.approle.login(
    role_id='xxx',
    secret_id='xxx'
)

secret = client.secrets.kv.v2.read_secret_version(
    path='network-agent/credentials'
)
api_key = secret['data']['data']['anthropic_api_key']
```

---

## 8. Monitoring & Logging

### 8.1 Application Logging

Configure structured logging:

```python
# src/utils/logger.py
import logging
import json

class JSONFormatter(logging.Formatter):
    def format(self, record):
        log_data = {
            "timestamp": self.formatTime(record),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno
        }
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)
        return json.dumps(log_data)
```

### 8.2 CloudWatch Logs (AWS)

```bash
# Create log group
aws logs create-log-group \
    --log-group-name /network-agent/production

# Set retention
aws logs put-retention-policy \
    --log-group-name /network-agent/production \
    --retention-in-days 30
```

### 8.3 Azure Monitor

```bash
# Create Log Analytics workspace
az monitor log-analytics workspace create \
    --resource-group network-agent-rg \
    --workspace-name network-agent-logs

# Configure container to send logs
az container create \
    --resource-group network-agent-rg \
    --name network-agent \
    --log-analytics-workspace <workspace-id> \
    --log-analytics-workspace-key <workspace-key>
```

### 8.4 Prometheus Metrics

```python
# metrics.py
from prometheus_client import start_http_server, Counter, Histogram

tickets_processed = Counter('tickets_processed_total', 'Total tickets processed')
processing_duration = Histogram('processing_duration_seconds', 'Processing time')

# Start metrics server
start_http_server(8000)
```

### 8.5 Grafana Dashboard

Import dashboard configuration for visualization of:
- Tickets processed
- Processing duration
- Error rates
- API call rates
- Resource utilization

---

## 9. High Availability Setup

### 9.1 Kubernetes HA Configuration

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: network-agent
spec:
  replicas: 3  # Multiple replicas
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxSurge: 1
      maxUnavailable: 1
  template:
    spec:
      affinity:
        podAntiAffinity:
          preferredDuringSchedulingIgnoredDuringExecution:
          - weight: 100
            podAffinityTerm:
              labelSelector:
                matchExpressions:
                - key: app
                  operator: In
                  values:
                  - network-agent
              topologyKey: kubernetes.io/hostname
```

### 9.2 Load Balancing

For webhook endpoints, use:
- AWS: Application Load Balancer
- Azure: Application Gateway
- Kubernetes: Ingress Controller

### 9.3 Circuit Breaker Pattern

```python
from circuitbreaker import circuit

@circuit(failure_threshold=5, recovery_timeout=60)
def call_external_api():
    # API call logic
    pass
```

---

## 10. Backup & Disaster Recovery

### 10.1 Configuration Backup

```bash
# Backup secrets
kubectl get secret agent-credentials -n network-automation -o yaml > backup/secrets.yaml

# Backup configmaps
kubectl get configmap agent-config -n network-automation -o yaml > backup/configmap.yaml
```

### 10.2 Log Archival

```bash
# AWS S3
aws s3 sync /app/logs s3://network-agent-logs/$(date +%Y-%m-%d)/

# Azure Blob Storage
az storage blob upload-batch \
    --destination logs \
    --source /app/logs \
    --account-name networkagentstorage
```

### 10.3 Disaster Recovery Plan

1. **RPO (Recovery Point Objective)**: 15 minutes
2. **RTO (Recovery Time Objective)**: 1 hour

**Recovery Steps:**
1. Deploy to secondary region/zone
2. Restore secrets from backup
3. Restore configuration
4. Validate connectivity
5. Resume operations

---

## Appendix: Production Readiness Checklist

### Pre-Production

- [ ] All credentials stored securely (no plaintext)
- [ ] Monitoring and alerting configured
- [ ] Log aggregation setup
- [ ] Backup strategy implemented
- [ ] Disaster recovery plan documented
- [ ] Load testing completed
- [ ] Security review passed
- [ ] Documentation complete

### Post-Deployment

- [ ] Health checks passing
- [ ] Metrics being collected
- [ ] Logs flowing to aggregation
- [ ] Alerts configured and tested
- [ ] Team trained on operations
- [ ] Runbooks created
- [ ] On-call rotation established

---

**Document Version:** 1.0.0
**Last Updated:** 2026-01-23
