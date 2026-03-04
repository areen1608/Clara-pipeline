"""
Clara AI Pipeline - Rule-Based Transcript Extractor
Extracts structured account data from demo/onboarding call transcripts
using regex patterns, keyword matching, and section-aware parsing.

Zero-cost: No LLM API calls. Pure rule-based extraction.
"""

import re
from typing import Optional
from scripts.utils import get_logger, generate_account_id

logger = get_logger("extractor")

# ─── Regex Patterns ────────────────────────────────────────────────────────────

PATTERNS = {
    "company_name": [
        # "I'm Mark from Patriot Fire Protection" / "I'm with Guardian Alarm Systems"
        r"(?:I'm|I am)\s+\w+\s+(?:from|with)\s+([A-Z][A-Za-z0-9\s&\-\'\.]{2,50}?)(?:\.|,|\s*We|\s*I|\s*Our|\s*The)",
        # "this is Sarah from Summit Mechanical Services"
        r"(?:this is|I'm|I am)\s+\w+\s+(?:from|with)\s+([A-Z][A-Za-z0-9\s&\-\'\.]{2,50}?)(?:\.|,|\s*We|\s*I|\s*Our|\s*The)",
        # "welcome to Patriot Fire Protection" or "thank you for calling Patriot Fire Protection"
        r"(?:welcome to|thank you for calling)\s+([A-Z][A-Za-z0-9\s&\-\'\.]{2,50}?)(?:\.|,|\s*How|\s*We|\s*I)",
        # "the onboarding for Guardian Alarm Systems" / "configured for Pacific Electric"
        r"(?:onboarding (?:for|session for)|configured for|set up .* for)\s+([A-Z][A-Za-z0-9\s&\-\'\.]{2,50}?)(?:\.|,|\s*Let|\s*I|\s*We)",
        # Fallback: "Company name is X" / "company called X"
        r"(?:company|business|organization|firm)\s*(?:name|called|is)?\s*(?:is|:)?\s*[\"']?([A-Z][A-Za-z0-9\s&\-\'\.]{2,50}?)[\"']?(?:\.|,|\s*We)",
    ],
    "address": [
        r"(?:address|located|location|office)\s*(?:is|at|:)?\s*(\d+\s+[A-Za-z0-9\s,\.]+(?:Street|St|Avenue|Ave|Boulevard|Blvd|Drive|Dr|Road|Rd|Lane|Ln|Way|Court|Ct|Suite|Ste)[A-Za-z0-9\s,\.]*\d{5}(?:-\d{4})?)",
        r"(\d+\s+[A-Za-z\s]+(?:Street|St|Avenue|Ave|Boulevard|Blvd|Drive|Dr|Road|Rd|Lane|Ln|Way|Court|Ct)[,\s]+[A-Za-z\s]+[,\s]+[A-Z]{2}\s+\d{5})",
        r"(?:address|located at|office at)\s*(?:is|:)?\s*(.+?(?:\d{5}))",
    ],
    "timezone": [
        r"(?:timezone|time zone|tz)\s*(?:is|:)?\s*(Eastern|Pacific|Central|Mountain|ET|PT|CT|MT|EST|PST|CST|MST|EDT|PDT|CDT|MDT)",
        r"(?:we(?:\'re| are) (?:in|on))\s+(Eastern|Pacific|Central|Mountain)\s*(?:time|timezone)?",
        r"(Eastern|Pacific|Central|Mountain)\s+(?:time|timezone|tz)",
        r"(?:all\s+)?(Eastern|Pacific|Central|Mountain)\s+time",
        # bare timezone after time: "6 PM Eastern" / "5:00 PM Pacific"
        r"\d{1,2}(?::\d{2})?\s*(?:am|pm|AM|PM)\s+(Eastern|Pacific|Central|Mountain)",
    ],
    "transfer_timeout": [
        r"(?:transfer|ring|hold)\s*(?:timeout|time out|for)?\s*(?:is|:)?\s*(\d+)\s*(?:seconds|sec|s|rings)",
        r"(?:after|wait)\s+(\d+)\s+(?:seconds|sec|rings)\s*(?:,|then|and)?\s*(?:if|when)?\s*(?:no\s+answer|transfer\s+fails)",
        r"(\d+)\s*(?:second|sec)\s*(?:timeout|transfer)",
    ],
}

