"""JIRA Service Desk integration client."""
from typing import Dict, List, Any, Optional
from jira import JIRA
from atlassian import Jira
import requests
from tenacity import retry, stop_after_attempt, wait_exponential
from src.utils.logger import get_logger

logger = get_logger(__name__)


class JiraServiceDeskClient:
    """Client for interacting with JIRA Service Desk."""

    def __init__(self, url: str, email: str, api_token: str, project_key: str):
        """
        Initialize JIRA client.

        Args:
            url: JIRA instance URL
            email: User email
            api_token: API token
            project_key: Project key (e.g., 'NETOPS')
        """
        self.url = url
        self.email = email
        self.api_token = api_token
        self.project_key = project_key

        # Initialize both JIRA clients (different libraries have different features)
        self.jira_client = JIRA(
            server=url,
            basic_auth=(email, api_token)
        )
        self.atlassian_client = Jira(
            url=url,
            username=email,
            password=api_token,
            cloud=True
        )

        logger.info(f"Initialized JIRA client for {url}")

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def get_ticket(self, ticket_key: str) -> Dict[str, Any]:
        """
        Get ticket details by key.

        Args:
            ticket_key: Ticket key (e.g., 'NETOPS-123')

        Returns:
            Ticket data dictionary
        """
        try:
            logger.info(f"Fetching ticket: {ticket_key}")
            issue = self.jira_client.issue(ticket_key, expand='changelog,renderedFields')

            ticket_data = {
                "key": issue.key,
                "fields": {
                    "summary": issue.fields.summary,
                    "description": issue.fields.description or "",
                    "status": {"name": issue.fields.status.name},
                    "priority": {"name": issue.fields.priority.name if hasattr(issue.fields, 'priority') and issue.fields.priority else "Medium"},
                    "reporter": {"displayName": issue.fields.reporter.displayName},
                    "assignee": issue.fields.assignee,
                    "created": issue.fields.created,
                    "updated": issue.fields.updated,
                    "labels": issue.fields.labels if hasattr(issue.fields, 'labels') else [],
                    "components": [{"name": c.name} for c in issue.fields.components] if hasattr(issue.fields, 'components') else []
                }
            }

            logger.info(f"Successfully fetched ticket: {ticket_key}")
            return ticket_data

        except Exception as e:
            logger.error(f"Error fetching ticket {ticket_key}: {str(e)}")
            raise

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def add_comment(self, ticket_key: str, comment: str, internal: bool = False) -> Dict[str, Any]:
        """
        Add a comment to a ticket.

        Args:
            ticket_key: Ticket key
            comment: Comment text
            internal: Whether comment is internal only

        Returns:
            Comment data
        """
        try:
            logger.info(f"Adding comment to ticket: {ticket_key}")

            # Add comment using JIRA client
            new_comment = self.jira_client.add_comment(ticket_key, comment)

            logger.info(f"Successfully added comment to {ticket_key}")
            return {
                "id": new_comment.id,
                "body": new_comment.body,
                "created": new_comment.created
            }

        except Exception as e:
            logger.error(f"Error adding comment to {ticket_key}: {str(e)}")
            raise

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def update_ticket(self, ticket_key: str, fields: Dict[str, Any]) -> bool:
        """
        Update ticket fields.

        Args:
            ticket_key: Ticket key
            fields: Dictionary of fields to update

        Returns:
            True if successful
        """
        try:
            logger.info(f"Updating ticket: {ticket_key}")
            issue = self.jira_client.issue(ticket_key)
            issue.update(fields=fields)

            logger.info(f"Successfully updated ticket: {ticket_key}")
            return True

        except Exception as e:
            logger.error(f"Error updating ticket {ticket_key}: {str(e)}")
            raise

    def add_label(self, ticket_key: str, label: str) -> bool:
        """
        Add a label to a ticket.

        Args:
            ticket_key: Ticket key
            label: Label to add

        Returns:
            True if successful
        """
        try:
            logger.info(f"Adding label '{label}' to ticket: {ticket_key}")
            issue = self.jira_client.issue(ticket_key)
            current_labels = issue.fields.labels
            if label not in current_labels:
                current_labels.append(label)
                issue.update(fields={"labels": current_labels})
                logger.info(f"Successfully added label '{label}' to {ticket_key}")
            else:
                logger.info(f"Label '{label}' already exists on {ticket_key}")

            return True

        except Exception as e:
            logger.error(f"Error adding label to {ticket_key}: {str(e)}")
            raise

    def transition_ticket(self, ticket_key: str, transition_name: str) -> bool:
        """
        Transition a ticket to a new status.

        Args:
            ticket_key: Ticket key
            transition_name: Name of the transition (e.g., 'In Progress', 'Resolved')

        Returns:
            True if successful
        """
        try:
            logger.info(f"Transitioning ticket {ticket_key} to '{transition_name}'")
            issue = self.jira_client.issue(ticket_key)

            # Get available transitions
            transitions = self.jira_client.transitions(issue)
            transition_id = None

            for t in transitions:
                if t['name'].lower() == transition_name.lower():
                    transition_id = t['id']
                    break

            if transition_id:
                self.jira_client.transition_issue(issue, transition_id)
                logger.info(f"Successfully transitioned {ticket_key} to '{transition_name}'")
                return True
            else:
                logger.warning(f"Transition '{transition_name}' not found for {ticket_key}")
                return False

        except Exception as e:
            logger.error(f"Error transitioning ticket {ticket_key}: {str(e)}")
            raise

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def search_tickets(self, jql: str, max_results: int = 50) -> List[Dict[str, Any]]:
        """
        Search for tickets using JQL.

        Args:
            jql: JQL query string
            max_results: Maximum number of results

        Returns:
            List of ticket dictionaries
        """
        try:
            logger.info(f"Searching tickets with JQL: {jql}")
            issues = self.jira_client.search_issues(jql, maxResults=max_results)

            tickets = []
            for issue in issues:
                tickets.append({
                    "key": issue.key,
                    "summary": issue.fields.summary,
                    "status": issue.fields.status.name,
                    "priority": issue.fields.priority.name if hasattr(issue.fields, 'priority') and issue.fields.priority else "Medium",
                    "created": issue.fields.created
                })

            logger.info(f"Found {len(tickets)} tickets")
            return tickets

        except Exception as e:
            logger.error(f"Error searching tickets: {str(e)}")
            raise

    def attach_file(self, ticket_key: str, file_path: str, file_name: Optional[str] = None) -> bool:
        """
        Attach a file to a ticket.

        Args:
            ticket_key: Ticket key
            file_path: Path to file
            file_name: Optional custom file name

        Returns:
            True if successful
        """
        try:
            logger.info(f"Attaching file to ticket: {ticket_key}")
            issue = self.jira_client.issue(ticket_key)

            with open(file_path, 'rb') as f:
                self.jira_client.add_attachment(issue=issue, attachment=f, filename=file_name)

            logger.info(f"Successfully attached file to {ticket_key}")
            return True

        except Exception as e:
            logger.error(f"Error attaching file to {ticket_key}: {str(e)}")
            raise

    def get_comments(self, ticket_key: str) -> List[Dict[str, Any]]:
        """
        Get all comments from a ticket.

        Args:
            ticket_key: Ticket key

        Returns:
            List of comment dictionaries
        """
        try:
            logger.info(f"Fetching comments for ticket: {ticket_key}")
            issue = self.jira_client.issue(ticket_key, expand='renderedFields')
            comments = []

            for comment in issue.fields.comment.comments:
                comments.append({
                    "id": comment.id,
                    "author": comment.author.displayName,
                    "body": comment.body,
                    "created": comment.created,
                    "updated": comment.updated
                })

            logger.info(f"Found {len(comments)} comments for {ticket_key}")
            return comments

        except Exception as e:
            logger.error(f"Error fetching comments for {ticket_key}: {str(e)}")
            raise
