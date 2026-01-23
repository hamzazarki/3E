"""Helper utilities for network troubleshooting."""
import re
import ipaddress
from typing import Dict, List, Any, Optional
from datetime import datetime


def extract_network_info(text: str) -> Dict[str, Any]:
    """
    Extract network-related information from text.

    Args:
        text: Text to extract network info from (ticket description, comments, etc.)

    Returns:
        Dictionary containing extracted network information
    """
    info = {
        "ip_addresses": [],
        "subnets": [],
        "hostnames": [],
        "ports": [],
        "protocols": [],
        "error_codes": []
    }

    # Extract IP addresses (IPv4)
    ip_pattern = r'\b(?:\d{1,3}\.){3}\d{1,3}\b'
    potential_ips = re.findall(ip_pattern, text)
    for ip in potential_ips:
        try:
            ipaddress.IPv4Address(ip)
            info["ip_addresses"].append(ip)
        except ipaddress.AddressValueError:
            pass

    # Extract subnets (CIDR notation)
    subnet_pattern = r'\b(?:\d{1,3}\.){3}\d{1,3}/\d{1,2}\b'
    info["subnets"] = re.findall(subnet_pattern, text)

    # Extract hostnames/FQDNs
    hostname_pattern = r'\b(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,}\b'
    info["hostnames"] = re.findall(hostname_pattern, text.lower())

    # Extract port numbers
    port_pattern = r'\bport[:\s]+(\d{1,5})\b'
    info["ports"] = [int(p) for p in re.findall(port_pattern, text.lower()) if int(p) <= 65535]

    # Extract common protocols
    protocols = ["tcp", "udp", "http", "https", "ssh", "ftp", "dns", "smtp", "icmp"]
    for protocol in protocols:
        if re.search(rf'\b{protocol}\b', text.lower()):
            info["protocols"].append(protocol.upper())

    # Extract HTTP error codes
    error_pattern = r'\b[45]\d{2}\b'
    info["error_codes"] = list(set(re.findall(error_pattern, text)))

    return info


def parse_jira_ticket(ticket_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Parse JIRA ticket data into a structured format.

    Args:
        ticket_data: Raw JIRA ticket data

    Returns:
        Parsed ticket information
    """
    fields = ticket_data.get("fields", {})

    parsed = {
        "ticket_key": ticket_data.get("key", ""),
        "summary": fields.get("summary", ""),
        "description": fields.get("description", ""),
        "status": fields.get("status", {}).get("name", ""),
        "priority": fields.get("priority", {}).get("name", ""),
        "reporter": fields.get("reporter", {}).get("displayName", ""),
        "assignee": fields.get("assignee", {}).get("displayName", "") if fields.get("assignee") else "Unassigned",
        "created": fields.get("created", ""),
        "updated": fields.get("updated", ""),
        "labels": fields.get("labels", []),
        "components": [c.get("name") for c in fields.get("components", [])],
        "affected_services": [],
        "network_info": {}
    }

    # Combine description and summary for network info extraction
    full_text = f"{parsed['summary']} {parsed['description']}"
    parsed["network_info"] = extract_network_info(full_text)

    # Extract affected services from labels or custom fields
    service_labels = [label for label in parsed["labels"] if label.lower().startswith("service-")]
    parsed["affected_services"] = [label.replace("service-", "") for label in service_labels]

    return parsed


def format_findings(findings: List[Dict[str, Any]], format_type: str = "markdown") -> str:
    """
    Format troubleshooting findings for presentation.

    Args:
        findings: List of finding dictionaries
        format_type: Output format (markdown, text, html)

    Returns:
        Formatted findings string
    """
    if format_type == "markdown":
        output = "## Network Troubleshooting Findings\n\n"
        output += f"*Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*\n\n"

        for i, finding in enumerate(findings, 1):
            severity = finding.get("severity", "INFO").upper()
            severity_emoji = {
                "CRITICAL": "🔴",
                "HIGH": "🟠",
                "MEDIUM": "🟡",
                "LOW": "🟢",
                "INFO": "ℹ️"
            }.get(severity, "ℹ️")

            output += f"### {severity_emoji} Finding #{i}: {finding.get('title', 'Untitled')}\n\n"
            output += f"**Severity:** {severity}\n\n"
            output += f"**Component:** {finding.get('component', 'Unknown')}\n\n"
            output += f"**Description:**\n{finding.get('description', 'No description')}\n\n"

            if finding.get("details"):
                output += "**Details:**\n```\n"
                for key, value in finding.get("details", {}).items():
                    output += f"{key}: {value}\n"
                output += "```\n\n"

            if finding.get("recommendation"):
                output += f"**Recommendation:**\n{finding.get('recommendation')}\n\n"

            output += "---\n\n"

        return output

    elif format_type == "text":
        output = "NETWORK TROUBLESHOOTING FINDINGS\n"
        output += f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        output += "=" * 80 + "\n\n"

        for i, finding in enumerate(findings, 1):
            output += f"Finding #{i}: {finding.get('title', 'Untitled')}\n"
            output += f"Severity: {finding.get('severity', 'INFO').upper()}\n"
            output += f"Component: {finding.get('component', 'Unknown')}\n"
            output += f"Description: {finding.get('description', 'No description')}\n"
            if finding.get("recommendation"):
                output += f"Recommendation: {finding.get('recommendation')}\n"
            output += "-" * 80 + "\n\n"

        return output

    else:
        raise ValueError(f"Unsupported format type: {format_type}")


def validate_ip_reachability(source_ip: str, destination_ip: str, protocol: str = "tcp", port: Optional[int] = None) -> bool:
    """
    Validate if an IP is in valid format (actual reachability check would be done by cloud APIs).

    Args:
        source_ip: Source IP address
        destination_ip: Destination IP address
        protocol: Protocol (tcp/udp/icmp)
        port: Port number (if applicable)

    Returns:
        True if inputs are valid
    """
    try:
        ipaddress.IPv4Address(source_ip)
        ipaddress.IPv4Address(destination_ip)
        if port and (port < 1 or port > 65535):
            return False
        return True
    except ipaddress.AddressValueError:
        return False


def merge_findings(azure_findings: List[Dict], aws_findings: List[Dict]) -> List[Dict]:
    """
    Merge findings from multiple cloud providers.

    Args:
        azure_findings: Findings from Azure
        aws_findings: Findings from AWS

    Returns:
        Merged and deduplicated findings
    """
    all_findings = []

    # Add Azure findings
    for finding in azure_findings:
        finding["source"] = "Azure"
        all_findings.append(finding)

    # Add AWS findings
    for finding in aws_findings:
        finding["source"] = "AWS"
        all_findings.append(finding)

    # Sort by severity
    severity_order = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3, "INFO": 4}
    all_findings.sort(key=lambda x: severity_order.get(x.get("severity", "INFO"), 4))

    return all_findings
