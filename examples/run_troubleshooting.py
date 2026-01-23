#!/usr/bin/env python3
"""
Example script demonstrating how to use the Network Troubleshooting Agent.

This script shows various usage patterns for the agent and its components.
"""
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.agent import NetworkTroubleshootingAgent
from src.agent.workflows import ConnectivityCheckWorkflow, DNSResolutionWorkflow
from src.integrations import AWSNetworkClient, ConfluenceClient
from src.config import get_settings
from src.utils.logger import setup_logging, get_logger
from src.utils.helpers import extract_network_info, format_findings

# Setup logging
setup_logging(level="INFO")
logger = get_logger(__name__)


def example_1_process_ticket():
    """Example 1: Process a JIRA ticket end-to-end."""
    print("\n" + "=" * 80)
    print("Example 1: Process JIRA Ticket")
    print("=" * 80)

    try:
        agent = NetworkTroubleshootingAgent()
        results = agent.process_ticket("NETOPS-123")

        print(f"\nStatus: {results['status']}")
        print(f"Issue Type: {results['strategy'].get('issue_type')}")
        print(f"Findings: {len(results['cloud_findings']['azure']) + len(results['cloud_findings']['aws'])} total")

    except Exception as e:
        logger.error(f"Error in example 1: {str(e)}")


def example_2_connectivity_workflow():
    """Example 2: Run connectivity check workflow directly."""
    print("\n" + "=" * 80)
    print("Example 2: Connectivity Check Workflow")
    print("=" * 80)

    try:
        settings = get_settings()

        # Initialize AWS client if credentials are available
        if settings.has_aws_credentials():
            aws = AWSNetworkClient(
                access_key_id=settings.aws_access_key_id,
                secret_access_key=settings.aws_secret_access_key,
                region=settings.aws_default_region
            )

            # Create workflow
            workflow = ConnectivityCheckWorkflow(aws_client=aws)

            # Execute workflow
            results = workflow.execute({
                "source_ip": "10.0.1.10",
                "destination_ip": "10.0.2.20",
                "destination_port": 8080,
                "protocol": "tcp",
                "cloud_platform": "aws",
                "resource_ids": {
                    "source_instance_id": "i-0123456789abcdef0"
                }
            })

            # Generate report
            report = workflow.generate_report(results)
            print("\n" + report)

        else:
            print("AWS credentials not configured. Skipping example.")

    except Exception as e:
        logger.error(f"Error in example 2: {str(e)}")


def example_3_dns_workflow():
    """Example 3: Run DNS resolution workflow."""
    print("\n" + "=" * 80)
    print("Example 3: DNS Resolution Workflow")
    print("=" * 80)

    try:
        # Create workflow
        workflow = DNSResolutionWorkflow()

        # Execute workflow
        results = workflow.execute({
            "hostname": "app.example.com",
            "expected_ip": "10.0.2.20"
        })

        # Generate report
        report = workflow.generate_report(results)
        print("\n" + report)

    except Exception as e:
        logger.error(f"Error in example 3: {str(e)}")


def example_4_confluence_search():
    """Example 4: Search Confluence for runbooks."""
    print("\n" + "=" * 80)
    print("Example 4: Confluence Knowledge Search")
    print("=" * 80)

    try:
        settings = get_settings()

        confluence = ConfluenceClient(
            url=settings.confluence_url,
            email=settings.confluence_email,
            api_token=settings.confluence_api_token,
            space_key=settings.confluence_space_key
        )

        # Search for connectivity runbooks
        print("\nSearching for connectivity runbooks...")
        runbooks = confluence.search_runbooks("connectivity")

        if runbooks:
            print(f"\nFound {len(runbooks)} runbooks:")
            for i, runbook in enumerate(runbooks, 1):
                print(f"\n{i}. {runbook['title']}")
                print(f"   URL: {runbook['url']}")
                print(f"   Excerpt: {runbook['excerpt'][:100]}...")
        else:
            print("No runbooks found")

        # Search for similar incidents
        print("\n\nSearching for similar incidents...")
        incidents = confluence.search_similar_incidents(["connectivity", "timeout", "port 8080"])

        if incidents:
            print(f"\nFound {len(incidents)} similar incidents:")
            for i, incident in enumerate(incidents, 1):
                print(f"\n{i}. {incident['title']}")
                print(f"   URL: {incident['url']}")
        else:
            print("No similar incidents found")

    except Exception as e:
        logger.error(f"Error in example 4: {str(e)}")


def example_5_extract_network_info():
    """Example 5: Extract network information from text."""
    print("\n" + "=" * 80)
    print("Example 5: Extract Network Information")
    print("=" * 80)

    ticket_description = """
    Users are reporting connectivity issues accessing app.example.com.
    The web servers at 10.0.1.10 and 10.0.1.11 cannot reach the backend
    servers in the 10.0.2.0/24 subnet on port 8080 (TCP).

    Error: Connection timeout on HTTPS port 443.
    DNS resolves to 54.123.45.67 but should be 10.0.2.20.
    """

    network_info = extract_network_info(ticket_description)

    print("\nExtracted Network Information:")
    print(f"IP Addresses: {network_info['ip_addresses']}")
    print(f"Subnets: {network_info['subnets']}")
    print(f"Hostnames: {network_info['hostnames']}")
    print(f"Ports: {network_info['ports']}")
    print(f"Protocols: {network_info['protocols']}")
    print(f"Error Codes: {network_info['error_codes']}")


def example_6_format_findings():
    """Example 6: Format troubleshooting findings."""
    print("\n" + "=" * 80)
    print("Example 6: Format Findings")
    print("=" * 80)

    findings = [
        {
            "severity": "HIGH",
            "title": "Security Group Blocking Traffic",
            "component": "AWS Security Group sg-0123456",
            "description": "Security group does not have an inbound rule allowing TCP port 8080 from 10.0.1.0/24",
            "recommendation": "Add inbound rule: TCP port 8080 from source 10.0.1.0/24",
            "details": {
                "security_group_id": "sg-0123456",
                "vpc_id": "vpc-abcdef",
                "missing_rule": "TCP 8080 from 10.0.1.0/24"
            }
        },
        {
            "severity": "MEDIUM",
            "title": "Route Table Configuration",
            "component": "AWS Route Table rtb-789012",
            "description": "No explicit route found for destination subnet 10.0.2.0/24",
            "recommendation": "Verify VPC CIDR blocks and local routing"
        },
        {
            "severity": "INFO",
            "title": "Instance Network Configuration",
            "component": "EC2 Instance i-0123456789",
            "description": "Instance is in subnet subnet-abc123 with private IP 10.0.1.10"
        }
    ]

    formatted = format_findings(findings, format_type="markdown")
    print("\n" + formatted)


def main():
    """Run all examples."""
    print("\n" + "=" * 80)
    print("Network Troubleshooting Agent - Examples")
    print("=" * 80)

    examples = [
        # ("Process JIRA Ticket", example_1_process_ticket),  # Commented out - requires real ticket
        # ("Connectivity Workflow", example_2_connectivity_workflow),  # Commented out - requires AWS credentials
        ("DNS Workflow", example_3_dns_workflow),
        # ("Confluence Search", example_4_confluence_search),  # Commented out - requires Confluence credentials
        ("Extract Network Info", example_5_extract_network_info),
        ("Format Findings", example_6_format_findings),
    ]

    for name, example_func in examples:
        try:
            example_func()
        except Exception as e:
            logger.error(f"Error running '{name}': {str(e)}")

    print("\n" + "=" * 80)
    print("Examples complete!")
    print("=" * 80)


if __name__ == "__main__":
    main()
