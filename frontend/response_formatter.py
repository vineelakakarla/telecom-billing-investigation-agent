from decimal import Decimal
from html import escape

import streamlit as st


# ==================================================
# COMMON FORMATTING FUNCTIONS
# ==================================================

CURRENCY_SYMBOLS = {
    "USD": "$",
    "INR": "₹",
    "EUR": "€",
    "GBP": "£",
    "JPY": "¥"
}


def format_currency(amount, currency):

    if amount is None:
        return "Not available"

    value = Decimal(str(amount))

    currency = currency.upper()

    symbol = CURRENCY_SYMBOLS.get(
        currency,
        f"{currency} "
    )

    return f"{symbol}{value:,.2f}"


def render_text(content):

    if content:
        st.html(
            f"""
            <div style="
                white-space: pre-wrap;
                overflow-wrap: anywhere;
                line-height: 1.6;
                margin-bottom: 8px;
            ">{escape(str(content))}</div>
            """
        )


def render_heading(heading):

    st.html(
        f"""
        <h4 style="
            font-size: 18px;
            font-weight: 600;
            margin-top: 16px;
            margin-bottom: 8px;
        ">{escape(str(heading))}</h4>
        """
    )


def render_bullets(items):

    if not items:
        return

    list_items = "".join(
        f"<li>{escape(str(item))}</li>"
        for item in items
    )

    st.html(
        f"""
        <ul style="
            line-height: 1.6;
            padding-left: 24px;
            margin-bottom: 8px;
        ">{list_items}</ul>
        """
    )


def render_section(heading, content):

    if content:
        render_heading(heading)
        render_text(content)


# ==================================================
# GENERAL KNOWLEDGE
# ==================================================

def render_general_knowledge(data):

    render_heading(data["title"])

    render_text(data["answer"])

    for section in data.get("sections", []):

        render_heading(section["heading"])

        render_text(section.get("description"))

        render_bullets(section.get("points", []))


# ==================================================
# COMMON INVESTIGATION DETAILS
# ==================================================

def render_investigation_details(data):

    render_section(
        "Investigation Summary",
        data.get("investigation_summary")
    )

    render_section(
        "Root Cause",
        data.get("root_cause")
    )

    if data.get("evidence"):

        render_heading("Evidence")

        render_bullets(data["evidence"])


# ==================================================
# BILLING IMPACT
# ==================================================

def render_billing_impact(impact):

    if not impact:
        return

    render_heading("Billing Impact")

    currency = impact["currency"]

    if impact.get("total_bill") is not None:

        st.metric(
            "Total Bill",
            format_currency(
                impact["total_bill"],
                currency
            )
        )

    charges = impact.get("charges", [])

    if charges:

        rows = [
            {
                "Charge": charge["description"],
                "Amount": format_currency(
                    charge["amount"],
                    currency
                )
            }
            for charge in charges
        ]

        st.dataframe(
            rows,
            hide_index=True,
            width="stretch"
        )

    render_text(impact.get("explanation"))


# ==================================================
# BILL COMPARISON
# ==================================================

def render_bill_comparison(comparison):

    if not comparison:
        return

    render_heading("Bill Comparison")

    currency = comparison["currency"]

    current_bill = Decimal(
        str(comparison["current_bill"])
    )

    previous_bill = Decimal(
        str(comparison["previous_bill"])
    )

    difference = current_bill - previous_bill

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Previous Bill",
        format_currency(previous_bill, currency)
    )

    col2.metric(
        "Current Bill",
        format_currency(current_bill, currency)
    )

    col3.metric(
        "Difference",
        format_currency(difference, currency)
    )

    render_text(comparison.get("explanation"))


# ==================================================
# BILLING INVESTIGATION
# ==================================================

def render_billing_investigation(data):

    render_investigation_details(data)

    render_billing_impact(
        data.get("billing_impact")
    )

    render_bill_comparison(
        data.get("comparison")
    )

    render_section(
        "Next Action",
        data.get("next_action")
    )


# ==================================================
# CUSTOMER COMPLAINT INVESTIGATION
# ==================================================

def render_complaint_investigation(data):

    render_section(
        "Complaint Category",
        data.get("category")
    )

    render_investigation_details(data)

    render_heading("Previous Complaints")

    previous_complaints = data.get(
        "previous_complaints"
    )

    if previous_complaints is None:

        render_text(
            "Complaint history is unavailable or was not checked."
        )

    elif not previous_complaints:

        render_text("No previous complaints found.")

    else:

        st.dataframe(
            previous_complaints,
            hide_index=True,
            width="stretch"
        )

    render_heading("Outage Information")

    outage = data.get("outage_information")

    if not outage or outage.get("outage_detected") is None:

        render_text("Outage status is unknown.")

    elif outage["outage_detected"]:

        render_text("A relevant outage was identified.")

        render_text(outage.get("outage_id"))

        render_text(outage.get("description"))

        render_text(outage.get("estimated_resolution"))

    else:

        render_text("No relevant outage was identified.")

    if data.get("billing_investigation"):

        render_heading("Detailed Billing Investigation")

        render_billing_investigation(
            data["billing_investigation"]
        )

    render_section(
        "Recommended Action",
        data.get("recommended_action")
    )

    escalation = data.get("escalation")

    if escalation and escalation.get("required"):

        render_heading("Escalation Recommendation")

        render_text(escalation.get("reason"))

        render_section(
            "Recommended Team",
            escalation.get("recommended_team")
        )

        render_text("CSR approval is required.")

    render_section(
        "Suggested Customer Response",
        data.get("customer_response")
    )


# ==================================================
# CLARIFICATION
# ==================================================

def render_clarification(data):

    render_text(data["message"])

    render_bullets(
        data.get("required_information", [])
    )


# ==================================================
# ERROR
# ==================================================

def render_error(data):

    render_heading("Unable to Complete Request")

    render_text(data["message"])


# ==================================================
# MAIN RESPONSE RENDERER
# ==================================================

RESPONSE_RENDERERS = {
    "GENERAL_KNOWLEDGE": render_general_knowledge,
    "BILLING_INVESTIGATION": render_billing_investigation,
    "COMPLAINT_INVESTIGATION": render_complaint_investigation,
    "CLARIFICATION_REQUIRED": render_clarification,
    "ERROR": render_error
}


def render_response(response):

    if not isinstance(response, dict):

        render_text("Invalid response received.")

        return

    data = response.get("data")

    if not isinstance(data, dict):

        render_text("Response data is unavailable.")

        return

    response_type = data.get("response_type")

    renderer = RESPONSE_RENDERERS.get(response_type)

    if renderer is None:

        render_text("Unsupported response type.")

        return

    renderer(data)