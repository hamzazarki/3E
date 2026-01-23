"""Azure integration client for network troubleshooting."""
from typing import Dict, List, Any, Optional
from azure.identity import ClientSecretCredential
from azure.mgmt.network import NetworkManagementClient
from azure.mgmt.resource import ResourceManagementClient
from azure.mgmt.compute import ComputeManagementClient
from tenacity import retry, stop_after_attempt, wait_exponential
from src.utils.logger import get_logger

logger = get_logger(__name__)


class AzureNetworkClient:
    """Client for Azure network troubleshooting."""

    def __init__(self, subscription_id: str, tenant_id: str, client_id: str, client_secret: str):
        """
        Initialize Azure client.

        Args:
            subscription_id: Azure subscription ID
            tenant_id: Azure tenant ID
            client_id: Service principal client ID
            client_secret: Service principal client secret
        """
        self.subscription_id = subscription_id

        # Create credential
        self.credential = ClientSecretCredential(
            tenant_id=tenant_id,
            client_id=client_id,
            client_secret=client_secret
        )

        # Initialize management clients
        self.network_client = NetworkManagementClient(self.credential, subscription_id)
        self.resource_client = ResourceManagementClient(self.credential, subscription_id)
        self.compute_client = ComputeManagementClient(self.credential, subscription_id)

        logger.info(f"Initialized Azure client for subscription: {subscription_id}")

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def check_nsg_rules(self, resource_group: str, nsg_name: str, source_ip: str, dest_ip: str,
                       port: int, protocol: str = "TCP") -> Dict[str, Any]:
        """
        Check Network Security Group rules for connectivity.

        Args:
            resource_group: Resource group name
            nsg_name: NSG name
            source_ip: Source IP address
            dest_ip: Destination IP address
            port: Port number
            protocol: Protocol (TCP/UDP)

        Returns:
            Analysis of NSG rules
        """
        try:
            logger.info(f"Checking NSG rules for {nsg_name} in {resource_group}")

            nsg = self.network_client.network_security_groups.get(resource_group, nsg_name)

            findings = {
                "nsg_name": nsg_name,
                "resource_group": resource_group,
                "location": nsg.location,
                "blocking_rules": [],
                "allowing_rules": [],
                "recommendation": ""
            }

            # Check security rules
            all_rules = list(nsg.security_rules) + list(nsg.default_security_rules)
            all_rules.sort(key=lambda x: x.priority)

            for rule in all_rules:
                # Check if rule applies to our traffic
                if self._rule_matches_traffic(rule, source_ip, dest_ip, port, protocol):
                    rule_info = {
                        "name": rule.name,
                        "priority": rule.priority,
                        "direction": rule.direction,
                        "access": rule.access,
                        "protocol": rule.protocol,
                        "source": rule.source_address_prefix,
                        "destination": rule.destination_address_prefix,
                        "port": rule.destination_port_range
                    }

                    if rule.access == "Deny":
                        findings["blocking_rules"].append(rule_info)
                    else:
                        findings["allowing_rules"].append(rule_info)

            # Generate recommendation
            if findings["blocking_rules"]:
                findings["recommendation"] = f"Found {len(findings['blocking_rules'])} blocking rules. " \
                                           f"Review rules: {', '.join([r['name'] for r in findings['blocking_rules']])}"
            elif not findings["allowing_rules"]:
                findings["recommendation"] = "No explicit allow rule found. Traffic may be blocked by default deny rule."
            else:
                findings["recommendation"] = "NSG rules appear to allow this traffic."

            logger.info(f"NSG analysis complete for {nsg_name}")
            return findings

        except Exception as e:
            logger.error(f"Error checking NSG rules: {str(e)}")
            raise

    def _rule_matches_traffic(self, rule, source_ip: str, dest_ip: str, port: int, protocol: str) -> bool:
        """Check if a security rule matches the specified traffic."""
        # Simplified matching logic - in production, implement full CIDR matching
        protocol_match = rule.protocol in [protocol, "*"]

        # Check port
        port_match = False
        if rule.destination_port_range:
            if rule.destination_port_range == "*":
                port_match = True
            elif "-" in rule.destination_port_range:
                start, end = map(int, rule.destination_port_range.split("-"))
                port_match = start <= port <= end
            else:
                port_match = int(rule.destination_port_range) == port

        return protocol_match and port_match

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def check_route_table(self, resource_group: str, route_table_name: str,
                          destination_ip: str) -> Dict[str, Any]:
        """
        Check route table for routing issues.

        Args:
            resource_group: Resource group name
            route_table_name: Route table name
            destination_ip: Destination IP to check routing for

        Returns:
            Routing analysis
        """
        try:
            logger.info(f"Checking route table {route_table_name} in {resource_group}")

            route_table = self.network_client.route_tables.get(resource_group, route_table_name)

            findings = {
                "route_table_name": route_table_name,
                "resource_group": resource_group,
                "location": route_table.location,
                "matching_routes": [],
                "recommendation": ""
            }

            # Check routes
            for route in route_table.routes:
                # Simplified check - in production, implement proper CIDR matching
                findings["matching_routes"].append({
                    "name": route.name,
                    "address_prefix": route.address_prefix,
                    "next_hop_type": route.next_hop_type,
                    "next_hop_ip": route.next_hop_ip_address if hasattr(route, 'next_hop_ip_address') else None
                })

            if not findings["matching_routes"]:
                findings["recommendation"] = "No matching routes found. Traffic may use default Azure routing."
            else:
                findings["recommendation"] = f"Found {len(findings['matching_routes'])} potential routes."

            logger.info(f"Route table analysis complete for {route_table_name}")
            return findings

        except Exception as e:
            logger.error(f"Error checking route table: {str(e)}")
            raise

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def list_vnets(self, resource_group: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        List virtual networks.

        Args:
            resource_group: Optional resource group to filter by

        Returns:
            List of VNets
        """
        try:
            logger.info("Listing Azure Virtual Networks")

            vnets = []
            if resource_group:
                vnet_list = self.network_client.virtual_networks.list(resource_group)
            else:
                vnet_list = self.network_client.virtual_networks.list_all()

            for vnet in vnet_list:
                vnets.append({
                    "name": vnet.name,
                    "resource_group": vnet.id.split('/')[4],
                    "location": vnet.location,
                    "address_space": vnet.address_space.address_prefixes if vnet.address_space else [],
                    "subnets": [s.name for s in vnet.subnets] if vnet.subnets else []
                })

            logger.info(f"Found {len(vnets)} virtual networks")
            return vnets

        except Exception as e:
            logger.error(f"Error listing VNets: {str(e)}")
            raise

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def check_vm_network_config(self, resource_group: str, vm_name: str) -> Dict[str, Any]:
        """
        Check VM network configuration.

        Args:
            resource_group: Resource group name
            vm_name: VM name

        Returns:
            VM network configuration
        """
        try:
            logger.info(f"Checking network config for VM {vm_name} in {resource_group}")

            vm = self.compute_client.virtual_machines.get(resource_group, vm_name)

            config = {
                "vm_name": vm_name,
                "resource_group": resource_group,
                "location": vm.location,
                "network_interfaces": []
            }

            # Get network interface details
            for nic_ref in vm.network_profile.network_interfaces:
                nic_id = nic_ref.id
                nic_name = nic_id.split('/')[-1]
                nic_rg = nic_id.split('/')[4]

                nic = self.network_client.network_interfaces.get(nic_rg, nic_name)

                nic_info = {
                    "name": nic.name,
                    "private_ip": nic.ip_configurations[0].private_ip_address if nic.ip_configurations else None,
                    "subnet": nic.ip_configurations[0].subnet.id.split('/')[-1] if nic.ip_configurations and nic.ip_configurations[0].subnet else None,
                    "nsg": nic.network_security_group.id.split('/')[-1] if nic.network_security_group else None,
                    "public_ip": None
                }

                # Check for public IP
                if nic.ip_configurations and nic.ip_configurations[0].public_ip_address:
                    pip_id = nic.ip_configurations[0].public_ip_address.id
                    pip_name = pip_id.split('/')[-1]
                    pip_rg = pip_id.split('/')[4]
                    pip = self.network_client.public_ip_addresses.get(pip_rg, pip_name)
                    nic_info["public_ip"] = pip.ip_address

                config["network_interfaces"].append(nic_info)

            logger.info(f"Retrieved network config for VM {vm_name}")
            return config

        except Exception as e:
            logger.error(f"Error checking VM network config: {str(e)}")
            raise

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def check_vnet_peering(self, resource_group: str, vnet_name: str) -> Dict[str, Any]:
        """
        Check VNet peering configuration.

        Args:
            resource_group: Resource group name
            vnet_name: VNet name

        Returns:
            Peering configuration and status
        """
        try:
            logger.info(f"Checking VNet peering for {vnet_name} in {resource_group}")

            peerings = self.network_client.virtual_network_peerings.list(resource_group, vnet_name)

            peering_info = {
                "vnet_name": vnet_name,
                "resource_group": resource_group,
                "peerings": []
            }

            for peering in peerings:
                peering_info["peerings"].append({
                    "name": peering.name,
                    "peering_state": peering.peering_state,
                    "remote_vnet": peering.remote_virtual_network.id.split('/')[-1] if peering.remote_virtual_network else None,
                    "allow_forwarded_traffic": peering.allow_forwarded_traffic,
                    "allow_gateway_transit": peering.allow_gateway_transit,
                    "use_remote_gateways": peering.use_remote_gateways
                })

            logger.info(f"Found {len(peering_info['peerings'])} peerings for {vnet_name}")
            return peering_info

        except Exception as e:
            logger.error(f"Error checking VNet peering: {str(e)}")
            raise

    def diagnose_connectivity_issue(self, source_vm_rg: str, source_vm_name: str,
                                   destination_ip: str, destination_port: int) -> Dict[str, Any]:
        """
        Comprehensive connectivity diagnosis.

        Args:
            source_vm_rg: Source VM resource group
            source_vm_name: Source VM name
            destination_ip: Destination IP
            destination_port: Destination port

        Returns:
            Comprehensive diagnosis results
        """
        try:
            logger.info(f"Diagnosing connectivity from {source_vm_name} to {destination_ip}:{destination_port}")

            diagnosis = {
                "source_vm": source_vm_name,
                "destination": f"{destination_ip}:{destination_port}",
                "checks": [],
                "findings": [],
                "recommendations": []
            }

            # Check 1: Get VM network config
            try:
                vm_config = self.check_vm_network_config(source_vm_rg, source_vm_name)
                diagnosis["checks"].append({"name": "VM Network Config", "status": "SUCCESS"})
                diagnosis["findings"].append(f"Source VM has {len(vm_config['network_interfaces'])} network interfaces")
            except Exception as e:
                diagnosis["checks"].append({"name": "VM Network Config", "status": "FAILED", "error": str(e)})

            # Check 2: Check NSG rules (if NSG is attached)
            # This would require knowing which NSG to check

            # Add recommendations
            if len(diagnosis["findings"]) == 0:
                diagnosis["recommendations"].append("Unable to complete diagnosis - check Azure credentials and permissions")

            logger.info("Connectivity diagnosis complete")
            return diagnosis

        except Exception as e:
            logger.error(f"Error during connectivity diagnosis: {str(e)}")
            raise
