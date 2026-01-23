"""AWS integration client for network troubleshooting."""
from typing import Dict, List, Any, Optional
import boto3
from botocore.exceptions import ClientError
from tenacity import retry, stop_after_attempt, wait_exponential
from src.utils.logger import get_logger

logger = get_logger(__name__)


class AWSNetworkClient:
    """Client for AWS network troubleshooting."""

    def __init__(self, access_key_id: str, secret_access_key: str,
                 region: str = "us-east-1", session_token: Optional[str] = None):
        """
        Initialize AWS client.

        Args:
            access_key_id: AWS access key ID
            secret_access_key: AWS secret access key
            region: AWS region
            session_token: Optional session token
        """
        self.region = region

        # Create session
        session_kwargs = {
            "aws_access_key_id": access_key_id,
            "aws_secret_access_key": secret_access_key,
            "region_name": region
        }
        if session_token:
            session_kwargs["aws_session_token"] = session_token

        self.session = boto3.Session(**session_kwargs)

        # Initialize clients
        self.ec2_client = self.session.client('ec2')
        self.vpc_client = self.session.client('ec2')  # VPC operations use EC2 client
        self.cloudwatch_client = self.session.client('cloudwatch')

        logger.info(f"Initialized AWS client for region: {region}")

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def check_security_group(self, security_group_id: str, source_ip: str,
                            destination_port: int, protocol: str = "tcp") -> Dict[str, Any]:
        """
        Check security group rules for connectivity.

        Args:
            security_group_id: Security group ID
            source_ip: Source IP address
            destination_port: Destination port
            protocol: Protocol (tcp/udp/icmp)

        Returns:
            Security group analysis
        """
        try:
            logger.info(f"Checking security group: {security_group_id}")

            response = self.ec2_client.describe_security_groups(GroupIds=[security_group_id])
            sg = response['SecurityGroups'][0]

            findings = {
                "security_group_id": security_group_id,
                "group_name": sg['GroupName'],
                "vpc_id": sg['VpcId'],
                "blocking_rules": [],
                "allowing_rules": [],
                "recommendation": ""
            }

            # Check ingress rules
            for rule in sg.get('IpPermissions', []):
                if self._rule_matches_traffic(rule, source_ip, destination_port, protocol):
                    rule_info = {
                        "type": "ingress",
                        "protocol": rule.get('IpProtocol', 'all'),
                        "from_port": rule.get('FromPort'),
                        "to_port": rule.get('ToPort'),
                        "sources": [r.get('CidrIp', r.get('GroupId')) for r in rule.get('IpRanges', []) + rule.get('UserIdGroupPairs', [])]
                    }
                    findings["allowing_rules"].append(rule_info)

            # Check egress rules
            for rule in sg.get('IpPermissionsEgress', []):
                if self._rule_matches_traffic(rule, source_ip, destination_port, protocol):
                    rule_info = {
                        "type": "egress",
                        "protocol": rule.get('IpProtocol', 'all'),
                        "from_port": rule.get('FromPort'),
                        "to_port": rule.get('ToPort'),
                        "destinations": [r.get('CidrIp', r.get('GroupId')) for r in rule.get('IpRanges', []) + rule.get('UserIdGroupPairs', [])]
                    }
                    findings["allowing_rules"].append(rule_info)

            # Generate recommendation
            if not findings["allowing_rules"]:
                findings["recommendation"] = f"No rules found allowing traffic on port {destination_port}. " \
                                           f"Consider adding an ingress rule."
            else:
                findings["recommendation"] = f"Found {len(findings['allowing_rules'])} rules that may allow this traffic."

            logger.info(f"Security group analysis complete for {security_group_id}")
            return findings

        except ClientError as e:
            logger.error(f"Error checking security group: {str(e)}")
            raise

    def _rule_matches_traffic(self, rule: Dict, source_ip: str, port: int, protocol: str) -> bool:
        """Check if a security group rule matches the specified traffic."""
        rule_protocol = rule.get('IpProtocol', 'all')

        # Check protocol
        if rule_protocol != '-1' and rule_protocol.lower() != protocol.lower():
            return False

        # Check port
        from_port = rule.get('FromPort', 0)
        to_port = rule.get('ToPort', 65535)

        if rule_protocol == '-1':  # All traffic
            return True

        return from_port <= port <= to_port

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def check_nacl(self, subnet_id: str, source_ip: str,
                   destination_port: int, protocol: str = "tcp") -> Dict[str, Any]:
        """
        Check Network ACL rules for a subnet.

        Args:
            subnet_id: Subnet ID
            source_ip: Source IP address
            destination_port: Destination port
            protocol: Protocol (tcp/udp/icmp)

        Returns:
            NACL analysis
        """
        try:
            logger.info(f"Checking NACL for subnet: {subnet_id}")

            # Get subnet details
            subnet_response = self.ec2_client.describe_subnets(SubnetIds=[subnet_id])
            subnet = subnet_response['Subnets'][0]
            vpc_id = subnet['VpcId']

            # Get NACLs for the VPC
            nacl_response = self.ec2_client.describe_network_acls(
                Filters=[
                    {'Name': 'association.subnet-id', 'Values': [subnet_id]}
                ]
            )

            findings = {
                "subnet_id": subnet_id,
                "vpc_id": vpc_id,
                "nacls": [],
                "recommendation": ""
            }

            for nacl in nacl_response['NetworkAcls']:
                nacl_info = {
                    "nacl_id": nacl['NetworkAclId'],
                    "ingress_rules": [],
                    "egress_rules": []
                }

                # Check ingress rules
                for entry in sorted(nacl.get('Entries', []), key=lambda x: x['RuleNumber']):
                    if not entry['Egress']:  # Ingress
                        nacl_info["ingress_rules"].append({
                            "rule_number": entry['RuleNumber'],
                            "protocol": entry.get('Protocol', 'all'),
                            "action": entry['RuleAction'],
                            "cidr": entry.get('CidrBlock', entry.get('Ipv6CidrBlock')),
                            "port_range": entry.get('PortRange')
                        })

                # Check egress rules
                for entry in sorted(nacl.get('Entries', []), key=lambda x: x['RuleNumber']):
                    if entry['Egress']:  # Egress
                        nacl_info["egress_rules"].append({
                            "rule_number": entry['RuleNumber'],
                            "protocol": entry.get('Protocol', 'all'),
                            "action": entry['RuleAction'],
                            "cidr": entry.get('CidrBlock', entry.get('Ipv6CidrBlock')),
                            "port_range": entry.get('PortRange')
                        })

                findings["nacls"].append(nacl_info)

            findings["recommendation"] = f"Found {len(findings['nacls'])} NACLs for subnet. " \
                                       f"Check for any DENY rules that might block traffic."

            logger.info(f"NACL analysis complete for subnet {subnet_id}")
            return findings

        except ClientError as e:
            logger.error(f"Error checking NACL: {str(e)}")
            raise

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def check_route_table(self, subnet_id: str, destination_ip: str) -> Dict[str, Any]:
        """
        Check route table for routing issues.

        Args:
            subnet_id: Subnet ID
            destination_ip: Destination IP address

        Returns:
            Routing analysis
        """
        try:
            logger.info(f"Checking route table for subnet: {subnet_id}")

            # Get route tables associated with subnet
            response = self.ec2_client.describe_route_tables(
                Filters=[
                    {'Name': 'association.subnet-id', 'Values': [subnet_id]}
                ]
            )

            findings = {
                "subnet_id": subnet_id,
                "route_tables": [],
                "recommendation": ""
            }

            for rt in response['RouteTables']:
                routes = []
                for route in rt['Routes']:
                    routes.append({
                        "destination": route.get('DestinationCidrBlock', route.get('DestinationIpv6CidrBlock')),
                        "target": route.get('GatewayId', route.get('NatGatewayId', route.get('InstanceId', 'local'))),
                        "state": route.get('State', 'active')
                    })

                findings["route_tables"].append({
                    "route_table_id": rt['RouteTableId'],
                    "routes": routes
                })

            if findings["route_tables"]:
                findings["recommendation"] = "Routes found. Check if destination IP matches any route."
            else:
                findings["recommendation"] = "No explicit route table found. Using VPC main route table."

            logger.info(f"Route table analysis complete for subnet {subnet_id}")
            return findings

        except ClientError as e:
            logger.error(f"Error checking route table: {str(e)}")
            raise

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def list_vpcs(self) -> List[Dict[str, Any]]:
        """
        List all VPCs in the region.

        Returns:
            List of VPCs
        """
        try:
            logger.info("Listing AWS VPCs")

            response = self.ec2_client.describe_vpcs()
            vpcs = []

            for vpc in response['Vpcs']:
                name = next((tag['Value'] for tag in vpc.get('Tags', []) if tag['Key'] == 'Name'), 'Unnamed')
                vpcs.append({
                    "vpc_id": vpc['VpcId'],
                    "name": name,
                    "cidr_block": vpc['CidrBlock'],
                    "state": vpc['State'],
                    "is_default": vpc['IsDefault']
                })

            logger.info(f"Found {len(vpcs)} VPCs")
            return vpcs

        except ClientError as e:
            logger.error(f"Error listing VPCs: {str(e)}")
            raise

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def check_instance_network_config(self, instance_id: str) -> Dict[str, Any]:
        """
        Check EC2 instance network configuration.

        Args:
            instance_id: EC2 instance ID

        Returns:
            Instance network configuration
        """
        try:
            logger.info(f"Checking network config for instance: {instance_id}")

            response = self.ec2_client.describe_instances(InstanceIds=[instance_id])
            instance = response['Reservations'][0]['Instances'][0]

            config = {
                "instance_id": instance_id,
                "state": instance['State']['Name'],
                "vpc_id": instance.get('VpcId'),
                "subnet_id": instance.get('SubnetId'),
                "private_ip": instance.get('PrivateIpAddress'),
                "public_ip": instance.get('PublicIpAddress'),
                "security_groups": [sg['GroupId'] for sg in instance.get('SecurityGroups', [])],
                "network_interfaces": []
            }

            # Get network interface details
            for ni in instance.get('NetworkInterfaces', []):
                config["network_interfaces"].append({
                    "interface_id": ni['NetworkInterfaceId'],
                    "private_ip": ni.get('PrivateIpAddress'),
                    "public_ip": ni.get('Association', {}).get('PublicIp'),
                    "subnet_id": ni.get('SubnetId'),
                    "security_groups": [sg['GroupId'] for sg in ni.get('Groups', [])]
                })

            logger.info(f"Retrieved network config for instance {instance_id}")
            return config

        except ClientError as e:
            logger.error(f"Error checking instance network config: {str(e)}")
            raise

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def check_vpc_peering(self, vpc_id: str) -> Dict[str, Any]:
        """
        Check VPC peering connections.

        Args:
            vpc_id: VPC ID

        Returns:
            VPC peering information
        """
        try:
            logger.info(f"Checking VPC peering for: {vpc_id}")

            response = self.ec2_client.describe_vpc_peering_connections(
                Filters=[
                    {'Name': 'requester-vpc-info.vpc-id', 'Values': [vpc_id]},
                ]
            )

            # Also check accepter side
            response2 = self.ec2_client.describe_vpc_peering_connections(
                Filters=[
                    {'Name': 'accepter-vpc-info.vpc-id', 'Values': [vpc_id]},
                ]
            )

            all_peerings = response['VpcPeeringConnections'] + response2['VpcPeeringConnections']

            peering_info = {
                "vpc_id": vpc_id,
                "peering_connections": []
            }

            for peering in all_peerings:
                peering_info["peering_connections"].append({
                    "peering_id": peering['VpcPeeringConnectionId'],
                    "status": peering['Status']['Code'],
                    "requester_vpc": peering['RequesterVpcInfo']['VpcId'],
                    "accepter_vpc": peering['AccepterVpcInfo']['VpcId'],
                    "requester_cidr": peering['RequesterVpcInfo'].get('CidrBlock'),
                    "accepter_cidr": peering['AccepterVpcInfo'].get('CidrBlock')
                })

            logger.info(f"Found {len(peering_info['peering_connections'])} peering connections")
            return peering_info

        except ClientError as e:
            logger.error(f"Error checking VPC peering: {str(e)}")
            raise

    def diagnose_connectivity_issue(self, source_instance_id: str,
                                   destination_ip: str, destination_port: int) -> Dict[str, Any]:
        """
        Comprehensive connectivity diagnosis.

        Args:
            source_instance_id: Source EC2 instance ID
            destination_ip: Destination IP
            destination_port: Destination port

        Returns:
            Comprehensive diagnosis results
        """
        try:
            logger.info(f"Diagnosing connectivity from {source_instance_id} to {destination_ip}:{destination_port}")

            diagnosis = {
                "source_instance": source_instance_id,
                "destination": f"{destination_ip}:{destination_port}",
                "checks": [],
                "findings": [],
                "recommendations": []
            }

            # Check 1: Get instance network config
            try:
                instance_config = self.check_instance_network_config(source_instance_id)
                diagnosis["checks"].append({"name": "Instance Network Config", "status": "SUCCESS"})
                diagnosis["findings"].append(f"Instance is in VPC {instance_config['vpc_id']}, subnet {instance_config['subnet_id']}")

                # Check 2: Check security groups
                for sg_id in instance_config['security_groups']:
                    try:
                        sg_result = self.check_security_group(sg_id, destination_ip, destination_port)
                        diagnosis["checks"].append({"name": f"Security Group {sg_id}", "status": "SUCCESS"})
                        if not sg_result["allowing_rules"]:
                            diagnosis["findings"].append(f"Security group {sg_id} may be blocking traffic")
                            diagnosis["recommendations"].append(sg_result["recommendation"])
                    except Exception as e:
                        diagnosis["checks"].append({"name": f"Security Group {sg_id}", "status": "FAILED", "error": str(e)})

                # Check 3: Check NACL
                try:
                    nacl_result = self.check_nacl(instance_config['subnet_id'], destination_ip, destination_port)
                    diagnosis["checks"].append({"name": "Network ACL", "status": "SUCCESS"})
                    diagnosis["findings"].append(f"Found {len(nacl_result['nacls'])} NACLs for subnet")
                except Exception as e:
                    diagnosis["checks"].append({"name": "Network ACL", "status": "FAILED", "error": str(e)})

                # Check 4: Check routing
                try:
                    route_result = self.check_route_table(instance_config['subnet_id'], destination_ip)
                    diagnosis["checks"].append({"name": "Route Table", "status": "SUCCESS"})
                    diagnosis["findings"].append(f"Found {len(route_result['route_tables'])} route tables")
                except Exception as e:
                    diagnosis["checks"].append({"name": "Route Table", "status": "FAILED", "error": str(e)})

            except Exception as e:
                diagnosis["checks"].append({"name": "Instance Network Config", "status": "FAILED", "error": str(e)})
                diagnosis["recommendations"].append("Unable to retrieve instance configuration - check instance ID and permissions")

            logger.info("Connectivity diagnosis complete")
            return diagnosis

        except Exception as e:
            logger.error(f"Error during connectivity diagnosis: {str(e)}")
            raise