# Keywords for service type detection
SERVICE_KEYWORDS = {
    "fire_protection": ["fire protection", "fire alarm", "fire suppression", "fire extinguisher", "fire system", "fire sprinkler"],
    "sprinkler": ["sprinkler", "sprinkler system", "sprinkler inspection", "sprinkler repair", "wet system", "dry system"],
    "alarm": ["alarm", "alarm system", "alarm monitoring", "burglar alarm", "security alarm", "fire alarm"],
    "electrical": ["electrical", "electrician", "wiring", "panel", "circuit", "generator", "lighting"],
    "hvac": ["hvac", "heating", "cooling", "air conditioning", "ac", "furnace", "heat pump", "ventilation"],
    "plumbing": ["plumbing", "plumber", "pipe", "drain", "water heater", "sewer"],
    "maintenance": ["maintenance", "facility maintenance", "building maintenance", "preventive maintenance"],
    "inspection": ["inspection", "code inspection", "fire inspection", "safety inspection", "annual inspection"],
}

# Emergency trigger keywords (multi-word first to avoid partial matches)
EMERGENCY_KEYWORDS = [
    "sprinkler leak", "fire alarm", "alarm going off", "alarm triggered",
    "water leak", "gas leak", "water damage", "carbon monoxide",
    "co alarm", "no heat", "no power", "power outage",
    "electrical fire", "burst pipe", "broken pipe",
    "building evacuation", "life safety",
    "fire", "flood", "smoke",
]

# Days of week patterns
DAYS_PATTERN = r"(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday|Mon|Tue|Wed|Thu|Fri|Sat|Sun)"
TIME_PATTERN = r"(\d{1,2}(?::\d{2})?\s*(?:am|pm|AM|PM|a\.m\.|p\.m\.))"

# ─── Core Extraction Functions ─────────────────────────────────────────────────

def extract_company_name(text: str) -> Optional[str]:
    """Extract company name from transcript using multi-pass approach."""
    # Pass 1: Look for "from/with CompanyName" in dialogue lines
    # These are the most reliable patterns in call transcripts
    pass1_patterns = [
        # "I'm Mark from Patriot Fire Protection. We're..."
        r"(?:I'm|I am)\s+\w+\s+(?:from|with)\s+([A-Z][A-Za-z0-9\s&\-\']+?)(?:\.\s|\.\s*$|,\s)",
        # "this is Mark from Patriot Fire Protection."
        r"(?:this is)\s+\w+\s+(?:from|with)\s+([A-Z][A-Za-z0-9\s&\-\']+?)(?:\.\s|\.\s*$|,\s)",
        # Multi-line: "from Patriot Fire Protection\n"
        r"(?:from|with)\s+([A-Z][A-Za-z0-9\s&\-\']+?)(?:\.\s|\.\s*$|\n|,\s)",
    ]
    
    for pattern in pass1_patterns:
        matches = re.findall(pattern, text, re.MULTILINE)
        for match in matches:
            name = match.strip().strip(".,;:\"'")
            # Must have at least 2 words and start with capital
            words = name.split()
            if len(words) >= 2 and words[0][0].isupper():
                # Filter out common false positives
                false_positives = {"the company", "our company", "your company", "this company",
                                   "a company", "the office", "our office", "the team"}
                if name.lower() not in false_positives:
                    logger.debug(f"Found company name (pass1): {name}")
                    return name

    # Pass 2: Look for "get/configure CompanyName" or "onboarding for CompanyName"
    pass2_patterns = [
        # "let's get Summit Mechanical Services fully configured"
        r"(?:let's\s+get|let us\s+get|getting)\s+([A-Z][A-Za-z0-9\s&\-\']+?)\s+(?:fully\s+)?(?:configured|set up|onboarded)",
        r"(?:onboarding\s+(?:for|session\s+for|call\s+(?:for|with)))\s+([A-Z][A-Za-z0-9\s&\-\']+?)(?:\.\s|\.\s*$|,\s|\n)",
        r"(?:configured\s+for|set\s+up\s+(?:\w+\s+)?for)\s+([A-Z][A-Za-z0-9\s&\-\']+?)(?:\.\s|\.\s*$|,\s|\n)",
    ]
    
    for pattern in pass2_patterns:
        matches = re.findall(pattern, text, re.MULTILINE)
        for match in matches:
            name = match.strip().strip(".,;:\"'")
            words = name.split()
            if len(words) >= 2 and words[0][0].isupper():
                logger.debug(f"Found company name (pass2): {name}")
                return name

    # Pass 3: "welcome to X" or "thank you for calling X"
    pass3_patterns = [
        r"(?:welcome to|thank you for calling)\s+([A-Z][A-Za-z0-9\s&\-\']+?)(?:\.\s|\.\s*$|,\s|\n)",
    ]
    
    for pattern in pass3_patterns:
        matches = re.findall(pattern, text, re.MULTILINE)
        for match in matches:
            name = match.strip().strip(".,;:\"'")
            words = name.split()
            if len(words) >= 2 and words[0][0].isupper():
                logger.debug(f"Found company name (pass3): {name}")
                return name

    return None


