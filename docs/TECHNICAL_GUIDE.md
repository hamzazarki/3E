# Network Troubleshooting Agent - Technical & Functional Guide

**Version:** 1.0.0
**Last Updated:** 2026-01-23

---

## Table of Contents

1. [Overview](#overview)
2. [Architecture](#architecture)
3. [Installation & Deployment](#installation--deployment)
4. [Configuration](#configuration)
5. [Usage Guide](#usage-guide)
6. [Workflows](#workflows)
7. [Integration Details](#integration-details)
8. [API Reference](#api-reference)
9. [Troubleshooting](#troubleshooting)
10. [Best Practices](#best-practices)
11. [Advanced Topics](#advanced-topics)

---

## 1. Overview

### 1.1 Purpose

The Network Troubleshooting Agent is an AI-powered automation tool that performs intelligent network diagnostics across multi-cloud environments (Azure, AWS) by integrating with JIRA Service Desk for ticket management and Confluence for knowledge base retrieval. The agent uses Claude AI (Anthropic) to analyze network issues and provide actionable recommendations.

### 1.2 Key Capabilities

- **Automated Ticket Processing**: Automatically processes JIRA Service Desk tickets
- **Intelligent Analysis**: Uses Claude AI for root cause analysis and recommendations
- **Multi-Cloud Diagnostics**: Supports Azure and AWS network troubleshooting
- **Knowledge Integration**: Leverages Confluence runbooks and past incidents
- **Pre-built Workflows**: Ready-to-use workflows for common network issues
- **Automated Reporting**: Updates tickets with findings and recommendations

### 1.3 Use Cases

- **Connectivity Issues**: Diagnose TCP/UDP connectivity between resources
- **DNS Problems**: Troubleshoot DNS resolution failures
- **Firewall/Security**: Analyze NSG/security group misconfigurations
- **Routing Issues**: Identify route table and peering problems
- **Performance**: Investigate network latency and throughput issues
- **Compliance**: Verify network configurations against baselines

---

## 2. Architecture

### 2.1 System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    Network Troubleshooting Agent                 │
│                                                                  │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │              Agent Orchestrator (Claude AI)               │  │
│  │  • Ticket Analysis                                        │  │
│  │  • Strategy Determination                                 │  │
│  │  • Workflow Coordination                                  │  │
│  │  • Findings Analysis                                      │  │
│  └──────────────────────────────────────────────────────────┘  │
│                              ↓                                   │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │                  Workflow Engine                         │   │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌─────────┐│   │
│  │  │Connectivity│  │Firewall │  │ Routing  │  │   DNS   ││   │
│  │  │   Check   │  │ Analysis│  │  Check   │  │Resolution││   │
│  │  └──────────┘  └──────────┘  └──────────┘  └─────────┘│   │
│  └─────────────────────────────────────────────────────────┘   │
│                              ↓                                   │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │              Integration Layer                           │   │
│  │  ┌──────────┐  ┌──────────┐  ┌────────┐  ┌──────────┐ │   │
│  │  │   JIRA   │  │Confluence│  │ Azure  │  │   AWS    │ │   │
│  │  │  Service │  │          │  │Network │  │ Network  │ │   │
│  │  │   Desk   │  │          │  │  APIs  │  │   APIs   │ │   │
│  │  └──────────┘  └──────────┘  └────────┘  └──────────┘ │   │
│  └─────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
```

### 2.2 Component Overview

| Component | Purpose | Technology |
|-----------|---------|------------|
| Agent Orchestrator | Main control logic, uses Claude AI | Python, Anthropic SDK |
| Workflow Engine | Executes troubleshooting workflows | Python |
| JIRA Client | Ticket management | atlassian-python-api |
| Confluence Client | Knowledge retrieval | atlassian-python-api |
| Azure Client | Azure network diagnostics | azure-sdk |
| AWS Client | AWS network diagnostics | boto3 |
| Configuration | Settings management | Pydantic |
| Logging | Structured logging | Python logging, colorama |

### 2.3 Data Flow

```
1. JIRA Ticket Created
        ↓
2. Agent Fetches Ticket
        ↓
3. Claude AI Analyzes Ticket → Determines Strategy
        ↓
4. Search Confluence → Retrieve Runbooks & Past Incidents
        ↓
5. Execute Cloud Checks → Azure/AWS API Calls
        ↓
6. Claude AI Analyzes Findings → Generate Recommendations
        ↓
7. Update JIRA Ticket → Add Comments & Update Status
```

---

## 3. Installation & Deployment

### 3.1 System Requirements

**Minimum Requirements:**
- Python 3.8 or higher
- 2 GB RAM
- 500 MB disk space
- Internet connectivity

**Recommended Requirements:**
- Python 3.10+
- 4 GB RAM
- 1 GB disk space
- Stable internet connection

**Operating Systems:**
- Linux (Ubuntu 20.04+, RHEL 8+, Debian 11+)
- macOS (10.15+)
- Windows (10/11 with WSL2 recommended)

### 3.2 Prerequisites

Before installation, ensure you have:

1. **API Credentials:**
   - Anthropic Claude AI API key
   - JIRA Service Desk API token
   - Confluence API token
   - Azure Service Principal (optional)
   - AWS IAM credentials (optional)

2. **Network Access:**
   - Access to Atlassian APIs (*.atlassian.net)
   - Access to Anthropic API (api.anthropic.com)
   - Access to Azure/AWS APIs (if using cloud integrations)

3. **Permissions:**
   - JIRA: Read tickets, add comments, update status
   - Confluence: Read pages, search spaces
   - Azure: Network Contributor or Reader role
   - AWS: EC2 and VPC read permissions

### 3.3 Installation Steps

#### Step 1: Clone Repository

```bash
# Clone the repository
git clone https://github.com/your-org/3E.git
cd 3E

# Verify contents
ls -la
```

#### Step 2: Create Virtual Environment

```bash
# Create virtual environment
python3 -m venv venv

# Activate virtual environment
# Linux/macOS:
source venv/bin/activate

# Windows (PowerShell):
.\venv\Scripts\Activate.ps1

# Windows (CMD):
venv\Scripts\activate.bat

# Verify activation
which python  # Should show venv/bin/python
```

#### Step 3: Install Dependencies

```bash
# Upgrade pip
pip install --upgrade pip

# Install required packages
pip install -r requirements.txt

# Verify installation
pip list | grep -E "anthropic|atlassian|azure|boto3"
```

#### Step 4: Configure Environment

```bash
# Copy example configuration
cp .env.example .env

# Edit configuration (use your preferred editor)
nano .env
# or
vim .env
# or
code .env  # VS Code
```

#### Step 5: Verify Installation

```bash
# Test configuration loading
python -c "from src.config import get_settings; print('Configuration loaded successfully')"

# Check Python path
export PYTHONPATH="${PYTHONPATH}:$(pwd)"

# Run basic validation
python -c "from src.agent import NetworkTroubleshootingAgent; print('Agent imported successfully')"
```

### 3.4 Docker Deployment (Optional)

#### Create Dockerfile

```dockerfile
# Dockerfile
FROM python:3.10-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    git \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Set Python path
ENV PYTHONPATH=/app

# Run as non-root user
RUN useradd -m -u 1000 agent && chown -R agent:agent /app
USER agent

# Default command
CMD ["python", "main.py"]
```

#### Build and Run

```bash
# Build Docker image
docker build -t network-troubleshoot-agent:latest .

# Run container
docker run -it --rm \
  --env-file .env \
  -v $(pwd)/logs:/app/logs \
  network-troubleshoot-agent:latest \
  python main.py --ticket NETOPS-123
```

#### Docker Compose (For Production)

```yaml
# docker-compose.yml
version: '3.8'

services:
  agent:
    build: .
    container_name: network-agent
    env_file:
      - .env
    volumes:
      - ./logs:/app/logs
      - ./config:/app/config
    restart: unless-stopped
    command: python main.py --daemon
```

### 3.5 Kubernetes Deployment

#### Create Kubernetes Manifests

```yaml
# k8s/deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: network-troubleshoot-agent
  namespace: automation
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
      containers:
      - name: agent
        image: your-registry/network-troubleshoot-agent:latest
        envFrom:
        - secretRef:
            name: agent-credentials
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
      volumes:
      - name: logs
        persistentVolumeClaim:
          claimName: agent-logs-pvc
---
apiVersion: v1
kind: Secret
metadata:
  name: agent-credentials
  namespace: automation
type: Opaque
stringData:
  ANTHROPIC_API_KEY: "your-key-here"
  JIRA_API_TOKEN: "your-token-here"
  # Add other credentials
```

#### Deploy to Kubernetes

```bash
# Create namespace
kubectl create namespace automation

# Create secret
kubectl create secret generic agent-credentials \
  --from-env-file=.env \
  -n automation

# Apply deployment
kubectl apply -f k8s/deployment.yaml

# Check status
kubectl get pods -n automation
kubectl logs -f deployment/network-troubleshoot-agent -n automation
```

---

## 4. Configuration

### 4.1 Environment Variables

#### Required Variables

```bash
# Claude AI Configuration
ANTHROPIC_API_KEY=sk-ant-xxxxxxxxxxxxx
# Get from: https://console.anthropic.com

# JIRA Service Desk Configuration
JIRA_URL=https://your-company.atlassian.net
JIRA_EMAIL=automation@your-company.com
JIRA_API_TOKEN=ATATTxxxxxxxxxxxxxx
JIRA_PROJECT_KEY=NETOPS
# Get token from: https://id.atlassian.com/manage-profile/security/api-tokens

# Confluence Configuration
CONFLUENCE_URL=https://your-company.atlassian.net/wiki
CONFLUENCE_EMAIL=automation@your-company.com
CONFLUENCE_API_TOKEN=ATATTxxxxxxxxxxxxxx
CONFLUENCE_SPACE_KEY=NETDOCS
```

#### Optional Cloud Variables

```bash
# Azure Configuration (Optional)
AZURE_SUBSCRIPTION_ID=xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
AZURE_TENANT_ID=xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
AZURE_CLIENT_ID=xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
AZURE_CLIENT_SECRET=xxxxxxxxxxxxxxxxxxxxx

# AWS Configuration (Optional)
AWS_ACCESS_KEY_ID=AKIAxxxxxxxxxxxxxxxx
AWS_SECRET_ACCESS_KEY=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
AWS_DEFAULT_REGION=us-east-1
AWS_SESSION_TOKEN=  # Optional for temporary credentials
```

#### Agent Behavior Variables

```bash
# Logging Configuration
LOG_LEVEL=INFO  # DEBUG, INFO, WARNING, ERROR, CRITICAL

# Agent Mode
AGENT_MODE=interactive  # interactive or autonomous
# interactive: Requires confirmation before actions
# autonomous: Fully automated

# Safety Settings
AUTO_REMEDIATE=false  # Enable automatic fixes (USE WITH CAUTION)
DRY_RUN=true  # Prevent actual changes (recommended for testing)

# Webhook Configuration (Optional)
WEBHOOK_SECRET=your-webhook-secret-here
WEBHOOK_PORT=8080
```

### 4.2 Configuration Validation

```python
# validate_config.py
from src.config import get_settings

def validate_configuration():
    """Validate all configuration settings."""
    settings = get_settings()

    print("Validating configuration...")

    # Check required settings
    required_checks = [
        ("Anthropic API Key", settings.anthropic_api_key),
        ("JIRA URL", settings.jira_url),
        ("JIRA Email", settings.jira_email),
        ("JIRA API Token", settings.jira_api_token),
        ("Confluence URL", settings.confluence_url),
    ]

    for name, value in required_checks:
        if value:
            print(f"✓ {name}: Configured")
        else:
            print(f"✗ {name}: MISSING")

    # Check optional cloud settings
    if settings.has_azure_credentials():
        print("✓ Azure: Configured")
    else:
        print("⚠ Azure: Not configured (optional)")

    if settings.has_aws_credentials():
        print("✓ AWS: Configured")
    else:
        print("⚠ AWS: Not configured (optional)")

    print("\nConfiguration validation complete!")

if __name__ == "__main__":
    validate_configuration()
```

Run validation:
```bash
python validate_config.py
```

### 4.3 Credential Management

#### Azure Service Principal Setup

```bash
# Login to Azure
az login

# Create Service Principal
az ad sp create-for-rbac \
  --name "network-troubleshoot-agent" \
  --role "Network Contributor" \
  --scopes /subscriptions/{SUBSCRIPTION_ID} \
  --query "{client_id:appId, client_secret:password, tenant_id:tenant}"

# Alternative: Reader role for read-only access
az ad sp create-for-rbac \
  --name "network-troubleshoot-agent-ro" \
  --role "Reader" \
  --scopes /subscriptions/{SUBSCRIPTION_ID}

# Test access
az login --service-principal \
  -u {CLIENT_ID} \
  -p {CLIENT_SECRET} \
  --tenant {TENANT_ID}

az network vnet list --subscription {SUBSCRIPTION_ID}
```

#### AWS IAM User Setup

```bash
# Create IAM policy
cat > network-agent-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "ec2:Describe*",
        "vpc:Describe*"
      ],
      "Resource": "*"
    }
  ]
}
EOF

# Create IAM user
aws iam create-user --user-name network-troubleshoot-agent

# Attach policy
aws iam put-user-policy \
  --user-name network-troubleshoot-agent \
  --policy-name NetworkReadOnly \
  --policy-document file://network-agent-policy.json

# Create access keys
aws iam create-access-key --user-name network-troubleshoot-agent

# Test access
export AWS_ACCESS_KEY_ID=xxx
export AWS_SECRET_ACCESS_KEY=xxx
aws ec2 describe-vpcs --region us-east-1
```

---

## 5. Usage Guide

### 5.1 Command-Line Interface

#### Basic Usage

```bash
# Process a single ticket
python main.py --ticket NETOPS-123

# Interactive mode (prompts for confirmation)
python main.py --ticket NETOPS-123 --interactive

# Dry run (no actual changes)
python main.py --ticket NETOPS-123 --dry-run

# Verbose output
python main.py --ticket NETOPS-123 --verbose

# Specify log file
python main.py --ticket NETOPS-123 --log-file troubleshoot.log
```

#### Advanced Options

```bash
# Run specific workflow
python main.py --workflow connectivity --ticket NETOPS-123

# Process multiple tickets
python main.py --tickets NETOPS-123,NETOPS-124,NETOPS-125

# Batch mode from file
python main.py --batch-file tickets.txt

# Generate report only (no JIRA update)
python main.py --ticket NETOPS-123 --report-only --output report.md

# Enable auto-remediation (USE WITH CAUTION)
python main.py --ticket NETOPS-123 --auto-remediate
```

### 5.2 Python API Usage

#### Example 1: Basic Ticket Processing

```python
from src.agent import NetworkTroubleshootingAgent
from src.config import get_settings
from src.utils.logger import setup_logging

# Setup logging
setup_logging(level="INFO")

# Initialize agent
agent = NetworkTroubleshootingAgent()

# Process ticket
results = agent.process_ticket("NETOPS-123")

# Access results
print(f"Status: {results['status']}")
print(f"Issue Type: {results['strategy']['issue_type']}")
print(f"Analysis: {results['analysis']['analysis']}")
```

#### Example 2: Custom Workflow Execution

```python
from src.agent.workflows import ConnectivityCheckWorkflow
from src.integrations import AWSNetworkClient
from src.config import get_settings

settings = get_settings()

# Initialize AWS client
aws = AWSNetworkClient(
    access_key_id=settings.aws_access_key_id,
    secret_access_key=settings.aws_secret_access_key,
    region="us-east-1"
)

# Create workflow
workflow = ConnectivityCheckWorkflow(aws_client=aws)

# Define parameters
params = {
    "source_ip": "10.0.1.10",
    "destination_ip": "10.0.2.20",
    "destination_port": 8080,
    "protocol": "tcp",
    "cloud_platform": "aws",
    "resource_ids": {
        "source_instance_id": "i-1234567890abcdef0"
    }
}

# Execute workflow
results = workflow.execute(params)

# Generate report
report = workflow.generate_report(results)
print(report)

# Check for issues
for finding in results['findings']:
    if finding['severity'] in ['CRITICAL', 'HIGH']:
        print(f"⚠️  {finding['title']}: {finding['description']}")
```

#### Example 3: Confluence Knowledge Search

```python
from src.integrations import ConfluenceClient
from src.config import get_settings

settings = get_settings()

# Initialize Confluence client
confluence = ConfluenceClient(
    url=settings.confluence_url,
    email=settings.confluence_email,
    api_token=settings.confluence_api_token,
    space_key="NETDOCS"
)

# Search for runbooks
runbooks = confluence.search_runbooks("connectivity")

print(f"Found {len(runbooks)} runbooks:")
for runbook in runbooks:
    print(f"  - {runbook['title']}")
    print(f"    URL: {runbook['url']}")

    # Get full content
    content = confluence.get_page_content(runbook['id'])
    print(f"    Last updated: {content['last_updated']}")
    print()

# Search for similar incidents
incidents = confluence.search_similar_incidents(
    keywords=["port 8080", "connection timeout"],
    limit=5
)

print(f"\nFound {len(incidents)} similar incidents:")
for incident in incidents:
    print(f"  - {incident['title']}")
    print(f"    URL: {incident['url']}")
```

#### Example 4: Azure Network Diagnostics

```python
from src.integrations import AzureNetworkClient
from src.config import get_settings

settings = get_settings()

# Initialize Azure client
azure = AzureNetworkClient(
    subscription_id=settings.azure_subscription_id,
    tenant_id=settings.azure_tenant_id,
    client_id=settings.azure_client_id,
    client_secret=settings.azure_client_secret
)

# Check NSG rules
nsg_analysis = azure.check_nsg_rules(
    resource_group="production-rg",
    nsg_name="web-tier-nsg",
    source_ip="10.0.1.10",
    dest_ip="10.0.2.20",
    port=8080,
    protocol="TCP"
)

print(f"NSG Analysis for {nsg_analysis['nsg_name']}:")
print(f"  Location: {nsg_analysis['location']}")
print(f"  Blocking rules: {len(nsg_analysis['blocking_rules'])}")
print(f"  Allowing rules: {len(nsg_analysis['allowing_rules'])}")
print(f"  Recommendation: {nsg_analysis['recommendation']}")

# Check route table
route_analysis = azure.check_route_table(
    resource_group="production-rg",
    route_table_name="web-tier-rt",
    destination_ip="10.0.2.20"
)

print(f"\nRoute Table Analysis:")
print(f"  Routes found: {len(route_analysis['matching_routes'])}")
for route in route_analysis['matching_routes']:
    print(f"    - {route['name']}: {route['address_prefix']} → {route['next_hop_type']}")
```

### 5.3 Interactive Mode

```python
# Run interactive troubleshooting
agent = NetworkTroubleshootingAgent()
agent.interactive_troubleshoot("NETOPS-123")
```

**Interactive mode provides:**
- Step-by-step progress display
- Real-time findings presentation
- Confirmation prompts before actions
- Detailed output for each check

**Sample Output:**
```
================================================================================
Network Troubleshooting Agent - Interactive Mode
Ticket: NETOPS-123
================================================================================

Fetching ticket details...
✓ Ticket fetched successfully

Summary: Cannot connect to backend service on port 8080
Priority: High
Reporter: john.doe@company.com

--- Troubleshooting Strategy ---
Issue Type: connectivity
Cloud Platforms: AWS, Azure

--- Confluence Knowledge ---
✓ Found 3 runbooks
✓ Found 2 similar incidents

--- Cloud Checks ---
Checking AWS resources...
  ✓ Instance configuration retrieved
  ✓ Security group analyzed
  ⚠ No inbound rule for port 8080
  ✓ Route table checked

--- Analysis ---
Root Cause: Security group sg-0123456 is blocking inbound traffic on port 8080

Recommendation:
Add inbound rule to security group sg-0123456:
  Type: Custom TCP
  Port: 8080
  Source: 10.0.1.0/24

================================================================================
Troubleshooting complete!
================================================================================

Update JIRA ticket? [y/N]: y
✓ JIRA ticket updated with findings
```

---

## 6. Workflows

### 6.1 Connectivity Check Workflow

**Purpose:** Diagnose connectivity issues between source and destination

**Checks Performed:**
- Source instance/VM configuration
- Destination reachability
- Security groups/NSGs
- Network ACLs
- Route tables
- VPC/VNet peering

**Usage:**

```python
from src.agent.workflows import ConnectivityCheckWorkflow

workflow = ConnectivityCheckWorkflow(azure_client=azure, aws_client=aws)

results = workflow.execute({
    "source_ip": "10.0.1.10",
    "destination_ip": "10.0.2.20",
    "destination_port": 443,
    "protocol": "tcp",
    "cloud_platform": "aws",
    "resource_ids": {
        "source_instance_id": "i-1234567890abcdef0"
    }
})
```

**Output Structure:**
```json
{
  "workflow": "connectivity_check",
  "checks": [
    {"name": "Instance Network Config", "status": "SUCCESS"},
    {"name": "Security Group sg-123", "status": "SUCCESS"}
  ],
  "findings": [
    {
      "severity": "HIGH",
      "title": "Security Group Blocking Traffic",
      "description": "No inbound rule for port 443"
    }
  ],
  "recommendations": [
    "Add inbound rule: TCP 443 from 10.0.1.0/24"
  ]
}
```

### 6.2 DNS Resolution Workflow

**Purpose:** Troubleshoot DNS resolution issues

**Checks Performed:**
- DNS resolution test
- DNS server configuration
- Private DNS zones (Azure)
- Route 53 hosted zones (AWS)
- DNS cache issues

**Usage:**

```python
from src.agent.workflows import DNSResolutionWorkflow

workflow = DNSResolutionWorkflow()

results = workflow.execute({
    "hostname": "api.internal.company.com",
    "expected_ip": "10.0.2.20",
    "dns_servers": ["10.0.0.2", "10.0.0.3"]
})
```

### 6.3 Firewall Analysis Workflow

**Purpose:** Analyze firewall rules and security groups

**Checks Performed:**
- NSG rules (Azure)
- Security group rules (AWS)
- Network ACL rules (AWS)
- Rule priorities and conflicts
- Deny vs allow rule analysis

**Usage:**

```python
from src.agent.workflows import FirewallAnalysisWorkflow

workflow = FirewallAnalysisWorkflow(azure_client=azure, aws_client=aws)

results = workflow.execute({
    "source_ip": "10.0.1.10",
    "destination_ip": "10.0.2.20",
    "destination_port": 8080,
    "protocol": "tcp",
    "cloud_platform": "azure",
    "resource_ids": {
        "nsg_resource_group": "production-rg",
        "nsg_name": "web-tier-nsg"
    }
})
```

### 6.4 Routing Check Workflow

**Purpose:** Diagnose routing issues

**Checks Performed:**
- Route table configuration
- VPC/VNet peering status
- VPN gateway connectivity
- Transit gateway configuration
- BGP route propagation

**Usage:**

```python
from src.agent.workflows import RoutingCheckWorkflow

workflow = RoutingCheckWorkflow(azure_client=azure, aws_client=aws)

results = workflow.execute({
    "destination_ip": "10.0.2.20",
    "cloud_platform": "aws",
    "resource_ids": {
        "subnet_id": "subnet-abc123",
        "vpc_id": "vpc-xyz789"
    }
})
```

### 6.5 Custom Workflow Creation

Create your own workflow by extending the base class:

```python
from typing import Dict, Any
from src.utils.logger import get_logger

logger = get_logger(__name__)


class CustomWorkflow:
    """Custom troubleshooting workflow."""

    def __init__(self, azure_client=None, aws_client=None):
        self.azure = azure_client
        self.aws = aws_client

    def execute(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Execute custom workflow."""
        logger.info("Executing custom workflow")

        results = {
            "workflow": "custom_workflow",
            "checks": [],
            "findings": [],
            "recommendations": []
        }

        # Your custom logic here
        # ...

        return results

    def generate_report(self, results: Dict[str, Any]) -> str:
        """Generate report from results."""
        # Your report generation logic
        return "Custom Report"
```

---

## 7. Integration Details

### 7.1 JIRA Service Desk Integration

**Capabilities:**
- Fetch ticket details
- Add comments
- Update ticket status
- Add labels
- Attach files
- Search tickets
- Transition tickets

**Example Operations:**

```python
from src.integrations import JiraServiceDeskClient

jira = JiraServiceDeskClient(
    url="https://company.atlassian.net",
    email="automation@company.com",
    api_token="your-token",
    project_key="NETOPS"
)

# Get ticket
ticket = jira.get_ticket("NETOPS-123")

# Add comment
jira.add_comment(
    "NETOPS-123",
    "Network troubleshooting analysis:\n\n[Analysis details...]"
)

# Add label
jira.add_label("NETOPS-123", "auto-analyzed")

# Transition ticket
jira.transition_ticket("NETOPS-123", "In Progress")

# Search tickets
tickets = jira.search_tickets(
    'project = NETOPS AND status = "Open" AND labels = "network"',
    max_results=50
)
```

**Webhook Setup (Optional):**

```python
# webhook_server.py
from flask import Flask, request
from src.agent import NetworkTroubleshootingAgent

app = Flask(__name__)
agent = NetworkTroubleshootingAgent()

@app.route('/webhook/jira', methods=['POST'])
def jira_webhook():
    """Handle JIRA webhook events."""
    data = request.json

    # Verify webhook secret
    if request.headers.get('X-Webhook-Secret') != WEBHOOK_SECRET:
        return "Unauthorized", 401

    # Process ticket creation event
    if data['webhookEvent'] == 'jira:issue_created':
        ticket_key = data['issue']['key']

        # Process ticket in background
        agent.process_ticket(ticket_key)

        return {"status": "processing"}, 200

    return {"status": "ignored"}, 200

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080)
```

### 7.2 Confluence Integration

**Capabilities:**
- Search pages by keywords
- Get page content
- Search runbooks
- Find similar incidents
- Get network diagrams
- Extract configuration baselines

**Best Practices:**

1. **Organize Runbooks:** Use consistent naming and labels
   - Example: "Runbook: Connectivity Issues - AWS"
   - Labels: `runbook`, `connectivity`, `aws`

2. **Document Incidents:** Create postmortem pages
   - Example: "Incident: 2024-01-15 - API Timeout"
   - Labels: `incident`, `postmortem`, `api`

3. **Maintain Network Diagrams:** Keep architecture docs updated
   - Example: "Network Architecture - Production Environment"
   - Labels: `architecture`, `network`, `production`

### 7.3 Azure Integration

**Supported Resources:**
- Virtual Networks
- Network Security Groups
- Route Tables
- Virtual Machines
- Network Interfaces
- Public IP Addresses
- VNet Peering
- Application Gateways
- Load Balancers

**Permissions Required:**

```json
{
  "actions": [
    "Microsoft.Network/*/read",
    "Microsoft.Compute/*/read",
    "Microsoft.Resources/*/read"
  ]
}
```

### 7.4 AWS Integration

**Supported Resources:**
- VPCs
- Security Groups
- Network ACLs
- Route Tables
- EC2 Instances
- Network Interfaces
- Elastic IPs
- VPC Peering
- Transit Gateways
- VPN Gateways

**IAM Policy:**

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "ec2:Describe*",
        "ec2:Get*"
      ],
      "Resource": "*"
    }
  ]
}
```

---

## 8. API Reference

### 8.1 Agent Orchestrator API

```python
class NetworkTroubleshootingAgent:
    """Main agent orchestrator."""

    def __init__(self):
        """Initialize agent with configured clients."""

    def process_ticket(self, ticket_key: str) -> Dict[str, Any]:
        """
        Process a JIRA ticket and perform troubleshooting.

        Args:
            ticket_key: JIRA ticket key (e.g., 'NETOPS-123')

        Returns:
            Dict containing:
                - status: 'completed' or 'failed'
                - strategy: Troubleshooting strategy
                - knowledge: Confluence findings
                - cloud_findings: Cloud resource analysis
                - analysis: Claude AI analysis and recommendations
        """

    def interactive_troubleshoot(self, ticket_key: str) -> None:
        """
        Run interactive troubleshooting session.

        Args:
            ticket_key: JIRA ticket key
        """
```

### 8.2 Workflow API

```python
class BaseWorkflow:
    """Base class for troubleshooting workflows."""

    def execute(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute workflow with given parameters.

        Args:
            params: Workflow-specific parameters

        Returns:
            Results dictionary with checks, findings, recommendations
        """

    def generate_report(self, results: Dict[str, Any]) -> str:
        """
        Generate human-readable report.

        Args:
            results: Workflow execution results

        Returns:
            Markdown-formatted report string
        """
```

### 8.3 Client APIs

See integration documentation for detailed client APIs.

---

## 9. Troubleshooting

### 9.1 Common Issues

#### Issue: Import Errors

**Problem:**
```
ModuleNotFoundError: No module named 'src'
```

**Solution:**
```bash
# Set PYTHONPATH
export PYTHONPATH="${PYTHONPATH}:$(pwd)"

# Or use python -m
python -m src.agent.orchestrator
```

#### Issue: Authentication Failures

**Problem:**
```
Error: 401 Unauthorized - JIRA authentication failed
```

**Solution:**
1. Verify API token is valid
2. Check email address matches token owner
3. Ensure token has required permissions
4. Test with curl:
```bash
curl -u email@company.com:API_TOKEN https://company.atlassian.net/rest/api/3/myself
```

#### Issue: Azure Connection Timeout

**Problem:**
```
Error: Connection timeout when accessing Azure API
```

**Solution:**
1. Check network connectivity
2. Verify firewall rules allow Azure API access
3. Test Service Principal:
```bash
az login --service-principal -u CLIENT_ID -p CLIENT_SECRET --tenant TENANT_ID
```

#### Issue: AWS Access Denied

**Problem:**
```
Error: AccessDenied when calling DescribeSecurityGroups
```

**Solution:**
1. Verify IAM permissions
2. Check AWS credentials are correct
3. Test access:
```bash
aws ec2 describe-vpcs --region us-east-1
aws sts get-caller-identity
```

### 9.2 Debug Mode

Enable detailed logging:

```python
from src.utils.logger import setup_logging

# Enable DEBUG level
setup_logging(level="DEBUG", log_file="debug.log")
```

Run with verbose output:
```bash
python main.py --ticket NETOPS-123 --verbose --log-file debug.log
```

### 9.3 Testing Connectivity

Test each integration separately:

```python
# test_integrations.py
from src.config import get_settings
from src.integrations import JiraServiceDeskClient, ConfluenceClient
from src.integrations import AzureNetworkClient, AWSNetworkClient

settings = get_settings()

# Test JIRA
try:
    jira = JiraServiceDeskClient(
        url=settings.jira_url,
        email=settings.jira_email,
        api_token=settings.jira_api_token,
        project_key=settings.jira_project_key
    )
    ticket = jira.get_ticket("NETOPS-1")  # Use a real ticket key
    print("✓ JIRA connection successful")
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
    results = confluence.search_pages("test", limit=1)
    print("✓ Confluence connection successful")
except Exception as e:
    print(f"✗ Confluence connection failed: {e}")

# Test Azure
if settings.has_azure_credentials():
    try:
        azure = AzureNetworkClient(
            subscription_id=settings.azure_subscription_id,
            tenant_id=settings.azure_tenant_id,
            client_id=settings.azure_client_id,
            client_secret=settings.azure_client_secret
        )
        vnets = azure.list_vnets()
        print(f"✓ Azure connection successful ({len(vnets)} VNets found)")
    except Exception as e:
        print(f"✗ Azure connection failed: {e}")

# Test AWS
if settings.has_aws_credentials():
    try:
        aws = AWSNetworkClient(
            access_key_id=settings.aws_access_key_id,
            secret_access_key=settings.aws_secret_access_key,
            region=settings.aws_default_region
        )
        vpcs = aws.list_vpcs()
        print(f"✓ AWS connection successful ({len(vpcs)} VPCs found)")
    except Exception as e:
        print(f"✗ AWS connection failed: {e}")
```

---

## 10. Best Practices

### 10.1 Security

1. **Credential Management:**
   - Never commit `.env` file
   - Use secrets management (AWS Secrets Manager, Azure Key Vault)
   - Rotate API keys regularly (every 90 days)
   - Use read-only permissions when possible

2. **Network Security:**
   - Restrict agent network access to required APIs
   - Use VPN or private endpoints for cloud APIs
   - Enable audit logging for all API calls

3. **Operational Security:**
   - Always test in DRY_RUN mode first
   - Review auto-remediation actions before enabling
   - Monitor agent activity and API usage
   - Set up alerts for unusual behavior

### 10.2 Performance Optimization

1. **Caching:**
   - Cache Confluence pages (TTL: 1 hour)
   - Cache cloud resource listings (TTL: 5 minutes)
   - Use Redis for distributed caching

2. **Parallel Execution:**
   - Run cloud checks in parallel
   - Batch API requests when possible
   - Use async/await for I/O operations

3. **Rate Limiting:**
   - Respect API rate limits
   - Implement exponential backoff
   - Use retry logic with jitter

### 10.3 Reliability

1. **Error Handling:**
   - Handle all exceptions gracefully
   - Provide meaningful error messages
   - Log errors with context

2. **Monitoring:**
   - Track agent execution metrics
   - Monitor API response times
   - Set up health checks
   - Alert on failures

3. **Testing:**
   - Write unit tests for all components
   - Integration tests for each cloud provider
   - End-to-end tests for full workflows
   - Regular validation of credentials

### 10.4 Documentation

1. **Runbook Maintenance:**
   - Keep Confluence runbooks updated
   - Document common issues and solutions
   - Include step-by-step procedures
   - Add screenshots and diagrams

2. **Incident Documentation:**
   - Create postmortems for all incidents
   - Include root cause analysis
   - Document resolution steps
   - Tag with relevant keywords

3. **Code Documentation:**
   - Add docstrings to all functions
   - Keep README updated
   - Document configuration changes
   - Maintain changelog

---

## 11. Advanced Topics

### 11.1 Custom Claude AI Prompts

Customize the prompts used by Claude AI:

```python
# custom_prompts.py
STRATEGY_PROMPT_TEMPLATE = """
You are a senior network engineer analyzing a support ticket.

Ticket: {ticket_key}
Summary: {summary}
Description: {description}

Based on this information:
1. Identify the issue type (connectivity/dns/firewall/routing/other)
2. Determine affected cloud platforms
3. Prioritize troubleshooting steps
4. Suggest specific checks to perform

Respond in JSON format with your analysis.
"""

ANALYSIS_PROMPT_TEMPLATE = """
You are analyzing network troubleshooting findings.

Ticket: {ticket_key}
Confluence Knowledge: {knowledge_summary}
Cloud Findings: {findings_summary}

Provide:
1. Root cause analysis
2. Step-by-step remediation
3. Preventive measures
4. Severity assessment

Format as a JIRA comment.
"""
```

### 11.2 Webhook Integration

Set up webhooks for automatic ticket processing:

```python
# webhook_app.py
from flask import Flask, request, jsonify
from src.agent import NetworkTroubleshootingAgent
import hmac
import hashlib
import threading

app = Flask(__name__)
agent = NetworkTroubleshootingAgent()

def verify_webhook_signature(payload, signature, secret):
    """Verify webhook signature."""
    expected = hmac.new(
        secret.encode(),
        payload,
        hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected, signature)

def process_ticket_async(ticket_key):
    """Process ticket in background thread."""
    try:
        agent.process_ticket(ticket_key)
    except Exception as e:
        print(f"Error processing {ticket_key}: {e}")

@app.route('/webhook/jira', methods=['POST'])
def jira_webhook():
    """Handle JIRA webhook."""
    # Verify signature
    signature = request.headers.get('X-Hub-Signature-256', '').replace('sha256=', '')
    if not verify_webhook_signature(request.data, signature, WEBHOOK_SECRET):
        return jsonify({"error": "Invalid signature"}), 401

    data = request.json

    # Check event type
    if data.get('webhookEvent') == 'jira:issue_created':
        ticket_key = data['issue']['key']

        # Check if it's a network issue
        labels = data['issue']['fields'].get('labels', [])
        if 'network' in labels:
            # Process in background
            thread = threading.Thread(
                target=process_ticket_async,
                args=(ticket_key,)
            )
            thread.start()

            return jsonify({"status": "processing", "ticket": ticket_key}), 200

    return jsonify({"status": "ignored"}), 200

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080)
```

### 11.3 Metrics and Monitoring

Implement metrics collection:

```python
# metrics.py
from prometheus_client import Counter, Histogram, Gauge
import time

# Metrics
tickets_processed = Counter(
    'agent_tickets_processed_total',
    'Total tickets processed',
    ['status']
)

processing_duration = Histogram(
    'agent_processing_duration_seconds',
    'Time to process ticket',
    ['workflow']
)

active_tickets = Gauge(
    'agent_active_tickets',
    'Currently processing tickets'
)

api_calls = Counter(
    'agent_api_calls_total',
    'Total API calls',
    ['service', 'operation', 'status']
)

# Usage
def process_ticket_with_metrics(ticket_key):
    """Process ticket with metrics collection."""
    active_tickets.inc()
    start_time = time.time()

    try:
        result = agent.process_ticket(ticket_key)
        tickets_processed.labels(status='success').inc()
        return result
    except Exception as e:
        tickets_processed.labels(status='error').inc()
        raise
    finally:
        duration = time.time() - start_time
        processing_duration.labels(workflow='full').observe(duration)
        active_tickets.dec()
```

### 11.4 Multi-Region Support

Support multiple AWS regions and Azure locations:

```python
# multi_region.py
from src.integrations import AWSNetworkClient

regions = ['us-east-1', 'us-west-2', 'eu-west-1']
aws_clients = {}

for region in regions:
    aws_clients[region] = AWSNetworkClient(
        access_key_id=AWS_ACCESS_KEY,
        secret_access_key=AWS_SECRET_KEY,
        region=region
    )

def check_all_regions(instance_tag):
    """Check instance across all regions."""
    for region, client in aws_clients.items():
        try:
            # Search for instance
            instances = client.search_instances(tag=instance_tag)
            if instances:
                return region, instances[0]
        except Exception as e:
            print(f"Error checking region {region}: {e}")

    return None, None
```

### 11.5 Auto-Remediation

Implement safe auto-remediation:

```python
# auto_remediation.py
from typing import Dict, Any

class AutoRemediationEngine:
    """Safe auto-remediation engine."""

    def __init__(self, dry_run=True):
        self.dry_run = dry_run
        self.remediation_history = []

    def can_remediate(self, finding: Dict[str, Any]) -> bool:
        """Check if finding can be auto-remediated."""
        # Only remediate low-risk issues
        if finding['severity'] not in ['LOW', 'MEDIUM']:
            return False

        # Check if remediation action is defined
        if 'auto_fix' not in finding:
            return False

        # Check if similar remediation was done recently
        # (prevents loops)
        recent = self._check_recent_remediation(finding)
        if recent:
            return False

        return True

    def remediate(self, finding: Dict[str, Any]) -> Dict[str, Any]:
        """Perform auto-remediation."""
        if self.dry_run:
            return {
                "status": "dry_run",
                "action": finding['auto_fix'],
                "message": "Dry run mode - no changes made"
            }

        try:
            # Execute remediation
            action = finding['auto_fix']
            result = self._execute_action(action)

            # Record in history
            self.remediation_history.append({
                "finding": finding,
                "action": action,
                "result": result,
                "timestamp": datetime.now()
            })

            return {
                "status": "success",
                "action": action,
                "result": result
            }
        except Exception as e:
            return {
                "status": "error",
                "error": str(e)
            }
```

---

## Appendix A: Troubleshooting Checklist

- [ ] Configuration file exists and is readable
- [ ] All required environment variables are set
- [ ] API credentials are valid and not expired
- [ ] Network connectivity to all APIs is working
- [ ] IAM/RBAC permissions are correctly configured
- [ ] Python version is 3.8 or higher
- [ ] All dependencies are installed
- [ ] Log files are being created
- [ ] No firewall blocking API access

## Appendix B: API Rate Limits

| Service | Rate Limit | Notes |
|---------|------------|-------|
| Anthropic Claude | 50 requests/minute | Tier-dependent |
| JIRA API | 5000 requests/hour | Per user |
| Confluence API | 5000 requests/hour | Per user |
| Azure APIs | Varies by service | 15000 reads/hour typical |
| AWS APIs | Varies by service | DescribeInstances: 200/sec |

## Appendix C: Support Resources

- **GitHub Issues:** https://github.com/your-org/3E/issues
- **Documentation:** https://docs.your-company.com/network-agent
- **Slack Channel:** #network-automation
- **Email Support:** network-automation@your-company.com

---

**Document Version:** 1.0.0
**Last Updated:** 2026-01-23
**Next Review:** 2026-04-23
