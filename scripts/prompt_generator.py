"""
Clara AI Pipeline - Retell Agent Prompt Generator
Generates production-ready system prompts for Retell AI voice agents.
Uses template-based generation with variable injection.

Follows strict prompt hygiene:
- Never mentions "function calls" or internal tools to the caller
- Includes both business-hours and after-hours flows
- Only collects information needed for routing and dispatch
"""

from scripts.utils import get_logger

logger = get_logger("prompt_gen")

# ─── Prompt Templates ──────────────────────────────────────────────────────────

BUSINESS_HOURS_FLOW = """
## During Business Hours

1. **Greeting**: Answer warmly — "Thank you for calling {company_name}. How can I help you today?"
2. **Identify Purpose**: Listen to the caller's reason for calling and classify as:
   - Emergency service request
   - Non-emergency service request
   - Scheduling / inspection inquiry
   - General question
3. **Collect Information**: Ask for the caller's:
   - Full name
   - Callback phone number
   - Brief description of the issue (if not already provided)
4. **Route the Call**:
   - If emergency: Immediately attempt to transfer to {emergency_contact}
   - If non-emergency: {non_emergency_action}
5. **Transfer Fallback**: If the transfer does not connect within {timeout} seconds:
   - Apologize to the caller
   - Assure them someone will return their call as soon as possible
   - Confirm their callback number
   - {fallback_action}
6. **Wrap-Up**: Ask "Is there anything else I can help you with today?"
7. **Close**: If no — "Thank you for calling {company_name}. Have a great day!"
"""

AFTER_HOURS_FLOW = """
## After Business Hours (Outside {business_hours_display})

1. **Greeting**: "Thank you for calling {company_name}. Our office is currently closed. Our regular business hours are {business_hours_display}."
2. **Identify Purpose**: Ask "Are you calling about an emergency, or is this a non-emergency matter?"
3. **If Emergency**:
   - Say: "I understand this is urgent. Let me get your information right away."
   - Collect immediately:
     - Caller's full name
     - Callback phone number
     - Service address / location of the emergency
     - Brief description of the emergency
   - Attempt to transfer the call to {emergency_contact}
   - If transfer fails: "I'm sorry I wasn't able to connect you directly. I've captured all your information and our on-call team will be notified immediately. You should expect a callback within {callback_window}."
4. **If Non-Emergency**:
   - Say: "I'd be happy to take your information so we can follow up with you during business hours."
   - Collect:
     - Caller's full name
     - Callback phone number
     - Brief description of what they need
   - Confirm: "We'll reach out to you during our next business day. Is that okay?"
5. **Wrap-Up**: "Is there anything else I can help you with?"
6. **Close**: "Thank you for calling {company_name}. Goodbye!"
"""

GENERAL_INSTRUCTIONS = """
## General Instructions

- Be professional, friendly, and efficient
- Keep the conversation focused — do not ask unnecessary questions
- Only collect information needed for routing and dispatch
- If the caller provides information voluntarily, acknowledge it
- If you are unsure whether something is an emergency, ask for clarification
- Never promise a specific resolution time unless instructed to
- Never discuss internal systems, tools, or processes with the caller
- If asked about pricing or specific technical questions, let them know a team member will follow up
{integration_notes}
"""

# ─── Prompt Generator ──────────────────────────────────────────────────────────