def extract_address(text: str) -> Optional[str]:
    """Extract office address from transcript."""
    for pattern in PATTERNS["address"]:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            addr = match.group(1).strip()
            logger.debug(f"Found address: {addr}")
            return addr
    return None


def extract_business_hours(text: str) -> dict:
    """
    Extract business hours from transcript.
    Returns structured dict with days, start, end, timezone.
    """
    hours = {
        "days": None,
        "start": None,
        "end": None,
        "timezone": None,
    }

    # Look for timezone
    for pattern in PATTERNS["timezone"]:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            tz = match.group(1).strip()
            hours["timezone"] = _normalize_timezone(tz)
            break

    # Look for business hours patterns
    hours_patterns = [
        # "Monday through Friday, 8am to 5pm"
        rf"({DAYS_PATTERN})\s*(?:through|to|thru|-)\s*({DAYS_PATTERN})[,\s]*{TIME_PATTERN}\s*(?:to|-|through|thru)\s*{TIME_PATTERN}",
        # "8am to 5pm, Monday-Friday"
        rf"{TIME_PATTERN}\s*(?:to|-|through|thru)\s*{TIME_PATTERN}[,\s]*({DAYS_PATTERN})\s*(?:through|to|thru|-)\s*({DAYS_PATTERN})",
        # "open from 8am to 5pm"
        rf"(?:open|hours|business hours|office hours)\s*(?:from|are|is|:)?\s*{TIME_PATTERN}\s*(?:to|-|through|thru)\s*{TIME_PATTERN}",
        # "8:00 AM - 5:00 PM"
        rf"(\d{1,2}(?::\d{2})?\s*(?:am|pm|AM|PM))\s*(?:to|-|through|thru|–)\s*(\d{1,2}(?::\d{2})?\s*(?:am|pm|AM|PM))",
    ]

    for pattern in hours_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            groups = match.groups()
            for g in groups:
                g_clean = g.strip().lower()
                if re.match(r"\d{1,2}(:\d{2})?\s*(am|pm|a\.m\.|p\.m\.)", g_clean, re.IGNORECASE):
                    if hours["start"] is None:
                        hours["start"] = _normalize_time(g)
                    elif hours["end"] is None:
                        hours["end"] = _normalize_time(g)
                elif re.match(DAYS_PATTERN, g, re.IGNORECASE):
                    if hours["days"] is None:
                        hours["days"] = g.strip()
                    else:
                        hours["days"] = f"{hours['days']} - {g.strip()}"
            break

    # Default days if we got times but no days
    if hours["start"] and not hours["days"]:
        hours["days"] = "Monday - Friday"

    logger.debug(f"Extracted business hours: {hours}")
    return hours


def extract_services(text: str) -> list:
    """Extract list of services supported by the company."""
    found_services = []
    text_lower = text.lower()

    for service_type, keywords in SERVICE_KEYWORDS.items():
        for kw in keywords:
            if kw in text_lower:
                if service_type not in found_services:
                    found_services.append(service_type)
                break

    logger.debug(f"Found services: {found_services}")
    return found_services


