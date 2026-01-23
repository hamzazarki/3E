# Network Troubleshooting Agent - Quick Reference

**Version:** 1.0.0

---

## Quick Start

### 1. Installation (5 minutes)

```bash
# Clone and setup
git clone <repository-url>
cd 3E
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Configure
cp .env.example .env
# Edit .env with your API credentials
```

### 2. Minimum Required Configuration

```bash
# In .env file:
ANTHROPIC_API_KEY=sk-ant-xxxxx
JIRA_URL=https://company.atlassian.net
JIRA_EMAIL=your-email@company.com
JIRA_API_TOKEN=your-token
CONFLUENCE_URL=https://company.atlassian.net/wiki
CONFLUENCE_EMAIL=your-email@company.com
CONFLUENCE_API_TOKEN=your-token
```

### 3. Run Your First Troubleshooting

```bash
# Test configuration
python -c "from src.config import get_settings; print('OK')"

# Process a ticket
python main.py --ticket NETOPS-123 --dry-run

# Interactive mode
python main.py --ticket NETOPS-123 --interactive
```

---

## Common Commands

### Basic Usage

```bash
# Process single ticket
python main.py --ticket NETOPS-123

# Multiple tickets
python main.py --tickets NETOPS-123,NETOPS-124

# With verbose logging
python main.py --ticket NETOPS-123 --verbose

# Generate report only
python main.py --ticket NETOPS-123 --report-only --output report.md

# Dry run (safe mode)
python main.py --ticket NETOPS-123 --dry-run
```

### Workflow-Specific

```bash
# Run connectivity check only
python main.py --ticket NETOPS-123 --workflow connectivity

# Run DNS troubleshooting
python main.py --ticket NETOPS-123 --workflow dns

# Run firewall analysis
python main.py --ticket NETOPS-123 --workflow firewall

# Run routing check
python main.py --ticket NETOPS-123 --workflow routing
```

---

## Python API Cheat Sheet

### Process a Ticket

```python
from src.agent import NetworkTroubleshootingAgent

agent = NetworkTroubleshootingAgent()
results = agent.process_ticket("NETOPS-123")
```

### Run Connectivity Check

```python
from src.agent.workflows import ConnectivityCheckWorkflow
from src.integrations import AWSNetworkClient

aws = AWSNetworkClient(access_key, secret_key, region)
workflow = ConnectivityCheckWorkflow(aws_client=aws)

results = workflow.execute({
    "source_ip": "10.0.1.10",
    "destination_ip": "10.0.2.20",
    "destination_port": 8080,
    "protocol": "tcp",
    "cloud_platform": "aws",
    "resource_ids": {"source_instance_id": "i-xxx"}
})
```

### Search Confluence

```python
from src.integrations import ConfluenceClient

confluence = ConfluenceClient(url, email, token, space_key)

# Search runbooks
runbooks = confluence.search_runbooks("connectivity")

# Find similar incidents
incidents = confluence.search_similar_incidents(["timeout", "port 8080"])

# Get page content
content = confluence.get_page_content(page_id)
```

### Check AWS Resources

```python
from src.integrations import AWSNetworkClient

aws = AWSNetworkClient(access_key, secret_key, region)

# Check security group
sg = aws.check_security_group("sg-123", "0.0.0.0", 8080, "tcp")

# Check NACL
nacl = aws.check_nacl("subnet-123", "0.0.0.0", 8080, "tcp")

# Check routes
routes = aws.check_route_table("subnet-123", "10.0.2.20")

# Full diagnosis
diagnosis = aws.diagnose_connectivity_issue("i-xxx", "10.0.2.20", 8080)
```

### Check Azure Resources

```python
from src.integrations import AzureNetworkClient

azure = AzureNetworkClient(sub_id, tenant_id, client_id, secret)

# Check NSG
nsg = azure.check_nsg_rules("rg-prod", "web-nsg", "10.0.1.10",
                             "10.0.2.20", 8080, "TCP")

# Check route table
routes = azure.check_route_table("rg-prod", "web-rt", "10.0.2.20")

# Check VNet peering
peering = azure.check_vnet_peering("rg-prod", "vnet-prod")

# Check VM config
vm = azure.check_vm_network_config("rg-prod", "web-vm-01")
```

---

## Environment Variables Reference

### Required

