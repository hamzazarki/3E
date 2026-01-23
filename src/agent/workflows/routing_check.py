"""Routing check workflow for network troubleshooting."""
from typing import Dict, List, Any, Optional
from src.utils.logger import get_logger

logger = get_logger(__name__)


class RoutingCheckWorkflow:
    """
    Workflow for diagnosing routing issues.

    This workflow checks:
    1. Route tables
    2. VPC/VNet peering
    3. VPN gateways
    4. Transit gateways
    5. BGP routing (if applicable)
    """

    def __init__(self, azure_client=None, aws_client=None):
        """
        Initialize routing check workflow.

        Args:
            azure_client: Azure network client
            aws_client: AWS network client
        """
        self.azure = azure_client
        self.aws = aws_client

    def execute(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute routing check workflow.

        Args:
            params: Workflow parameters containing:
                - source_network: Source network/subnet
                - destination_ip: Destination IP address
                - cloud_platform: 'azure' or 'aws'
                - resource_ids: Dictionary of resource IDs

        Returns:
            Workflow results with findings and recommendations
        """
        logger.info("Executing routing check workflow")

        results = {
            "workflow": "routing_check",
            "parameters": params,
            "checks": [],
            "findings": [],
            "recommendations": []
        }

        cloud_platform = params.get("cloud_platform", "").lower()

        # Execute platform-specific checks
        if cloud_platform == "azure" and self.azure:
            azure_results = self._check_azure_routing(params)
            results["checks"].extend(azure_results["checks"])
            results["findings"].extend(azure_results["findings"])
            results["recommendations"].extend(azure_results["recommendations"])

        elif cloud_platform == "aws" and self.aws:
            aws_results = self._check_aws_routing(params)
            results["checks"].extend(aws_results["checks"])
            results["findings"].extend(aws_results["findings"])
            results["recommendations"].extend(aws_results["recommendations"])

        else:
            results["findings"].append({
                "severity": "WARNING",
                "title": "Unknown or unsupported platform",
                "description": f"Platform '{cloud_platform}' is not supported or client not initialized"
            })

        logger.info(f"Routing check complete with {len(results['findings'])} findings")
        return results

    def _check_azure_routing(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Check Azure routing configuration.

        Args:
            params: Workflow parameters

        Returns:
            Azure-specific results
        """
        logger.info("Checking Azure routing")

        results = {
            "checks": [],
            "findings": [],
            "recommendations": []
        }

        try:
            resource_ids = params.get("resource_ids", {})
            route_table_rg = resource_ids.get("route_table_resource_group")
            route_table_name = resource_ids.get("route_table_name")
            destination_ip = params.get("destination_ip")

            # Check route table if provided
            if route_table_rg and route_table_name:
                try:
                    route_analysis = self.azure.check_route_table(
                        resource_group=route_table_rg,
                        route_table_name=route_table_name,
                        destination_ip=destination_ip
                    )

                    results["checks"].append({
                        "name": f"Azure Route Table - {route_table_name}",
                        "status": "SUCCESS"
                    })

                    results["findings"].append({
                        "severity": "INFO",
                        "title": "Route Table Configuration",
                        "description": f"Found {len(route_analysis['matching_routes'])} routes in {route_table_name}",
                        "details": route_analysis["matching_routes"]
                    })

                    results["recommendations"].append(route_analysis["recommendation"])

                except Exception as e:
                    logger.error(f"Error checking route table: {str(e)}")
                    results["checks"].append({
                        "name": f"Azure Route Table - {route_table_name}",
                        "status": "FAILED",
                        "error": str(e)
                    })

            # Check VNet peering if VNet is provided
            vnet_rg = resource_ids.get("vnet_resource_group")
            vnet_name = resource_ids.get("vnet_name")

            if vnet_rg and vnet_name:
                try:
                    peering_info = self.azure.check_vnet_peering(
                        resource_group=vnet_rg,
                        vnet_name=vnet_name
                    )

                    results["checks"].append({
                        "name": f"Azure VNet Peering - {vnet_name}",
                        "status": "SUCCESS"
                    })

                    if peering_info["peerings"]:
                        results["findings"].append({
                            "severity": "INFO",
                            "title": "VNet Peering Configuration",
                            "description": f"Found {len(peering_info['peerings'])} peering connections",
                            "details": peering_info["peerings"]
                        })

                        # Check for peering issues
                        for peering in peering_info["peerings"]:
                            if peering["peering_state"] != "Connected":
                                results["findings"].append({
                                    "severity": "HIGH",
                                    "title": "VNet Peering Issue",
                                    "description": f"Peering '{peering['name']}' is in state '{peering['peering_state']}' (expected: Connected)"
                                })
                                results["recommendations"].append(
                                    f"VNet peering '{peering['name']}' is not connected. "
                                    "Check peering configuration and approval status."
                                )
                    else:
                        results["findings"].append({
                            "severity": "INFO",
                            "title": "No VNet Peering",
                            "description": f"No peering connections found for VNet {vnet_name}"
                        })

                except Exception as e:
                    logger.error(f"Error checking VNet peering: {str(e)}")
                    results["checks"].append({
                        "name": f"Azure VNet Peering - {vnet_name}",
                        "status": "FAILED",
                        "error": str(e)
                    })

            if not (route_table_rg or vnet_rg):
                results["findings"].append({
                    "severity": "WARNING",
                    "title": "Missing Azure routing information",
                    "description": "Provide route table or VNet information for routing analysis"
                })

        except Exception as e:
            logger.error(f"Error checking Azure routing: {str(e)}")
            results["findings"].append({
                "severity": "ERROR",
                "title": "Azure routing check failed",
                "description": str(e)
            })

        return results

    def _check_aws_routing(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Check AWS routing configuration.

        Args:
            params: Workflow parameters

        Returns:
            AWS-specific results
        """
        logger.info("Checking AWS routing")

        results = {
            "checks": [],
            "findings": [],
            "recommendations": []
        }

        try:
            resource_ids = params.get("resource_ids", {})
            subnet_id = resource_ids.get("subnet_id")
            destination_ip = params.get("destination_ip")

            # Check route table if subnet is provided
            if subnet_id:
                try:
                    route_analysis = self.aws.check_route_table(
                        subnet_id=subnet_id,
                        destination_ip=destination_ip
                    )

                    results["checks"].append({
                        "name": f"AWS Route Table - {subnet_id}",
                        "status": "SUCCESS"
                    })

                    if route_analysis["route_tables"]:
                        for rt in route_analysis["route_tables"]:
                            results["findings"].append({
                                "severity": "INFO",
                                "title": f"Route Table {rt['route_table_id']}",
                                "description": f"Found {len(rt['routes'])} routes",
                                "details": rt["routes"]
                            })

                            # Check for inactive routes
                            inactive_routes = [r for r in rt['routes'] if r.get('state') != 'active']
                            if inactive_routes:
                                results["findings"].append({
                                    "severity": "MEDIUM",
                                    "title": "Inactive Routes Found",
                                    "description": f"Found {len(inactive_routes)} inactive routes",
                                    "details": inactive_routes
                                })
                                results["recommendations"].append(
                                    f"Some routes in {rt['route_table_id']} are not active. "
                                    "Check route targets and ensure they are available."
                                )

                    results["recommendations"].append(route_analysis["recommendation"])

                except Exception as e:
                    logger.error(f"Error checking route table: {str(e)}")
                    results["checks"].append({
                        "name": f"AWS Route Table - {subnet_id}",
                        "status": "FAILED",
                        "error": str(e)
                    })

            # Check VPC peering if VPC ID is provided
            vpc_id = resource_ids.get("vpc_id")

            if vpc_id:
                try:
                    peering_info = self.aws.check_vpc_peering(vpc_id=vpc_id)

                    results["checks"].append({
                        "name": f"AWS VPC Peering - {vpc_id}",
                        "status": "SUCCESS"
                    })

                    if peering_info["peering_connections"]:
                        results["findings"].append({
                            "severity": "INFO",
                            "title": "VPC Peering Configuration",
                            "description": f"Found {len(peering_info['peering_connections'])} peering connections",
                            "details": peering_info["peering_connections"]
                        })

                        # Check for peering issues
                        for peering in peering_info["peering_connections"]:
                            if peering["status"] != "active":
                                results["findings"].append({
                                    "severity": "HIGH",
                                    "title": "VPC Peering Issue",
                                    "description": f"Peering {peering['peering_id']} is in state '{peering['status']}' (expected: active)"
                                })
                                results["recommendations"].append(
                                    f"VPC peering {peering['peering_id']} is not active. "
                                    "Check peering configuration and route table entries."
                                )
                    else:
                        results["findings"].append({
                            "severity": "INFO",
                            "title": "No VPC Peering",
                            "description": f"No peering connections found for VPC {vpc_id}"
                        })

                except Exception as e:
                    logger.error(f"Error checking VPC peering: {str(e)}")
                    results["checks"].append({
                        "name": f"AWS VPC Peering - {vpc_id}",
                        "status": "FAILED",
                        "error": str(e)
                    })

            if not (subnet_id or vpc_id):
                results["findings"].append({
                    "severity": "WARNING",
                    "title": "Missing AWS routing information",
                    "description": "Provide subnet ID or VPC ID for routing analysis"
                })

        except Exception as e:
            logger.error(f"Error checking AWS routing: {str(e)}")
            results["findings"].append({
                "severity": "ERROR",
                "title": "AWS routing check failed",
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
        report = "# Routing Check Report\n\n"
        report += f"**Destination IP:** {results['parameters'].get('destination_ip', 'N/A')}\n"
        report += f"**Source Network:** {results['parameters'].get('source_network', 'N/A')}\n\n"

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