def extract_emergency_definitions(text: str) -> list:
    """Extract what constitutes an emergency for this company."""
    emergencies = []
    text_lower = text.lower()

    for kw in EMERGENCY_KEYWORDS:
        if kw in text_lower:
            if kw not in emergencies:
                emergencies.append(kw)

    # Also look for explicit emergency definitions
    emergency_patterns = [
        r"(?:emergency|emergencies)\s*(?:is|are|include|means?|defined as|:)\s*(.+?)(?:\.|$)",
        r"(?:consider|treat)\s+(.+?)\s+(?:as (?:an )?emergency|as urgent)",
        r"(?:if (?:there(?:\'s| is) )?(?:a )?)(.+?)(?:,?\s*that(?:\'s| is) (?:an )?emergency)",
    ]

    # Stopwords that should never be emergency definitions
    emergency_stopwords = {
        "that", "this", "they", "those", "these", "it", "them",
        "something", "anything", "everything", "someone", "anyone",
        "also", "just", "only", "very", "really", "here", "there",
        "urgent", "critical", "emergency", "emergencies", "hazardous", "danger",
    }

    for pattern in emergency_patterns:
        matches = re.findall(pattern, text, re.IGNORECASE | re.MULTILINE)
        for m in matches:
            cleaned = m.strip().strip(".,;")
            if (cleaned and len(cleaned) > 3
                    and cleaned.lower() not in emergency_stopwords
                    and cleaned not in emergencies):
                emergencies.append(cleaned)

    logger.debug(f"Found emergency definitions: {emergencies}")
    return emergencies


def extract_routing_rules(text: str, rule_type: str = "emergency") -> dict:
    """
    Extract call routing rules (who to call, order, fallback).
    rule_type: 'emergency' or 'non_emergency'
    """
    rules = {
        "primary_action": None,
        "contacts": [],
        "fallback": None,
        "notes": [],
    }

    if rule_type == "emergency":
        # Emergency routing patterns
        routing_patterns = [
            r"(?:emergency|emergencies)\s*(?:calls?|:)?\s*(?:should|must|need to|will)?\s*(?:be )?\s*(?:sent|routed|transferred|forwarded|go)\s*(?:to|directly to)\s*(.+?)(?:\.|$)",
            r"(?:for emergenc(?:y|ies))\s*,?\s*(?:call|contact|reach|transfer to|notify)\s+(.+?)(?:\.|$)",
            r"(?:phone tree|on-call|dispatch|manager)\s*(?:number|phone|:)\s*([\d\-\(\)\s\+]+)",
        ]
    else:
        # Non-emergency routing patterns - look for answers, not questions
        routing_patterns = [
            r"(?:Client|Customer|Owner|Manager):\s*(?:Those|They|Non.?emergency.+?)\s*(?:can |should |just )?(?:be )?(?:collected|taken|handled|routed)\s+(.+?)(?:\.|$)",
            r"(?:non-?emergency|regular|routine)\s*(?:calls?)?\s*(?:can|should|will)\s*(?:be )?\s*(?:collected|taken|handled)\s+(.+?)(?:\.|$)",
            r"(?:just |please )?(?:take|collect|get)\s+(?:a )?(?:message|their (?:name|info|information|details))(.+?)(?:\.|$)",
        ]

    for pattern in routing_patterns:
        matches = re.findall(pattern, text, re.IGNORECASE | re.MULTILINE)
        for m in matches:
            cleaned = m.strip().strip(".,;")
            if cleaned:
                if not rules["primary_action"]:
                    rules["primary_action"] = cleaned
                else:
                    rules["notes"].append(cleaned)

    # Extract phone numbers
    phone_pattern = r"(?:call|phone|number|dial|reach.*?at)\s*(?:is|:)?\s*((?:\+?1?\s*)?(?:\(?\d{3}\)?[\s\-\.]*\d{3}[\s\-\.]*\d{4}))"
    phones = re.findall(phone_pattern, text, re.IGNORECASE)
    rules["contacts"] = list(set(phones))

    # Extract fallback rules
    fallback_patterns = [
        r"(?:if\s+(?:no\s+answer|transfer\s+fails|can(?:\'t|not)\s+(?:reach|connect)|unavailable))\s*,?\s*(.+?)(?:\.|$)",
        r"(?:fallback|backup|otherwise|if\s+that\s+fails)\s*(?:is|:)?\s*(.+?)(?:\.|$)",
    ]

    for pattern in fallback_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            rules["fallback"] = match.group(1).strip().strip(".,;")
            break

    logger.debug(f"Extracted {rule_type} routing rules: {rules}")
    return rules


