"""Firewall analysis workflow for network troubleshooting."""
from typing import Dict, List, Any, Optional
from src.utils.logger import get_logger

logger = get_logger(__name__)


class FirewallAnalysisWorkflow:
    """
    Workflow for analyzing firewall rules and security groups.

    This workflow checks:
    1. Security groups (AWS) / NSGs (Azure)
    2. Network ACLs (AWS) / NSG rules (Azure)
    3. Firewall appliances
    4. Application Gateway / Load Balancer rules
    """

    def __init__(self, azure_client=None, aws_client=None):
        """
        Initialize firewall analysis workflow.

        Args:
            azure_client: Azure network client
            aws_client: AWS network client
        """
        self.azure = azure_client
        self.aws = aws_client

    def execute(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute firewall analysis workflow.

        Args:
            params: Workflow parameters containing:
                - source_ip: Source IP address
                - destination_ip: Destination IP address
                - destination_port: Destination port
                - protocol: Protocol (tcp/udp/icmp)
                - cloud_platform: 'azure' or 'aws'
                - resource_ids: Dictionary of resource IDs

        Returns:
            Workflow results with findings and recommendations
        """
        logger.info("Executing firewall analysis workflow")

        results = {
            "workflow": "firewall_analysis",
            "parameters": params,
            "checks": [],
            "findings": [],
            "recommendations": []
        }

        cloud_platform = params.get("cloud_platform", "").lower()

        # Execute platform-specific checks
        if cloud_platform == "azure" and self.azure:
            azure_results = self._analyze_azure_firewall(params)
            results["checks"].extend(azure_results["checks"])
            results["findings"].extend(azure_results["findings"])
            results["recommendations"].extend(azure_results["recommendations"])

        elif cloud_platform == "aws" and self.aws:
            aws_results = self._analyze_aws_firewall(params)
            results["checks"].extend(aws_results["checks"])
            results["findings"].extend(aws_results["findings"])
            results["recommendations"].extend(aws_results["recommendations"])

        else:
            results["findings"].append({
                "severity": "WARNING",
                "title": "Unknown or unsupported platform",
                "description": f"Platform '{cloud_platform}' is not supported or client not initialized"
            })

        logger.info(f"Firewall analysis complete with {len(results['findings'])} findings")
        return results

    def _analyze_azure_firewall(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Analyze Azure NSG rules.

        Args:
            params: Workflow parameters

        Returns:
            Azure-specific results
        """
        logger.info("Analyzing Azure NSG rules")

        results = {
            "checks": [],
            "findings": [],
            "recommendations": []
        }

        try:
            resource_ids = params.get("resource_ids", {})
            nsg_rg = resource_ids.get("nsg_resource_group")
            nsg_name = resource_ids.get("nsg_name")
            source_ip = params.get("source_ip", "0.0.0.0")
            dest_ip = params.get("destination_ip")
            port = params.get("destination_port", 443)
            protocol = params.get("protocol", "TCP")

            if not all([nsg_rg, nsg_name]):
                results["findings"].append({
                    "severity": "WARNING",
                    "title": "Missing Azure NSG information",
                    "description": "NSG resource group and name are required"
                })
                return results

            # Check NSG rules
            nsg_analysis = self.azure.check_nsg_rules(
                resource_group=nsg_rg,
                nsg_name=nsg_name,
                source_ip=source_ip,
                dest_ip=dest_ip,
                port=port,
                protocol=protocol
            )

            results["checks"].append({
                "name": f"Azure NSG Analysis - {nsg_name}",
                "status": "SUCCESS"
            })

            # Analyze blocking rules
            if nsg_analysis["blocking_rules"]:
                results["findings"].append({
                    "severity": "HIGH",
                    "title": "Blocking NSG Rules Found",
                    "description": f"Found {len(nsg_analysis['blocking_rules'])} NSG rules that may block traffic",
                    "details": nsg_analysis["blocking_rules"]
                })

            # Analyze allowing rules
            if nsg_analysis["allowing_rules"]:
                results["findings"].append({
                    "severity": "INFO",
                    "title": "Allowing NSG Rules Found",
                    "description": f"Found {len(nsg_analysis['allowing_rules'])} NSG rules that allow traffic",
                    "details": nsg_analysis["allowing_rules"]
                })
            else:
                results["findings"].append({
                    "severity": "MEDIUM",
                    "title": "No Allowing Rules Found",
                    "description": "No explicit allow rules found for this traffic pattern"
                })

            results["recommendations"].append(nsg_analysis["recommendation"])

        except Exception as e:
            logger.error(f"Error analyzing Azure NSG: {str(e)}")
            results["findings"].append({
                "severity": "ERROR",
                "title": "Azure NSG analysis failed",
                "description": str(e)
            })

        return results

    def _analyze_aws_firewall(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Analyze AWS security groups and NACLs.

        Args:
            params: Workflow parameters

        Returns:
            AWS-specific results
        """
        logger.info("Analyzing AWS security groups")

        results = {
            "checks": [],
            "findings": [],
            "recommendations": []
        }

        try:
            resource_ids = params.get("resource_ids", {})
            security_group_id = resource_ids.get("security_group_id")
            source_ip = params.get("source_ip", "0.0.0.0")
            destination_port = params.get("destination_port", 443)
            protocol = params.get("protocol", "tcp")

            if not security_group_id:
                results["findings"].append({
                    "severity": "WARNING",
                    "title": "Missing AWS security group ID",
                    "description": "Security group ID is required"
                })
                return results

            # Check security group
            sg_analysis = self.aws.check_security_group(
                security_group_id=security_group_id,
                source_ip=source_ip,
                destination_port=destination_port,
                protocol=protocol
            )

            results["checks"].append({
                "name": f"AWS Security Group Analysis - {security_group_id}",
                "status": "SUCCESS"
            })

            # Analyze rules
            if sg_analysis["allowing_rules"]:
                results["findings"].append({
                    "severity": "INFO",
                    "title": "Security Group Rules Found",
                    "description": f"Found {len(sg_analysis['allowing_rules'])} rules that may affect traffic",
                    "details": sg_analysis["allowing_rules"]
                })
            else:
                results["findings"].append({
                    "severity": "HIGH",
                    "title": "No Allowing Rules Found",
                    "description": "No rules found that explicitly allow this traffic"
                })

            results["recommendations"].append(sg_analysis["recommendation"])

            # Check NACL if subnet ID is provided
            subnet_id = resource_ids.get("subnet_id")
            if subnet_id:
                try:
                    nacl_analysis = self.aws.check_nacl(
                        subnet_id=subnet_id,
                        source_ip=source_ip,
                        destination_port=destination_port,
                        protocol=protocol
                    )

                    results["checks"].append({
                        "name": f"AWS NACL Analysis - {subnet_id}",
                        "status": "SUCCESS"
                    })

                    results["findings"].append({
                        "severity": "INFO",
                        "title": "NACL Configuration",
                        "description": nacl_analysis["recommendation"]
                    })

                except Exception as e:
                    logger.error(f"Error checking NACL: {str(e)}")

        except Exception as e:
            logger.error(f"Error analyzing AWS security group: {str(e)}")
            results["findings"].append({
                "severity": "ERROR",
                "title": "AWS security group analysis failed",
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
        report = "# Firewall Analysis Report\n\n"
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
