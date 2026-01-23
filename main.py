#!/usr/bin/env python3
"""
Network Troubleshooting Agent - Main Entry Point

This script provides a command-line interface for the network troubleshooting agent.
"""
import argparse
import sys
from src.agent import NetworkTroubleshootingAgent
from src.config import get_settings
from src.utils.logger import setup_logging, get_logger

logger = get_logger(__name__)


def main():
    """Main entry point for the network troubleshooting agent."""
    parser = argparse.ArgumentParser(
        description="Network Troubleshooting Agent - Automated network diagnostics using Claude AI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Process a single ticket
  python main.py --ticket NETOPS-123

  # Process ticket in interactive mode
  python main.py --ticket NETOPS-123 --interactive

  # Set custom log level
  python main.py --ticket NETOPS-123 --log-level DEBUG

  # Dry run mode (no changes made)
  python main.py --ticket NETOPS-123 --dry-run
        """
    )

    parser.add_argument(
        "--ticket",
        "-t",
        type=str,
        required=True,
        help="JIRA ticket key to process (e.g., NETOPS-123)"
    )

    parser.add_argument(
        "--interactive",
        "-i",
        action="store_true",
        help="Run in interactive mode with user prompts"
    )

    parser.add_argument(
        "--log-level",
        "-l",
        type=str,
        choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
        help="Set logging level (overrides .env setting)"
    )

    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Run without making actual changes"
    )

    parser.add_argument(
        "--workflow",
        "-w",
        type=str,
        choices=["connectivity", "dns", "firewall", "routing"],
        help="Run specific workflow (optional)"
    )

    args = parser.parse_args()

    # Load settings
    settings = get_settings()

    # Override settings from command line args
    if args.log_level:
        settings.log_level = args.log_level

    if args.dry_run:
        settings.dry_run = True

    if args.interactive:
        settings.agent_mode = "interactive"

    # Setup logging
    setup_logging(level=settings.log_level)

    logger.info("=" * 80)
    logger.info("Network Troubleshooting Agent")
    logger.info("=" * 80)
    logger.info(f"Ticket: {args.ticket}")
    logger.info(f"Mode: {settings.agent_mode}")
    logger.info(f"Dry Run: {settings.dry_run}")
    logger.info(f"Log Level: {settings.log_level}")
    logger.info("=" * 80)

    try:
        # Initialize agent
        agent = NetworkTroubleshootingAgent()

        # Process ticket
        if settings.agent_mode == "interactive":
            agent.interactive_troubleshoot(args.ticket)
        else:
            results = agent.process_ticket(args.ticket)

            # Display results
            logger.info("\n" + "=" * 80)
            logger.info("TROUBLESHOOTING COMPLETE")
            logger.info("=" * 80)
            logger.info(f"Status: {results['status']}")
            logger.info(f"Issue Type: {results['strategy'].get('issue_type', 'Unknown')}")
            logger.info(f"Cloud Platforms: {', '.join(results['strategy'].get('cloud_platforms', []))}")
            logger.info(f"Confluence Runbooks: {len(results['knowledge']['runbooks'])}")
            logger.info(f"Similar Incidents: {len(results['knowledge']['similar_incidents'])}")
            logger.info(f"Azure Findings: {len(results['cloud_findings']['azure'])}")
            logger.info(f"AWS Findings: {len(results['cloud_findings']['aws'])}")
            logger.info("=" * 80)

            if settings.dry_run:
                logger.warning("\nDRY RUN MODE: No changes were made to JIRA ticket")
            else:
                logger.info(f"\nJIRA ticket {args.ticket} has been updated with findings")

        return 0

    except KeyboardInterrupt:
        logger.warning("\nOperation cancelled by user")
        return 130

    except Exception as e:
        logger.error(f"\nError: {str(e)}", exc_info=True)
        return 1


if __name__ == "__main__":
    sys.exit(main())
