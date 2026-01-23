"""Connectivity check workflow for network troubleshooting."""
from typing import Dict, List, Any, Optional
from src.utils.logger import get_logger

logger = get_logger(__name__)


class ConnectivityCheckWorkflow:
    """
    Workflow for diagnosing connectivity issues between source and destination.

    This workflow checks:
    1. Source and destination configuration
    2. Security groups/NSGs
    3. Network ACLs
    4. Routing
    5. Network reachability
    """

    def __init__(self, azure_client=None, aws_client=None):
        """
        Initialize connectivity check workflow.

        Args:
            azure_client: Azure network client
            aws_client: AWS network client
        """
        self.azure = azure_client
        self.aws = aws_client

    def execute(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute connectivity check workflow.

        Args:
            params: Workflow parameters containing:
                - source_ip: Source IP address
                - destination_ip: Destination IP address
                - destination_port: Destination port
                - protocol: Protocol (tcp/udp/icmp)
                - cloud_platform: 'azure' or 'aws'
                - resource_ids: Dictionary of resource IDs (vm_id, instance_id, etc.)

        Returns:
            Workflow results with findings and recommendations
        """
        logger.info("Executing connectivity check workflow")

        results = {
            "workflow": "connectivity_check",
            "parameters": params,
            "checks": [],
            "findings": [],
            "recommendations": []
        }

        source_ip = params.get("source_ip")
        destination_ip = params.get("destination_ip")
        destination_port = params.get("destination_port", 443)
        protocol = params.get("protocol", "tcp")
        cloud_platform = params.get("cloud_platform", "").lower()

        # Execute platform-specific checks
        if cloud_platform == "azure" and self.azure:
            azure_results = self._check_azure_connectivity(params)
            results["checks"].extend(azure_results["checks"])
            results["findings"].extend(azure_results["findings"])
            results["recommendations"].extend(azure_results["recommendations"])

        elif cloud_platform == "aws" and self.aws:
            aws_results = self._check_aws_connectivity(params)
            results["checks"].extend(aws_results["checks"])
            results["findings"].extend(aws_results["findings"])
            results["recommendations"].extend(aws_results["recommendations"])

        else:
            results["findings"].append({
                "severity": "WARNING",
                "title": "Unknown or unsupported platform",
                "description": f"Platform '{cloud_platform}' is not supported or client not initialized"
            })

        logger.info(f"Connectivity check complete with {len(results['findings'])} findings")
        return results

    def _check_azure_connectivity(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Check Azure connectivity.

        Args:
            params: Workflow parameters

        Returns:
            Azure-specific results
        """
        logger.info("Checking Azure connectivity")

        results = {
            "checks": [],
            "findings": [],
            "recommendations": []
        }

        try:
            # Get resource IDs from params
            resource_ids = params.get("resource_ids", {})
            source_vm_rg = resource_ids.get("source_resource_group")
            source_vm_name = resource_ids.get("source_vm_name")
            destination_ip = params.get("destination_ip")
            destination_port = params.get("destination_port", 443)

            if not all([source_vm_rg, source_vm_name]):
                results["findings"].append({
                    "severity": "WARNING",
                    "title": "Missing Azure resource information",
                    "description": "Source VM resource group and name are required"
                })
                return results

            # Run Azure connectivity diagnosis
            diagnosis = self.azure.diagnose_connectivity_issue(
                source_vm_rg=source_vm_rg,
                source_vm_name=source_vm_name,
                destination_ip=destination_ip,
                destination_port=destination_port
            )

            results["checks"] = diagnosis["checks"]

            # Convert findings to structured format
            for finding in diagnosis["findings"]:
                results["findings"].append({
                    "severity": "INFO",
                    "title": "Azure Configuration",
                    "description": finding
                })

            results["recommendations"] = diagnosis["recommendations"]

        except Exception as e:
            logger.error(f"Error checking Azure connectivity: {str(e)}")
            results["findings"].append({
                "severity": "ERROR",
                "title": "Azure connectivity check failed",
                "description": str(e)
            })

        return results

    def _check_aws_connectivity(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Check AWS connectivity.

        Args:
            params: Workflow parameters

        Returns:
            AWS-specific results
        """
        logger.info("Checking AWS connectivity")

        results = {
            "checks": [],
            "findings": [],
            "recommendations": []
        }

        try:
            # Get resource IDs from params
            resource_ids = params.get("resource_ids", {})
            source_instance_id = resource_ids.get("source_instance_id")
            destination_ip = params.get("destination_ip")
            destination_port = params.get("destination_port", 443)

            if not source_instance_id:
                results["findings"].append({
                    "severity": "WARNING",
                    "title": "Missing AWS resource information",
                    "description": "Source instance ID is required"
                })
                return results

            # Run AWS connectivity diagnosis
            diagnosis = self.aws.diagnose_connectivity_issue(
                source_instance_id=source_instance_id,
                destination_ip=destination_ip,
                destination_port=destination_port
            )

            results["checks"] = diagnosis["checks"]

            # Convert findings to structured format
            for finding in diagnosis["findings"]:
                results["findings"].append({
                    "severity": "INFO",
                    "title": "AWS Configuration",
                    "description": finding
                })

            results["recommendations"] = diagnosis["recommendations"]

        except Exception as e:
            logger.error(f"Error checking AWS connectivity: {str(e)}")
            results["findings"].append({
                "severity": "ERROR",
                "title": "AWS connectivity check failed",
                "description": str(e)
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
        report = "# Connectivity Check Report\n\n"
        report += f"**Source IP:** {results['parameters'].get('source_ip', 'N/A')}\n"
        report += f"**Destination:** {results['parameters'].get('destination_ip', 'N/A')}:{results['parameters'].get('destination_port', 'N/A')}\n"
        report += f"**Protocol:** {results['parameters'].get('protocol', 'N/A').upper()}\n\n"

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
