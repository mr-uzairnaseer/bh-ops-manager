#!/usr/bin/env python3
"""
Zapier Webhook: Flask endpoint for subdivision research triggers.
Receives JSON payloads with record_id, validates, and dispatches to the
subdivision_research_agent for processing.

Endpoint: POST /webhook/subdivision-research
Port: 5000
"""

import os
import sys
import json
import logging
from datetime import datetime

from flask import Flask, request, jsonify

# ──────────────────────────────────────────────────────────────────────────────
# CONFIGURATION
# ──────────────────────────────────────────────────────────────────────────────

PORT = 5000
HOST = '0.0.0.0'
DEBUG = os.environ.get('FLASK_DEBUG', 'false').lower() == 'true'

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger('zapier_webhook')

# ──────────────────────────────────────────────────────────────────────────────
# FLASK APP
# ──────────────────────────────────────────────────────────────────────────────

app = Flask(__name__)


# ──────────────────────────────────────────────────────────────────────────────
# SUBDIVISION RESEARCH AGENT INTERFACE
# ──────────────────────────────────────────────────────────────────────────────

class SubdivisionResearchAgent:
    """
    Interface to the subdivision research agent.
    This agent performs automated research on a prospect record
    including zoning checks, comp analysis, and subdivision feasibility.
    """

    def run(self, record_id: str, context: dict = None) -> dict:
        """
        Execute subdivision research for a given record.

        Args:
            record_id: Airtable record ID (starts with "rec")
            context: Optional additional context dict

        Returns:
            Dict with research results including:
              - status: 'success' or 'error'
              - record_id: the processed record ID
              - findings: dict of research findings
              - timestamp: ISO timestamp of completion
        """
        logger.info(f"Starting subdivision research for record: {record_id}")

        try:
            # Import the airtable client to fetch record data
            tools_dir = os.path.dirname(os.path.abspath(__file__))
            if tools_dir not in sys.path:
                sys.path.insert(0, tools_dir)

            from airtable_client import AirtableClient, PROSPECTS_TABLE

            client = AirtableClient()
            record = client.get_record(PROSPECTS_TABLE, record_id)

            if not record:
                return {
                    'status': 'error',
                    'record_id': record_id,
                    'error': f'Record not found: {record_id}',
                    'timestamp': datetime.utcnow().isoformat() + 'Z',
                }

            fields = record.get('fields', {})

            # Extract key data for research
            county = fields.get('County', '')
            state = fields.get('State', '')
            acreage = fields.get('Acreage', 0)
            asking_price = fields.get('Asking Price', 0)
            listing_url = fields.get('Listing URL', '')

            # Perform research steps
            findings = {
                'record_id': record_id,
                'county': county,
                'state': state,
                'acreage': acreage,
                'asking_price': asking_price,
                'listing_url': listing_url,
                'zoning_check': self._check_zoning(county, state),
                'subdivision_feasibility': self._assess_feasibility(acreage, asking_price),
                'comp_analysis': self._run_comp_analysis(county, state, acreage),
                'recommended_actions': self._recommend_actions(fields),
            }

            # Update the record with research findings
            update_fields = {
                'Notes': self._format_research_notes(findings),
            }

            if context and context.get('update_stage', True):
                update_fields['Stage'] = 'Research Complete'

            client.update_record(PROSPECTS_TABLE, record_id, update_fields)

            logger.info(f"Research complete for record: {record_id}")

            return {
                'status': 'success',
                'record_id': record_id,
                'findings': findings,
                'timestamp': datetime.utcnow().isoformat() + 'Z',
            }

        except Exception as e:
            logger.error(f"Research failed for {record_id}: {str(e)}")
            return {
                'status': 'error',
                'record_id': record_id,
                'error': str(e),
                'timestamp': datetime.utcnow().isoformat() + 'Z',
            }

    def _check_zoning(self, county: str, state: str) -> dict:
        """Check zoning and subdivision regulations for the county."""
        return {
            'county': county,
            'state': state,
            'status': 'pending_manual_review',
            'notes': (
                f'Zoning verification required for {county} County, {state}. '
                'Check county planning department for subdivision ordinance, '
                'minimum lot sizes, and road frontage requirements.'
            ),
        }

    def _assess_feasibility(self, acreage: float, asking_price: float) -> dict:
        """Assess subdivision feasibility based on acreage and price."""
        if not acreage or acreage <= 0:
            return {'feasible': False, 'reason': 'Invalid acreage'}

        asking_ppa = asking_price / acreage if asking_price and acreage else 0

        if acreage >= 20:
            lot_scenarios = [
                {'lots': max(2, int(acreage / 10)), 'lot_size': round(acreage / max(2, int(acreage / 10)), 1)},
                {'lots': max(2, int(acreage / 7)), 'lot_size': round(acreage / max(2, int(acreage / 7)), 1)},
                {'lots': max(2, int(acreage / 5)), 'lot_size': round(acreage / max(2, int(acreage / 5)), 1)},
            ]
            feasibility = 'high'
        elif acreage >= 10:
            lot_scenarios = [
                {'lots': 2, 'lot_size': round(acreage / 2, 1)},
                {'lots': 3, 'lot_size': round(acreage / 3, 1)},
            ]
            feasibility = 'medium'
        elif acreage >= 5:
            lot_scenarios = [
                {'lots': 2, 'lot_size': round(acreage / 2, 1)},
            ]
            feasibility = 'low'
        else:
            lot_scenarios = []
            feasibility = 'not_viable'

        return {
            'feasible': feasibility != 'not_viable',
            'feasibility_level': feasibility,
            'acreage': acreage,
            'asking_ppa': round(asking_ppa, 2),
            'lot_scenarios': lot_scenarios,
        }

    def _run_comp_analysis(self, county: str, state: str, acreage: float) -> dict:
        """Run comparable sales analysis stub."""
        return {
            'status': 'pending',
            'notes': (
                f'Comp analysis needed for {county} County, {state}. '
                f'Target acreage: {acreage}. '
                'Pull recent sales data for 2-5 acre lots and 5-10 acre lots '
                'to establish resale PPA benchmarks.'
            ),
        }

    def _recommend_actions(self, fields: dict) -> list:
        """Generate recommended next actions based on record data."""
        actions = []
        acreage = fields.get('Acreage', 0) or 0
        asking_price = fields.get('Asking Price', 0) or 0

        if acreage >= 20:
            actions.append('Verify county subdivision regulations (major subdivide candidate)')
        elif acreage >= 10:
            actions.append('Check minor subdivision feasibility with county planning')

        if asking_price > 0 and acreage > 0:
            ppa = asking_price / acreage
            if ppa < 5000:
                actions.append('Strong PPA — prioritize comp analysis')
            elif ppa < 8000:
                actions.append('Moderate PPA — verify resale demand')

        if fields.get('Road Type / Access'):
            road = str(fields['Road Type / Access']).lower()
            if 'dirt' in road or 'unimproved' in road:
                actions.append('Verify road access quality and improvement costs')

        if not fields.get('Utilities'):
            actions.append('Confirm utility availability (water, electric, septic feasibility)')

        if not actions:
            actions.append('Standard due diligence — verify all property details')

        return actions

    def _format_research_notes(self, findings: dict) -> str:
        """Format research findings into a notes string."""
        lines = [
            f"[Automated Research - {datetime.now().strftime('%Y-%m-%d %H:%M')}]",
            f"County: {findings.get('county', 'N/A')}, {findings.get('state', 'N/A')}",
            f"Acreage: {findings.get('acreage', 'N/A')}",
            f"Asking: ${findings.get('asking_price', 0):,.0f}",
            "",
        ]

        feasibility = findings.get('subdivision_feasibility', {})
        if feasibility.get('feasible'):
            lines.append(f"Subdivision Feasibility: {feasibility.get('feasibility_level', 'N/A').upper()}")
            for scenario in feasibility.get('lot_scenarios', []):
                lines.append(f"  Scenario: {scenario['lots']} lots @ {scenario['lot_size']} acres each")
        else:
            lines.append("Subdivision Feasibility: NOT VIABLE")

        lines.append("")
        lines.append("Recommended Actions:")
        for action in findings.get('recommended_actions', []):
            lines.append(f"  - {action}")

        return "\n".join(lines)