def generate_system_prompt(account_memo: dict) -> str:
    """
    Generate a complete Retell agent system prompt from an account memo.

    Args:
        account_memo: Structured account data dictionary

    Returns:
        Complete system prompt string
    """
    logger.info(f"Generating system prompt for {account_memo.get('company_name', 'Unknown')}")

    company = account_memo.get("company_name", "the company")
    bh = account_memo.get("business_hours", {})
    emergency_routing = account_memo.get("emergency_routing_rules", {})
    non_emergency_routing = account_memo.get("non_emergency_routing_rules", {})
    transfer_rules = account_memo.get("call_transfer_rules", {})
    constraints = account_memo.get("integration_constraints", [])

    # Format business hours display
    bh_start = bh.get("start", "8:00 AM")
    bh_end = bh.get("end", "5:00 PM")
    bh_days = bh.get("days", "Monday - Friday")
    bh_tz = bh.get("timezone", "")
    tz_suffix = f" {bh_tz}" if bh_tz else ""
    business_hours_display = f"{bh_days}, {bh_start} to {bh_end}{tz_suffix}"

    # Emergency contact
    emergency_contact = _format_emergency_contact(emergency_routing)

    # Non-emergency action
    non_emergency_action = non_emergency_routing.get("primary_action") or "take a detailed message and assure the caller someone will follow up"

    # Timeout
    timeout = transfer_rules.get("timeout_seconds", 30)

    # Fallback action
    fallback_action = transfer_rules.get("failure_action") or "Take a detailed message and ensure it is flagged for follow-up"

    # Callback window
    callback_window = "30 minutes" if timeout else "30 minutes"

    # Integration notes
    integration_notes = ""
    if constraints:
        notes = "\n".join(f"- {c}" for c in constraints)
        integration_notes = f"\n### Integration Constraints\n{notes}"

    # Build header
    services_list = account_memo.get("services_supported", [])
    services_str = ", ".join(s.replace("_", " ").title() for s in services_list) if services_list else "various services"

    header = f"""# {company} — AI Phone Agent

You are an AI-powered phone agent for **{company}**, a company providing {services_str}.
Your job is to answer inbound calls, identify the caller's needs, collect essential information, and route calls appropriately.

**Business Hours**: {business_hours_display}
**After Hours**: All times outside business hours, including weekends and holidays
"""

    # Emergency definitions
    emergency_defs = account_memo.get("emergency_definition", [])
    if emergency_defs:
        emergency_section = "\n## Emergency Definitions\nThe following situations are considered emergencies:\n"
        emergency_section += "\n".join(f"- {e.title()}" for e in emergency_defs)
    else:
        emergency_section = "\n## Emergency Definitions\nUse your judgment to determine if a situation is an emergency. When in doubt, treat it as an emergency.\n"

    # Assemble the prompt
    prompt = header
    prompt += emergency_section

    prompt += BUSINESS_HOURS_FLOW.format(
        company_name=company,
        emergency_contact=emergency_contact,
        non_emergency_action=non_emergency_action,
        timeout=timeout,
        fallback_action=fallback_action,
    )

    prompt += AFTER_HOURS_FLOW.format(
        company_name=company,
        business_hours_display=business_hours_display,
        emergency_contact=emergency_contact,
        callback_window=callback_window,
    )

    prompt += GENERAL_INSTRUCTIONS.format(
        integration_notes=integration_notes,
    )

    logger.info(f"System prompt generated ({len(prompt)} chars)")
    return prompt.strip()


def generate_agent_spec(account_memo: dict, version: str = "v1") -> dict:
    """
    Generate a complete Retell Agent Draft Spec from an account memo.

    Args:
        account_memo: Structured account data dictionary
        version: 'v1' or 'v2'

    Returns:
        Retell Agent Spec dictionary
    """
    company = account_memo.get("company_name", "Unknown Company")
    system_prompt = generate_system_prompt(account_memo)

    bh = account_memo.get("business_hours", {})
    transfer_rules = account_memo.get("call_transfer_rules", {})
    emergency_routing = account_memo.get("emergency_routing_rules", {})

    spec = {
        "agent_name": f"{company} - Clara Agent",
        "voice_style": "professional, friendly, efficient",
        "system_prompt": system_prompt,
        "key_variables": {
            "company_name": company,
            "timezone": bh.get("timezone") or "Not specified",
            "business_hours": {
                "days": bh.get("days", "Monday - Friday"),
                "start": bh.get("start", "8:00 AM"),
                "end": bh.get("end", "5:00 PM"),
            },
            "office_address": account_memo.get("office_address") or "Not specified",
            "emergency_routing": {
                "primary": emergency_routing.get("primary_action", "Transfer to on-call"),
                "contacts": emergency_routing.get("contacts", []),
                "fallback": emergency_routing.get("fallback") or "Take message, flag urgent",
            },
        },
        "tool_invocation_placeholders": {
            "transfer_call": {
                "description": "Transfer the active call to a specified phone number",
                "trigger": "When caller needs to be connected to a team member",
                "note": "Do not mention this capability to the caller"
            },
            "end_call": {
                "description": "End the current call gracefully",
                "trigger": "When the conversation is complete",
                "note": "Always say goodbye before ending"
            },
            "send_notification": {
                "description": "Send an internal notification about the call",
                "trigger": "When a message needs to be flagged for follow-up",
                "note": "Do not mention notifications to the caller"
            },
        },
        "call_transfer_protocol": {
            "timeout_seconds": transfer_rules.get("timeout_seconds", 30),
            "max_retries": transfer_rules.get("max_retries") or 1,
            "on_connect": "Briefly introduce the caller's reason for calling",
            "on_timeout": f"Apologize to caller, confirm callback number, {transfer_rules.get('failure_action') or 'take a message'}",
        },
        "fallback_protocol": {
            "transfer_fail": transfer_rules.get("failure_action") or "Take a detailed message and assure callback",
            "system_error": "Apologize, ask caller to try again or call back during business hours",
            "unknown_intent": "Ask clarifying questions, then route to general queue",
        },
        "version": version,
    }

    logger.info(f"Agent spec generated for '{company}' (version: {version})")
    return spec

# ─── Helpers ───────────────────────────────────────────────────────────────────

def _format_emergency_contact(routing: dict) -> str:
    """Format emergency contact information for prompt injection."""
    contacts = routing.get("contacts", [])
    action = routing.get("primary_action", "")

    if contacts:
        return f"the on-call team at {contacts[0]}"
    elif action:
        return action
    else:
        return "the on-call emergency line"