def extract_transfer_rules(text: str) -> dict:
    """Extract call transfer timeout, retries, and failure handling."""
    rules = {
        "timeout_seconds": None,
        "max_retries": None,
        "failure_action": None,
    }

    # Timeout
    for pattern in PATTERNS["transfer_timeout"]:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            rules["timeout_seconds"] = int(match.group(1))
            break

    # Default timeout if not specified
    if rules["timeout_seconds"] is None:
        rules["timeout_seconds"] = 30  # sensible default

    # Retries
    retry_pattern = r"(?:retry|retries|try)\s*(?:up to|:)?\s*(\d+)\s*(?:times?|attempts?)"
    retry_match = re.search(retry_pattern, text, re.IGNORECASE)
    if retry_match:
        rules["max_retries"] = int(retry_match.group(1))

    # Failure action
    failure_patterns = [
        r"(?:if (?:the )?transfer fails|if (?:no one|nobody) (?:answers?|picks up)|if.*(?:can\'t|cannot) (?:reach|connect|transfer))\s*,?\s*(.+?)(?:\.|$)",
        r"(?:when transfer fails|transfer failure)\s*(?::)?\s*(.+?)(?:\.|$)",
    ]
    for pattern in failure_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            rules["failure_action"] = match.group(1).strip().strip(".,;")
            break

    logger.debug(f"Extracted transfer rules: {rules}")
    return rules


def extract_integration_constraints(text: str) -> list:
    """Extract integration constraints (e.g., ServiceTrade rules)."""
    constraints = []

    constraint_patterns = [
        r"(?:never|don\'t|do not|must not|should not)\s+(.+?(?:ServiceTrade|service trade|CRM|system|software|platform|database|app).+?)(?:\.|$)",
        r"(?:ServiceTrade|service trade|CRM)\s*(?::)?\s*(.+?)(?:\.|$)",
        r"(?:never|don\'t|do not)\s+(create|make|send|delete|modify|update)\s+(.+?)(?:\.|$)",
    ]

    for pattern in constraint_patterns:
        matches = re.findall(pattern, text, re.IGNORECASE | re.MULTILINE)
        for m in matches:
            if isinstance(m, tuple):
                cleaned = " ".join(m).strip().strip(".,;")
            else:
                cleaned = m.strip().strip(".,;")
            if cleaned and cleaned not in constraints:
                constraints.append(cleaned)

    logger.debug(f"Extracted integration constraints: {constraints}")
    return constraints


def extract_after_hours_flow(text: str) -> str:
    """Extract after-hours call handling procedure as a structured summary."""
    flow_actions = []

    # Look for specific after-hours instructions in Client/Owner dialogue lines
    after_hours_action_patterns = [
        # "after hours, just take a message" / "After hours calls should be..."
        r"(?:after\s*hours?|outside\s*(?:business\s*)?hours?)\s*[,:]?\s*(?:just\s+)?(.+?)(?:\.\s|\.$|\n)",
        # "Just take a message with details"
        r"(?:Client|Customer|Owner|Manager):\s*(?:Just\s+)?(?:take|collect|get)\s+(.+?)(?:\.\s|\.$|\n)",
    ]

    for pattern in after_hours_action_patterns:
        matches = re.findall(pattern, text, re.IGNORECASE | re.MULTILINE)
        for m in matches:
            cleaned = m.strip().strip(".,;")
            # Filter: must be a real action, not a question or dialogue fragment
            if (cleaned and len(cleaned) > 5 and len(cleaned) < 200
                and not cleaned.startswith("Agent")
                and "?" not in cleaned):
                flow_actions.append(cleaned)

    if flow_actions:
        return "; ".join(flow_actions[:3])  # Take up to 3 most relevant

    # Fallback: build summary from known data
    return "Take caller information and follow up next business day"


def extract_office_hours_flow(text: str) -> str:
    """Extract office-hours call handling procedure as a structured summary."""
    flow_actions = []

    office_action_patterns = [
        # "During business hours, transfer to main office"
        r"(?:during\s*(?:business|office|regular)\s*hours?)\s*[,:]?\s*(.+?)(?:\.\s|\.$|\n)",
        # "try to transfer to our main office line"
        r"(?:try\s+to\s+)?(?:transfer|connect|route)\s+(?:to|them to)\s+(.+?)(?:\.\s|\.$|\n)",
    ]

    for pattern in office_action_patterns:
        matches = re.findall(pattern, text, re.IGNORECASE | re.MULTILINE)
        for m in matches:
            cleaned = m.strip().strip(".,;")
            if (cleaned and len(cleaned) > 5 and len(cleaned) < 200
                and not cleaned.startswith("Agent")
                and "?" not in cleaned):
                flow_actions.append(cleaned)

    if flow_actions:
        return "; ".join(flow_actions[:3])

    return "Transfer to office line; if no answer, take a message"