# Singleton agent instance
subdivision_research_agent = SubdivisionResearchAgent()


# ──────────────────────────────────────────────────────────────────────────────
# ROUTES
# ──────────────────────────────────────────────────────────────────────────────

@app.route('/webhook/subdivision-research', methods=['POST'])
def subdivision_research_webhook():
    """
    POST /webhook/subdivision-research

    Receives JSON payload:
    {
        "record_id": "recXXXXXXXXXXXXXX",
        "context": { ... optional ... }
    }

    Validates record_id format (must start with "rec"), then dispatches
    to the subdivision_research_agent.

    Returns JSON:
    {
        "status": "success" | "error",
        "record_id": "recXXXXX",
        "findings": { ... },
        "timestamp": "2026-03-20T..."
    }
    """
    # Validate content type
    if not request.is_json:
        logger.warning("Received non-JSON request")
        return jsonify({
            'status': 'error',
            'error': 'Content-Type must be application/json',
        }), 400

    # Parse payload
    data = request.get_json(silent=True)
    if not data:
        logger.warning("Empty or invalid JSON payload")
        return jsonify({
            'status': 'error',
            'error': 'Invalid or empty JSON payload',
        }), 400

    # Extract and validate record_id
    record_id = data.get('record_id')
    if not record_id:
        logger.warning("Missing record_id in payload")
        return jsonify({
            'status': 'error',
            'error': 'Missing required field: record_id',
        }), 400

    if not isinstance(record_id, str):
        logger.warning(f"record_id is not a string: {type(record_id)}")
        return jsonify({
            'status': 'error',
            'error': 'record_id must be a string',
        }), 400

    if not record_id.startswith('rec'):
        logger.warning(f"Invalid record_id format: {record_id}")
        return jsonify({
            'status': 'error',
            'error': 'Invalid record_id format. Must start with "rec".',
        }), 400

    # Extract optional context
    context = data.get('context', {})
    if not isinstance(context, dict):
        context = {}

    logger.info(f"Webhook received: record_id={record_id}")

    # Dispatch to agent
    result = subdivision_research_agent.run(record_id, context)

    # Determine HTTP status
    if result.get('status') == 'success':
        http_status = 200
    else:
        http_status = 500

    return jsonify(result), http_status


@app.route('/health', methods=['GET'])
def health_check():
    """GET /health — Simple health check endpoint."""
    return jsonify({
        'status': 'healthy',
        'service': 'bh-land-group-webhook',
        'timestamp': datetime.utcnow().isoformat() + 'Z',
    }), 200


@app.route('/', methods=['GET'])
def index():
    """GET / — Service info."""
    return jsonify({
        'service': 'BH Land Group Webhook Service',
        'endpoints': {
            'POST /webhook/subdivision-research': 'Trigger subdivision research for a prospect',
            'GET /health': 'Health check',
        },
    }), 200


# ──────────────────────────────────────────────────────────────────────────────
# MAIN
# ──────────────────────────────────────────────────────────────────────────────

if __name__ == '__main__':
    logger.info(f"Starting webhook server on {HOST}:{PORT}")
    logger.info("Endpoints:")
    logger.info(f"  POST http://{HOST}:{PORT}/webhook/subdivision-research")
    logger.info(f"  GET  http://{HOST}:{PORT}/health")
    app.run(host=HOST, port=PORT, debug=DEBUG)
