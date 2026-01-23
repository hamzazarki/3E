# Network Troubleshooting Agent

An intelligent AI-powered network troubleshooting agent that automates network diagnostics by integrating with JIRA Service Desk, Confluence, Azure, and AWS. Built using Claude AI (Anthropic) for intelligent analysis and orchestration.

## Features

- **Automated Ticket Processing**: Monitors JIRA Service Desk tickets and automatically performs network troubleshooting
- **Knowledge Base Integration**: Searches Confluence for relevant runbooks, past incidents, and network documentation
- **Multi-Cloud Support**: Diagnoses network issues across Azure and AWS environments
- **Intelligent Analysis**: Uses Claude AI to analyze findings and generate actionable recommendations
- **Multiple Workflows**: Pre-built workflows for common network issues:
  - Connectivity checks
  - DNS resolution
  - Firewall/security group analysis
  - Routing verification
- **Automated Reporting**: Updates JIRA tickets with detailed findings and recommendations

## Architecture

```
JIRA Service Desk Ticket
          ↓
Network Troubleshooting Agent (Claude AI)
          ↓
    ┌─────────────────────────────────┐
    │  Integrations:                  │
    │  • Confluence (Knowledge Base)  │
    │  • Azure Network APIs           │
    │  • AWS Network APIs             │
    └─────────────────────────────────┘
          ↓
    Analysis & Recommendations
          ↓
    JIRA Ticket Update
```

## Prerequisites

- Python 3.8 or higher
- API access to:
  - Anthropic Claude AI
  - JIRA Service Desk
  - Confluence
  - Azure (optional)
  - AWS (optional)

## Installation

### 1. Clone the Repository

```bash
git clone <repository-url>
cd 3E
```

### 2. Create Virtual Environment

```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Copy the example environment file and fill in your credentials:

```bash
cp .env.example .env
```

Edit `.env` with your actual credentials.

## Quick Start

### Process a Single Ticket

```bash
python main.py --ticket NETOPS-123
```

### Interactive Mode

```bash
python main.py --ticket NETOPS-123 --interactive
```

## API Credentials Setup

### Claude AI (Anthropic)

1. Sign up at https://console.anthropic.com
2. Create an API key
3. Add to `.env` as `ANTHROPIC_API_KEY`

### JIRA & Confluence

1. Log in to your Atlassian account
2. Go to https://id.atlassian.com/manage-profile/security/api-tokens
3. Create an API token
4. Add to `.env` as `JIRA_API_TOKEN` and `CONFLUENCE_API_TOKEN`

### Azure

1. Create a Service Principal:
   ```bash
   az ad sp create-for-rbac --name "network-troubleshoot-agent" \
     --role "Network Contributor" \
     --scopes /subscriptions/{subscription-id}
   ```
2. Note the output: `appId` (client_id), `password` (client_secret), `tenant` (tenant_id)
3. Add to `.env`

### AWS

1. Create an IAM user with network read permissions
2. Attach policies: `AmazonEC2ReadOnlyAccess`, `AmazonVPCReadOnlyAccess`
3. Create access keys
4. Add to `.env`

## Project Structure

```
3E/
├── src/
│   ├── agent/              # Agent orchestration
│   │   ├── orchestrator.py
│   │   └── workflows/      # Troubleshooting workflows
│   ├── config/             # Configuration management
│   ├── integrations/       # External service clients
│   │   ├── jira_client.py
│   │   ├── confluence_client.py
│   │   ├── azure_client.py
│   │   └── aws_client.py
│   └── utils/              # Utilities
├── examples/               # Example scripts
├── tests/                  # Unit tests
├── requirements.txt
├── .env.example
└── main.py                 # Main entry point
```

## Security Considerations

- **Never commit `.env` file** - It contains sensitive credentials
- Use **read-only permissions** when possible for cloud APIs
- Enable **DRY_RUN mode** for testing
- Review **auto-remediation actions** before enabling
- Rotate API keys regularly

## License

MIT License

## Support

For issues or questions, please open an issue on GitHub.
