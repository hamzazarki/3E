"""Confluence integration client for knowledge retrieval."""
from typing import Dict, List, Any, Optional
from atlassian import Confluence
from tenacity import retry, stop_after_attempt, wait_exponential
from src.utils.logger import get_logger

logger = get_logger(__name__)


class ConfluenceClient:
    """Client for interacting with Confluence."""

    def __init__(self, url: str, email: str, api_token: str, space_key: str):
        """
        Initialize Confluence client.

        Args:
            url: Confluence instance URL
            email: User email
            api_token: API token
            space_key: Default space key (e.g., 'NETDOCS')
        """
        self.url = url
        self.email = email
        self.api_token = api_token
        self.space_key = space_key

        self.client = Confluence(
            url=url,
            username=email,
            password=api_token,
            cloud=True
        )

        logger.info(f"Initialized Confluence client for {url}")

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def search_pages(self, query: str, space_key: Optional[str] = None, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Search for Confluence pages using CQL.

        Args:
            query: Search query
            space_key: Space key to search in (defaults to configured space)
            limit: Maximum number of results

        Returns:
            List of page dictionaries
        """
        try:
            space = space_key or self.space_key
            logger.info(f"Searching Confluence pages in space '{space}' with query: {query}")

            # Build CQL query
            cql = f'type=page and space="{space}" and text~"{query}"'

            results = self.client.cql(cql, limit=limit)

            pages = []
            for result in results.get('results', []):
                content = result.get('content', {})
                pages.append({
                    "id": content.get('id'),
                    "title": content.get('title'),
                    "url": f"{self.url}/wiki{content.get('_links', {}).get('webui', '')}",
                    "space": content.get('space', {}).get('key'),
                    "excerpt": result.get('excerpt', '')
                })

            logger.info(f"Found {len(pages)} pages matching query")
            return pages

        except Exception as e:
            logger.error(f"Error searching Confluence pages: {str(e)}")
            raise

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def get_page_content(self, page_id: str, expand: str = "body.storage,version") -> Dict[str, Any]:
        """
        Get full page content by ID.

        Args:
            page_id: Page ID
            expand: Fields to expand (default: body.storage,version)

        Returns:
            Page content dictionary
        """
        try:
            logger.info(f"Fetching Confluence page: {page_id}")

            page = self.client.get_page_by_id(page_id, expand=expand)

            content = {
                "id": page.get('id'),
                "title": page.get('title'),
                "space": page.get('space', {}).get('key'),
                "url": f"{self.url}/wiki{page.get('_links', {}).get('webui', '')}",
                "body": page.get('body', {}).get('storage', {}).get('value', ''),
                "version": page.get('version', {}).get('number'),
                "last_updated": page.get('version', {}).get('when'),
                "last_updated_by": page.get('version', {}).get('by', {}).get('displayName')
            }

            logger.info(f"Successfully fetched page: {page.get('title')}")
            return content

        except Exception as e:
            logger.error(f"Error fetching page {page_id}: {str(e)}")
            raise

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def get_page_by_title(self, title: str, space_key: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """
        Get page by title.

        Args:
            title: Page title
            space_key: Space key (defaults to configured space)

        Returns:
            Page content dictionary or None if not found
        """
        try:
            space = space_key or self.space_key
            logger.info(f"Fetching Confluence page '{title}' in space '{space}'")

            page = self.client.get_page_by_title(space=space, title=title, expand="body.storage,version")

            if not page:
                logger.warning(f"Page '{title}' not found in space '{space}'")
                return None

            content = {
                "id": page.get('id'),
                "title": page.get('title'),
                "space": space,
                "url": f"{self.url}/wiki{page.get('_links', {}).get('webui', '')}",
                "body": page.get('body', {}).get('storage', {}).get('value', ''),
                "version": page.get('version', {}).get('number'),
                "last_updated": page.get('version', {}).get('when')
            }

            logger.info(f"Successfully fetched page: {title}")
            return content

        except Exception as e:
            logger.error(f"Error fetching page '{title}': {str(e)}")
            raise

    def search_runbooks(self, issue_type: str, space_key: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Search for runbooks related to a specific issue type.

        Args:
            issue_type: Type of issue (e.g., 'connectivity', 'dns', 'firewall')
            space_key: Space key (defaults to configured space)

        Returns:
            List of runbook pages
        """
        try:
            space = space_key or self.space_key
            logger.info(f"Searching for runbooks related to: {issue_type}")

            # Search for pages with 'runbook' and the issue type
            cql = f'type=page and space="{space}" and (title~"runbook*{issue_type}" or text~"{issue_type} runbook")'
            results = self.client.cql(cql, limit=5)

            runbooks = []
            for result in results.get('results', []):
                content = result.get('content', {})
                runbooks.append({
                    "id": content.get('id'),
                    "title": content.get('title'),
                    "url": f"{self.url}/wiki{content.get('_links', {}).get('webui', '')}",
                    "excerpt": result.get('excerpt', '')
                })

            logger.info(f"Found {len(runbooks)} runbooks for '{issue_type}'")
            return runbooks

        except Exception as e:
            logger.error(f"Error searching runbooks: {str(e)}")
            raise

    def search_similar_incidents(self, keywords: List[str], space_key: Optional[str] = None, limit: int = 5) -> List[Dict[str, Any]]:
        """
        Search for similar past incidents.

        Args:
            keywords: List of keywords to search for
            space_key: Space key (defaults to configured space)
            limit: Maximum number of results

        Returns:
            List of similar incident pages
        """
        try:
            space = space_key or self.space_key
            keyword_str = " ".join(keywords)
            logger.info(f"Searching for similar incidents with keywords: {keyword_str}")

            # Search for incident reports or postmortems
            cql = f'type=page and space="{space}" and (label="incident" or label="postmortem") and text~"{keyword_str}"'
            results = self.client.cql(cql, limit=limit)

            incidents = []
            for result in results.get('results', []):
                content = result.get('content', {})
                incidents.append({
                    "id": content.get('id'),
                    "title": content.get('title'),
                    "url": f"{self.url}/wiki{content.get('_links', {}).get('webui', '')}",
                    "excerpt": result.get('excerpt', ''),
                    "space": content.get('space', {}).get('key')
                })

            logger.info(f"Found {len(incidents)} similar incidents")
            return incidents

        except Exception as e:
            logger.error(f"Error searching similar incidents: {str(e)}")
            raise

    def get_network_diagram(self, service_name: str, space_key: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """
        Find network diagram for a specific service.

        Args:
            service_name: Name of the service
            space_key: Space key (defaults to configured space)

        Returns:
            Page containing network diagram or None
        """
        try:
            space = space_key or self.space_key
            logger.info(f"Searching for network diagram for service: {service_name}")

            # Search for network architecture or diagram pages
            cql = f'type=page and space="{space}" and (title~"*{service_name}*diagram" or title~"*{service_name}*architecture")'
            results = self.client.cql(cql, limit=3)

            diagrams = []
            for result in results.get('results', []):
                content = result.get('content', {})
                diagrams.append({
                    "id": content.get('id'),
                    "title": content.get('title'),
                    "url": f"{self.url}/wiki{content.get('_links', {}).get('webui', '')}",
                    "excerpt": result.get('excerpt', '')
                })

            if diagrams:
                logger.info(f"Found {len(diagrams)} network diagrams for '{service_name}'")
                return diagrams[0]  # Return the most relevant one
            else:
                logger.warning(f"No network diagram found for '{service_name}'")
                return None

        except Exception as e:
            logger.error(f"Error searching network diagram: {str(e)}")
            raise

    def extract_configuration_baseline(self, page_id: str) -> Dict[str, Any]:
        """
        Extract configuration baseline from a Confluence page.

        Args:
            page_id: Page ID containing configuration baseline

        Returns:
            Extracted configuration data
        """
        try:
            logger.info(f"Extracting configuration baseline from page: {page_id}")

            page = self.get_page_content(page_id)
            body = page.get('body', '')

            # This is a simplified extraction - in production, you'd parse tables, code blocks, etc.
            baseline = {
                "page_id": page_id,
                "page_title": page.get('title'),
                "url": page.get('url'),
                "raw_content": body,
                "last_updated": page.get('last_updated')
            }

            logger.info("Successfully extracted configuration baseline")
            return baseline

        except Exception as e:
            logger.error(f"Error extracting configuration baseline: {str(e)}")
            raise

    def get_child_pages(self, parent_page_id: str) -> List[Dict[str, Any]]:
        """
        Get all child pages of a parent page.

        Args:
            parent_page_id: Parent page ID

        Returns:
            List of child pages
        """
        try:
            logger.info(f"Fetching child pages for: {parent_page_id}")

            children = self.client.get_page_child_by_type(parent_page_id, type='page')

            child_pages = []
            for child in children:
                child_pages.append({
                    "id": child.get('id'),
                    "title": child.get('title'),
                    "url": f"{self.url}/wiki{child.get('_links', {}).get('webui', '')}"
                })

            logger.info(f"Found {len(child_pages)} child pages")
            return child_pages

        except Exception as e:
            logger.error(f"Error fetching child pages: {str(e)}")
            raise