| Variable | Description | Example |
|----------|-------------|---------|
| `ANTHROPIC_API_KEY` | Claude AI API key | `sk-ant-xxx` |
| `JIRA_URL` | JIRA instance URL | `https://company.atlassian.net` |
| `JIRA_EMAIL` | JIRA user email | `automation@company.com` |
| `JIRA_API_TOKEN` | JIRA API token | `ATATTxxx` |
| `CONFLUENCE_URL` | Confluence URL | `https://company.atlassian.net/wiki` |
| `CONFLUENCE_EMAIL` | Confluence email | `automation@company.com` |
| `CONFLUENCE_API_TOKEN` | Confluence token | `ATATTxxx` |

### Optional (Cloud)

| Variable | Description |
|----------|-------------|
| `AZURE_SUBSCRIPTION_ID` | Azure subscription ID |
| `AZURE_TENANT_ID` | Azure tenant ID |
| `AZURE_CLIENT_ID` | Service principal client ID |
| `AZURE_CLIENT_SECRET` | Service principal secret |
| `AWS_ACCESS_KEY_ID` | AWS access key |
| `AWS_SECRET_ACCESS_KEY` | AWS secret key |
| `AWS_DEFAULT_REGION` | AWS region (default: us-east-1) |

### Behavior

| Variable | Options | Default | Description |
|----------|---------|---------|-------------|
| `LOG_LEVEL` | DEBUG, INFO, WARNING, ERROR | INFO | Logging verbosity |
| `AGENT_MODE` | interactive, autonomous | interactive | Agent behavior |
| `AUTO_REMEDIATE` | true, false | false | Enable auto-fixes |
| `DRY_RUN` | true, false | true | Prevent actual changes |

---

## Credential Setup Quick Guide

### Anthropic Claude AI

1. Visit: https://console.anthropic.com
2. Create API key
3. Copy to `.env` as `ANTHROPIC_API_KEY`

### JIRA & Confluence

1. Visit: https://id.atlassian.com/manage-profile/security/api-tokens
2. Create API token
3. Copy to `.env` as `JIRA_API_TOKEN` and `CONFLUENCE_API_TOKEN`

### Azure

```bash
az ad sp create-for-rbac \
  --name "network-troubleshoot-agent" \
  --role "Network Contributor" \
  --scopes /subscriptions/{subscription-id}

# Copy output to .env:
# appId → AZURE_CLIENT_ID
# password → AZURE_CLIENT_SECRET
# tenant → AZURE_TENANT_ID
```

### AWS

```bash
# Create IAM user with policies:
# - AmazonEC2ReadOnlyAccess
# - AmazonVPCReadOnlyAccess

aws iam create-access-key --user-name network-agent

# Copy to .env:
# AccessKeyId → AWS_ACCESS_KEY_ID
# SecretAccessKey → AWS_SECRET_ACCESS_KEY
```

---

## Troubleshooting Quick Fixes

### "Module not found" error

```bash
export PYTHONPATH="${PYTHONPATH}:$(pwd)"
```

### "Authentication failed" - JIRA/Confluence

```bash
# Test credentials:
curl -u email@company.com:TOKEN \
  https://company.atlassian.net/rest/api/3/myself
```

### "Access Denied" - Azure

```bash
# Test Service Principal:
az login --service-principal \
  -u $AZURE_CLIENT_ID \
  -p $AZURE_CLIENT_SECRET \
  --tenant $AZURE_TENANT_ID

az network vnet list --subscription $AZURE_SUBSCRIPTION_ID
```

### "Access Denied" - AWS

```bash
# Test credentials:
aws sts get-caller-identity
aws ec2 describe-vpcs --region us-east-1
```

### Enable debug logging

```bash
export LOG_LEVEL=DEBUG
python main.py --ticket NETOPS-123 --verbose --log-file debug.log
```

---

## Workflow Parameter Reference

### Connectivity Check

```python
{
    "source_ip": "10.0.1.10",           # Required
    "destination_ip": "10.0.2.20",      # Required
    "destination_port": 8080,            # Required
    "protocol": "tcp",                   # tcp/udp/icmp
    "cloud_platform": "aws",             # azure/aws
    "resource_ids": {
        "source_instance_id": "i-xxx",   # AWS: instance ID
        "source_vm_name": "vm-01",       # Azure: VM name
        "source_resource_group": "rg-prod"  # Azure: RG name
    }
}
```

### DNS Resolution

```python
{
    "hostname": "api.example.com",       # Required
    "expected_ip": "10.0.2.20",         # Optional
    "dns_servers": ["10.0.0.2"]         # Optional
}
```