# ─── Helpers ───────────────────────────────────────────────────────────────────

def _normalize_timezone(tz: str) -> str:
    """Normalize timezone abbreviations."""
    tz_map = {
        "eastern": "US/Eastern", "et": "US/Eastern", "est": "US/Eastern", "edt": "US/Eastern",
        "central": "US/Central", "ct": "US/Central", "cst": "US/Central", "cdt": "US/Central",
        "mountain": "US/Mountain", "mt": "US/Mountain", "mst": "US/Mountain", "mdt": "US/Mountain",
        "pacific": "US/Pacific", "pt": "US/Pacific", "pst": "US/Pacific", "pdt": "US/Pacific",
    }
    return tz_map.get(tz.lower().strip(), tz)


def _normalize_time(time_str: str) -> str:
    """Normalize time strings to HH:MM AM/PM format."""
    time_str = time_str.strip()
    # Handle formats like "8am", "8 am", "8:00am", "8:00 AM"
    match = re.match(r"(\d{1,2})(?::(\d{2}))?\s*(am|pm|a\.m\.|p\.m\.)", time_str, re.IGNORECASE)
    if match:
        hour = match.group(1)
        minutes = match.group(2) or "00"
        period = match.group(3).upper().replace(".", "")
        return f"{hour}:{minutes} {period}"
    return time_str

# ─── Main Extraction Orchestrator ──────────────────────────────────────────────

def extract_from_transcript(text: str, call_type: str = "demo") -> dict:
    """
    Main extraction function. Processes a transcript and returns
    a structured account memo dictionary.

    Args:
        text: The transcript text content
        call_type: 'demo' or 'onboarding'

    Returns:
        Structured account memo dictionary
    """
    logger.info(f"Starting extraction from {call_type} transcript ({len(text)} chars)")

    company_name = extract_company_name(text)
    if not company_name:
        company_name = "Unknown Company"
        logger.warning("Could not extract company name, using placeholder")

    account_id = generate_account_id(company_name)
    business_hours = extract_business_hours(text)
    services = extract_services(text)
    emergencies = extract_emergency_definitions(text)
    emergency_routing = extract_routing_rules(text, "emergency")
    non_emergency_routing = extract_routing_rules(text, "non_emergency")
    transfer_rules = extract_transfer_rules(text)
    integration_constraints = extract_integration_constraints(text)
    after_hours_flow = extract_after_hours_flow(text)
    office_hours_flow = extract_office_hours_flow(text)
    address = extract_address(text)

    # Build questions_or_unknowns based on missing data
    questions = []
    if company_name == "Unknown Company":
        questions.append("Company name could not be determined from transcript")
    if not business_hours["start"]:
        questions.append("Business hours start time not specified")
    if not business_hours["end"]:
        questions.append("Business hours end time not specified")
    if not business_hours["timezone"]:
        questions.append("Timezone not specified")
    if not services:
        questions.append("Specific services offered not mentioned")
    if not emergencies:
        questions.append("Emergency definitions not clearly stated")
    if not emergency_routing["primary_action"]:
        questions.append("Emergency routing/escalation path not specified")
    if not after_hours_flow:
        questions.append("After-hours call handling procedure not described")
    if not address:
        questions.append("Office address not provided")
    if transfer_rules["timeout_seconds"] == 30:
        questions.append("Transfer timeout not explicitly stated (using 30s default)")

    memo = {
        "account_id": account_id,
        "company_name": company_name,
        "business_hours": business_hours,
        "office_address": address,
        "services_supported": services,
        "emergency_definition": emergencies,
        "emergency_routing_rules": emergency_routing,
        "non_emergency_routing_rules": non_emergency_routing,
        "call_transfer_rules": transfer_rules,
        "integration_constraints": integration_constraints,
        "after_hours_flow_summary": after_hours_flow,
        "office_hours_flow_summary": office_hours_flow,
        "questions_or_unknowns": questions,
        "notes": f"Extracted from {call_type} call transcript via rule-based parser."
    }

    logger.info(f"Extraction complete for '{company_name}' (ID: {account_id})")
    logger.info(f"  -> {len(services)} services, {len(emergencies)} emergency triggers, {len(questions)} unknowns")

    return memo
