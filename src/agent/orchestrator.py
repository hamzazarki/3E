"""Network troubleshooting agent orchestrator using Claude AI."""
from typing import Dict, List, Any, Optional
import anthropic
from src.config import get_settings
from src.integrations import JiraServiceDeskClient, ConfluenceClient, AzureNetworkClient, AWSNetworkClient
from src.utils.logger import get_logger
from src.utils.helpers import parse_jira_ticket, format_findings, merge_findings

logger = get_logger(__name__)


class NetworkTroubleshootingAgent:
    """
    Network troubleshooting agent that uses Claude AI to orchestrate
    troubleshooting across JIRA, Confluence, Azure, and AWS.
    """

    def __init__(self):
        """Initialize the troubleshooting agent."""
        self.settings = get_settings()

        # Initialize Claude client
        self.claude = anthropic.Anthropic(api_key=self.settings.anthropic_api_key)

        # Initialize integration clients
        self.jira = JiraServiceDeskClient(
            url=self.settings.jira_url,
            email=self.settings.jira_email,
            api_token=self.settings.jira_api_token,
            project_key=self.settings.jira_project_key
        )

        self.confluence = ConfluenceClient(
            url=self.settings.confluence_url,
            email=self.settings.confluence_email,
            api_token=self.settings.confluence_api_token,
            space_key=self.settings.confluence_space_key
        )

        # Initialize cloud clients if credentials are available
        self.azure = None
        if self.settings.has_azure_credentials():
            self.azure = AzureNetworkClient(
                subscription_id=self.settings.azure_subscription_id,
                tenant_id=self.settings.azure_tenant_id,
                client_id=self.settings.azure_client_id,
                client_secret=self.settings.azure_client_secret
            )
            logger.info("Azure client initialized")

        self.aws = None
        if self.settings.has_aws_credentials():
            self.aws = AWSNetworkClient(
                access_key_id=self.settings.aws_access_key_id,
                secret_access_key=self.settings.aws_secret_access_key,
                region=self.settings.aws_default_region,
                session_token=self.settings.aws_session_token
            )
            logger.info("AWS client initialized")

        logger.info("Network Troubleshooting Agent initialized")

    def process_ticket(self, ticket_key: str) -> Dict[str, Any]:
        """
        Process a JIRA Service Desk ticket and perform network troubleshooting.

        Args:
            ticket_key: JIRA ticket key (e.g., 'NETOPS-123')

        Returns:
            Troubleshooting results
        """
        logger.info(f"Processing ticket: {ticket_key}")

        try:
            # Step 1: Fetch ticket details
            ticket_data = self.jira.get_ticket(ticket_key)
            parsed_ticket = parse_jira_ticket(ticket_data)

            logger.info(f"Ticket summary: {parsed_ticket['summary']}")

            # Step 2: Use Claude to analyze the ticket and determine troubleshooting strategy
            strategy = self._determine_troubleshooting_strategy(parsed_ticket)

            # Step 3: Gather knowledge from Confluence
            knowledge = self._gather_confluence_knowledge(parsed_ticket, strategy)

            # Step 4: Perform cloud resource checks
            cloud_findings = self._check_cloud_resources(parsed_ticket, strategy)

            # Step 5: Use Claude to analyze all findings and generate recommendations
            analysis = self._analyze_findings_with_claude(parsed_ticket, knowledge, cloud_findings)

            # Step 6: Update JIRA ticket with findings
            if not self.settings.dry_run:
                self._update_jira_ticket(ticket_key, analysis)
            else:
                logger.info("DRY RUN: Would update JIRA ticket with findings")

            return {
                "ticket_key": ticket_key,
                "status": "completed",
                "strategy": strategy,
                "knowledge": knowledge,
                "cloud_findings": cloud_findings,
                "analysis": analysis
            }

        except Exception as e:
            logger.error(f"Error processing ticket {ticket_key}: {str(e)}")
            raise

    def _determine_troubleshooting_strategy(self, ticket: Dict[str, Any]) -> Dict[str, Any]:
        """
        Use Claude to determine the troubleshooting strategy based on ticket content.

        Args:
            ticket: Parsed ticket data

        Returns:
            Troubleshooting strategy
        """
        logger.info("Determining troubleshooting strategy with Claude")

        prompt = f"""You are a network troubleshooting expert. Analyze this support ticket and determine the troubleshooting strategy.

Ticket Information:
- Key: {ticket['ticket_key']}
- Summary: {ticket['summary']}
- Description: {ticket['description']}
- Priority: {ticket['priority']}
- Network Info: {ticket['network_info']}

Based on this information, determine:
1. Issue type (connectivity, dns, firewall, routing, performance, or other)
2. Affected cloud platforms (Azure, AWS, both, or unknown)
3. Key resources to investigate (VMs, security groups, route tables, etc.)
4. Troubleshooting priority (critical, high, medium, low)
5. Recommended workflows to execute

Respond in JSON format with these fields:
{{
    "issue_type": "string",
    "cloud_platforms": ["array"],
    "key_resources": ["array"],
    "priority": "string",
    "workflows": ["array"],
    "reasoning": "string"
}}
"""

        try:
            response = self.claude.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=2000,
                temperature=0.3,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )

            strategy_text = response.content[0].text

            # Parse JSON response (simplified - in production, use proper JSON parsing)
            logger.info(f"Claude strategy: {strategy_text}")

            # For now, return a basic strategy structure
            # In production, properly parse the JSON response
            return {
                "issue_type": "connectivity",
                "cloud_platforms": ["Azure", "AWS"],
                "reasoning": strategy_text
            }

        except Exception as e:
            logger.error(f"Error determining strategy: {str(e)}")
            # Return default strategy
            return {
                "issue_type": "unknown",
                "cloud_platforms": ["Azure", "AWS"],
                "reasoning": "Failed to analyze with Claude, using default strategy"
            }

    def _gather_confluence_knowledge(self, ticket: Dict[str, Any], strategy: Dict[str, Any]) -> Dict[str, Any]:
        """
        Gather relevant knowledge from Confluence.

        Args:
            ticket: Parsed ticket data
            strategy: Troubleshooting strategy

        Returns:
            Confluence knowledge
        """
        logger.info("Gathering knowledge from Confluence")

        knowledge = {
            "runbooks": [],
            "similar_incidents": [],
            "network_diagrams": []
        }

        try:
            # Search for runbooks
            issue_type = strategy.get("issue_type", "connectivity")
            runbooks = self.confluence.search_runbooks(issue_type)
            knowledge["runbooks"] = runbooks

            # Search for similar incidents
            keywords = ticket['network_info'].get('ip_addresses', []) + \
                      ticket['network_info'].get('hostnames', [])
            if keywords:
                similar = self.confluence.search_similar_incidents(keywords[:3])
                knowledge["similar_incidents"] = similar

            logger.info(f"Found {len(runbooks)} runbooks and {len(similar)} similar incidents")

        except Exception as e:
            logger.error(f"Error gathering Confluence knowledge: {str(e)}")

        return knowledge

    def _check_cloud_resources(self, ticket: Dict[str, Any], strategy: Dict[str, Any]) -> Dict[str, Any]:
        """
        Check cloud resources in Azure and AWS.

        Args:
            ticket: Parsed ticket data
            strategy: Troubleshooting strategy

        Returns:
            Cloud findings
        """
        logger.info("Checking cloud resources")

        findings = {
            "azure": [],
            "aws": []
        }

        # Check Azure resources
        if self.azure and "Azure" in strategy.get("cloud_platforms", []):
            try:
                logger.info("Checking Azure resources")
                # Example checks - in production, determine which checks to run based on strategy
                # azure_findings = self.azure.diagnose_connectivity_issue(...)
                # findings["azure"] = azure_findings
            except Exception as e:
                logger.error(f"Error checking Azure resources: {str(e)}")

        # Check AWS resources
        if self.aws and "AWS" in strategy.get("cloud_platforms", []):
            try:
                logger.info("Checking AWS resources")
                # Example checks
                # aws_findings = self.aws.diagnose_connectivity_issue(...)
                # findings["aws"] = aws_findings
            except Exception as e:
                logger.error(f"Error checking AWS resources: {str(e)}")

        return findings

    def _analyze_findings_with_claude(self, ticket: Dict[str, Any],
                                     knowledge: Dict[str, Any],
                                     cloud_findings: Dict[str, Any]) -> Dict[str, Any]:
        """
        Use Claude to analyze all findings and generate recommendations.

        Args:
            ticket: Parsed ticket data
            knowledge: Confluence knowledge
            cloud_findings: Cloud resource findings

        Returns:
            Analysis and recommendations
        """
        logger.info("Analyzing findings with Claude")

        prompt = f"""You are a network troubleshooting expert. Analyze the following information and provide detailed recommendations.

TICKET INFORMATION:
- Summary: {ticket['summary']}
- Description: {ticket['description']}
- Network Info: {ticket['network_info']}

CONFLUENCE KNOWLEDGE:
- Runbooks found: {len(knowledge['runbooks'])}
- Similar incidents: {len(knowledge['similar_incidents'])}

CLOUD FINDINGS:
- Azure checks: {len(cloud_findings['azure'])} findings
- AWS checks: {len(cloud_findings['aws'])} findings

Based on all this information:
1. Identify the root cause(s) of the issue
2. Provide step-by-step remediation instructions
3. Suggest preventive measures
4. Rate the severity (Critical, High, Medium, Low)

Provide your analysis in a clear, structured format suitable for adding as a comment to the JIRA ticket.
"""

        try:
            response = self.claude.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=4000,
                temperature=0.3,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )

            analysis_text = response.content[0].text

            logger.info("Claude analysis complete")

            return {
                "analysis": analysis_text,
                "severity": "Medium",  # Extract from Claude's response
                "recommendations": []  # Extract from Claude's response
            }

        except Exception as e:
            logger.error(f"Error analyzing with Claude: {str(e)}")
            return {
                "analysis": "Error: Unable to complete analysis",
                "severity": "Unknown",
                "recommendations": []
            }

    def _update_jira_ticket(self, ticket_key: str, analysis: Dict[str, Any]) -> None:
        """
        Update JIRA ticket with troubleshooting findings.

        Args:
            ticket_key: JIRA ticket key
            analysis: Analysis results
        """
        logger.info(f"Updating JIRA ticket: {ticket_key}")

        try:
            # Format comment
            comment = f"""h2. Network Troubleshooting Analysis

{analysis['analysis']}

---
_This analysis was automatically generated by the Network Troubleshooting Agent_
_Severity: {analysis['severity']}_
"""

            # Add comment to ticket
            self.jira.add_comment(ticket_key, comment)

            # Add label
            self.jira.add_label(ticket_key, "auto-analyzed")

            logger.info(f"Successfully updated ticket {ticket_key}")

        except Exception as e:
            logger.error(f"Error updating JIRA ticket: {str(e)}")
            raise

    def interactive_troubleshoot(self, ticket_key: str) -> None:
        """
        Interactive troubleshooting mode where the agent asks for user input.

        Args:
            ticket_key: JIRA ticket key
        """
        logger.info(f"Starting interactive troubleshooting for {ticket_key}")

        print(f"\n{'='*80}")
        print(f"Network Troubleshooting Agent - Interactive Mode")
        print(f"Ticket: {ticket_key}")
        print(f"{'='*80}\n")

        # Process the ticket
        results = self.process_ticket(ticket_key)

        print("\n--- Troubleshooting Strategy ---")
        print(f"Issue Type: {results['strategy'].get('issue_type')}")
        print(f"Cloud Platforms: {', '.join(results['strategy'].get('cloud_platforms', []))}")

        print("\n--- Confluence Knowledge ---")
        print(f"Runbooks found: {len(results['knowledge']['runbooks'])}")
        print(f"Similar incidents: {len(results['knowledge']['similar_incidents'])}")

        print("\n--- Analysis ---")
        print(results['analysis']['analysis'])

        print(f"\n{'='*80}")
        print("Troubleshooting complete!")
        print(f"{'='*80}\n")