### Firewall Analysis

```python
{
    "source_ip": "10.0.1.10",           # Required
    "destination_ip": "10.0.2.20",      # Required
    "destination_port": 8080,            # Required
    "protocol": "tcp",                   # tcp/udp/icmp
    "cloud_platform": "azure",           # azure/aws
    "resource_ids": {
        "security_group_id": "sg-xxx",   # AWS
        "subnet_id": "subnet-xxx",       # AWS (for NACL)
        "nsg_name": "web-nsg",           # Azure
        "nsg_resource_group": "rg-prod"  # Azure
    }
}
```

### Routing Check

```python
{
    "destination_ip": "10.0.2.20",      # Required
    "cloud_platform": "aws",             # azure/aws
    "resource_ids": {
        "subnet_id": "subnet-xxx",       # AWS
        "vpc_id": "vpc-xxx",             # AWS
        "route_table_name": "rt-xxx",    # Azure
        "route_table_resource_group": "rg",  # Azure
        "vnet_name": "vnet-prod",        # Azure
        "vnet_resource_group": "rg-prod" # Azure
    }
}
```

---

## Common Use Cases

### 1. Connection Timeout

```bash
# Symptoms: Connection timeout, cannot reach destination
python main.py --ticket NETOPS-123 --workflow connectivity
```

**Checks:**
- Security groups / NSGs
- Network ACLs
- Route tables
- Instance/VM status

### 2. DNS Resolution Failure

```bash
# Symptoms: Cannot resolve hostname, wrong IP returned
python main.py --ticket NETOPS-123 --workflow dns
```

**Checks:**
- DNS resolution
- Private DNS zones
- DNS server configuration

### 3. Firewall Blocking Traffic

```bash
# Symptoms: Specific port blocked, firewall denies
python main.py --ticket NETOPS-123 --workflow firewall
```

**Checks:**
- Security group rules
- NSG rules
- NACL rules
- Rule priorities

### 4. Routing Issues

```bash
# Symptoms: Traffic not routed, wrong path
python main.py --ticket NETOPS-123 --workflow routing
```

**Checks:**
- Route tables
- VPC/VNet peering
- Gateway configuration

---

## File Locations

```
3E/
├── src/
│   ├── agent/orchestrator.py      # Main agent
│   ├── agent/workflows/           # Troubleshooting workflows
│   ├── integrations/              # Cloud & service clients
│   ├── config/settings.py         # Configuration
│   └── utils/                     # Helpers & logging
├── examples/
│   └── run_troubleshooting.py    # Example scripts
├── docs/
│   ├── TECHNICAL_GUIDE.md        # Full documentation
│   └── QUICK_REFERENCE.md        # This file
├── main.py                        # CLI entry point
├── .env                           # Your credentials (DO NOT COMMIT)
├── .env.example                   # Template
└── requirements.txt               # Dependencies
```

---

## Security Checklist

- [ ] Never commit `.env` file
- [ ] Use read-only cloud permissions
- [ ] Test with `--dry-run` first
- [ ] Review logs regularly
- [ ] Rotate API keys every 90 days
- [ ] Use secrets management in production
- [ ] Enable audit logging
- [ ] Restrict network access
- [ ] Review auto-remediation carefully
- [ ] Monitor API usage

---

## Getting Help

1. **Check logs:** `logs/agent.log`
2. **Enable debug:** `--verbose --log-file debug.log`
3. **Test config:** `python -c "from src.config import get_settings; get_settings()"`
4. **Test integration:** See integration test script in docs
5. **Review docs:** `docs/TECHNICAL_GUIDE.md`

---

## Performance Tips

- Enable caching for Confluence pages (TTL: 1 hour)
- Run cloud checks in parallel when possible
- Use specific workflows instead of full analysis
- Batch ticket processing for multiple tickets
- Monitor API rate limits

---

## Next Steps

1. ✅ Install and configure
2. ✅ Test with `--dry-run`
3. ✅ Process a real ticket
4. ⏭️ Set up monitoring
5. ⏭️ Configure webhooks (optional)
6. ⏭️ Deploy to production
7. ⏭️ Create team runbooks in Confluence
8. ⏭️ Train team on usage

---

**For full documentation, see:** `docs/TECHNICAL_GUIDE.md`

**Version:** 1.0.0 | **Last Updated:** 2026-01-23
