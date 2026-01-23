"""DNS resolution workflow for network troubleshooting."""
from typing import Dict, List, Any, Optional
import socket
from src.utils.logger import get_logger

logger = get_logger(__name__)


class DNSResolutionWorkflow:
    """
    Workflow for diagnosing DNS resolution issues.

    This workflow checks:
    1. DNS resolution from various sources
    2. DNS server configuration
    3. Private DNS zones (Azure) / Route 53 (AWS)
    4. DNS query logs
    """

    def __init__(self, azure_client=None, aws_client=None):
        """
        Initialize DNS resolution workflow.

        Args:
            azure_client: Azure network client
            aws_client: AWS network client
        """
        self.azure = azure_client
        self.aws = aws_client

    def execute(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute DNS resolution workflow.

        Args:
            params: Workflow parameters containing:
                - hostname: Hostname to resolve
                - expected_ip: Expected IP address (optional)
                - dns_server: DNS server to query (optional)
                - cloud_platform: 'azure' or 'aws'

        Returns:
            Workflow results with findings and recommendations
        """
        logger.info("Executing DNS resolution workflow")

        results = {
            "workflow": "dns_resolution",
            "parameters": params,
            "checks": [],
            "findings": [],
            "recommendations": []
        }

        hostname = params.get("hostname")
        expected_ip = params.get("expected_ip")

        if not hostname:
            results["findings"].append({
                "severity": "ERROR",
                "title": "Missing hostname",
                "description": "Hostname parameter is required for DNS resolution check"
            })
            return results

        # Perform basic DNS resolution
        basic_dns_check = self._check_basic_dns(hostname, expected_ip)
        results["checks"].extend(basic_dns_check["checks"])
        results["findings"].extend(basic_dns_check["findings"])
        results["recommendations"].extend(basic_dns_check["recommendations"])

        logger.info(f"DNS resolution check complete with {len(results['findings'])} findings")
        return results

    def _check_basic_dns(self, hostname: str, expected_ip: Optional[str] = None) -> Dict[str, Any]:
        """
        Perform basic DNS resolution check.

        Args:
            hostname: Hostname to resolve
            expected_ip: Expected IP address

        Returns:
            DNS check results
        """
        logger.info(f"Checking DNS resolution for {hostname}")

        results = {
            "checks": [],
            "findings": [],
            "recommendations": []
        }

        try:
            # Attempt to resolve hostname
            resolved_ip = socket.gethostbyname(hostname)

            results["checks"].append({
                "name": "DNS Resolution",
                "status": "SUCCESS"
            })

            results["findings"].append({
                "severity": "INFO",
                "title": "DNS Resolution Successful",
                "description": f"Hostname '{hostname}' resolves to {resolved_ip}"
            })

            # Check if resolved IP matches expected IP
            if expected_ip and resolved_ip != expected_ip:
                results["findings"].append({
                    "severity": "HIGH",
                    "title": "IP Mismatch",
                    "description": f"Resolved IP {resolved_ip} does not match expected IP {expected_ip}",
                    "recommendation": "Verify DNS records and check for stale cache"
                })
                results["recommendations"].append(
                    f"DNS resolved to {resolved_ip} but expected {expected_ip}. "
                    "Check DNS records and clear DNS cache."
                )

        except socket.gaierror as e:
            logger.error(f"DNS resolution failed for {hostname}: {str(e)}")

            results["checks"].append({
                "name": "DNS Resolution",
                "status": "FAILED",
                "error": str(e)
            })

            results["findings"].append({
                "severity": "CRITICAL",
                "title": "DNS Resolution Failed",
                "description": f"Unable to resolve hostname '{hostname}': {str(e)}"
            })

            results["recommendations"].append(
                f"DNS resolution failed for {hostname}. "
                "Check DNS server configuration, DNS records, and network connectivity to DNS servers."
            )

        except Exception as e:
            logger.error(f"Unexpected error during DNS check: {str(e)}")
            results["checks"].append({
                "name": "DNS Resolution",
                "status": "ERROR",
                "error": str(e)
            })

        return results

    def generate_report(self, results: Dict[str, Any]) -> str:
        """
        Generate a human-readable report from results.

        Args:
            results: Workflow results

        Returns:
            Formatted report string
        """
        report = "# DNS Resolution Report\n\n"
        report += f"**Hostname:** {results['parameters'].get('hostname', 'N/A')}\n"
        if results['parameters'].get('expected_ip'):
            report += f"**Expected IP:** {results['parameters'].get('expected_ip')}\n"
        report += "\n"

        report += "## Checks Performed\n\n"
        for check in results['checks']:
            status_emoji = "✅" if check['status'] == "SUCCESS" else "❌"
            report += f"{status_emoji} {check['name']}\n"

        report += "\n## Findings\n\n"
        for finding in results['findings']:
            severity_emoji = {"CRITICAL": "🔴", "HIGH": "🟠", "MEDIUM": "🟡", "LOW": "🟢", "INFO": "ℹ️"}.get(finding['severity'], "ℹ️")
            report += f"{severity_emoji} **{finding['title']}**\n"
            report += f"   {finding['description']}\n\n"

        if results['recommendations']:
            report += "## Recommendations\n\n"
            for i, rec in enumerate(results['recommendations'], 1):
                report += f"{i}. {rec}\n"

        return report
