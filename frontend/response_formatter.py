from decimal import Decimal
from html import escape
import streamlit as st

CURRENCY_SYMBOLS = {'USD':'$', 'INR':'₹', 'EUR':'€', 'GBP':'£', 'JPY':'¥'}
def format_currency(amount, currency):
    if amount is None:
        return 'Not available'
    return f'{CURRENCY_SYMBOLS.get(currency, currency + " ")}{Decimal(str(amount)):,.2f}'

def cell(value):
    return escape('—' if value is None else str(value))


def render_text(content):
    if content is not None and content != '':
        st.html(f'<div style="white-space:pre-wrap;overflow-wrap:anywhere;line-height:1.4;font-size:.9rem">{cell(content)}</div>')


def render_heading(heading):
    st.html(f'<div style="font-size:1rem;font-weight:650;margin:2px 0">{cell(heading)}</div>')


def render_section(heading, content):
    if content:
        st.html(f'<div style="font-size:.9rem;line-height:1.4"><strong>{cell(heading)}</strong><div style="white-space:pre-wrap">{cell(content)}</div></div>')


def render_bullets(items):
    if items:
        st.html('<ul style="margin:0;padding-left:1.2rem;font-size:.9rem">' + ''.join(f'<li>{cell(x)}</li>' for x in items) + '</ul>')


def normalized(label):
    return ''.join(c for c in str(label).lower() if c.isalnum())


SHORT_LABELS = {'basesubscriptioncharge':'Base charge','billingperiod':'Period','billingcycle':'Cycle','accounttype':'Type','monthlycharge':'Monthly charge','usagecharge':'Usage','roamingcharge':'Roaming','taxamount':'Tax','totalamount':'Total'}
MONEY_FIELDS = {'basesubscriptioncharge','basecharge','subscriptioncharge','monthlycharge','usagecharge','roamingcharge','taxamount','totalamount','amount','charge','total','tax','usage','roaming'}


def display_value(label, value, currency=None):
    if value is None:
        return '—'
    key = normalized(label)
    if key in MONEY_FIELDS and currency:
        try:
            return format_currency(value, str(currency))
        except (ValueError, ArithmeticError):
            pass
    if isinstance(value, bool):
        return 'Yes' if value else 'No'
    return str(value)


def table_html(columns, records):
    if not records:
        return ''
    keys = [normalized(c) for c in columns]
    currency_idx = keys.index('currency') if 'currency' in keys else None
    def is_numeric(i):
        if keys[i] in MONEY_FIELDS:
            return True
        values = [r[i] for r in records if r[i] is not None]
        return bool(values) and all(isinstance(v, (int, float, Decimal)) and not isinstance(v, bool) for v in values) and not keys[i].endswith(('id', 'code', 'number'))
    alignments = ['right' if is_numeric(i) else 'left' for i in range(len(columns))]
    header = ''.join(f'<th scope="col" style="position:sticky;top:0;z-index:1;background:var(--secondary-background-color,#f2f3f5);padding:12px 18px;text-align:{align};white-space:nowrap;border-bottom:1px solid rgba(128,128,128,.45);min-width:110px">{cell(c)}</th>' for c,align in zip(columns,alignments))
    rows = []
    for row in records:
        currency = row[currency_idx] if currency_idx is not None else None
        cells = []
        for c,v,align in zip(columns,row,alignments):
            cells.append(f'<td style="padding:11px 18px;text-align:{align};white-space:nowrap;border-bottom:1px solid rgba(128,128,128,.22);font-variant-numeric:tabular-nums">{cell(display_value(c,v,currency))}</td>')
        rows.append('<tr>'+''.join(cells)+'</tr>')
    return '<div tabindex="0" role="region" aria-label="Scrollable records table" style="overflow:auto;max-height:420px;max-width:100%;border:1px solid rgba(128,128,128,.35);border-radius:6px"><table style="width:100%;min-width:max-content;border-collapse:separate;border-spacing:0;font-size:.95rem;line-height:1.5"><thead><tr>'+header+'</tr></thead><tbody>'+''.join(rows)+'</tbody></table></div>'


def render_table(columns, records):
    if records:
        st.html(table_html(columns, records))


def attributes_html(attributes):
    currency = next((a['value'] for a in attributes if normalized(a['label']) == 'currency'), None)
    return '<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(180px,100%),1fr));gap:8px 16px;padding:8px 0">'+''.join(f'<div style="min-width:0;overflow-wrap:anywhere"><div style="font-size:.75rem;opacity:.75">{cell(a["label"])}</div><div style="font-size:.9rem;font-weight:500">{cell(display_value(a["label"],a["value"],currency))}</div></div>' for a in attributes)+'</div>'


def render_entity_details(data):
    render_heading(data['title'])
    render_text(data.get('summary'))
    for group in data.get('groups', []):
        attrs = group.get('attributes', [])
        columns = group.get('columns', [])
        records = group.get('records', [])
        render_heading(group['title'])
        if attrs:
            st.html(attributes_html(attrs))
        if not records:
            if not attrs:
                render_text('No records included in this group.')
            continue
        render_table(columns, records)


def render_general_knowledge(data):
    render_section(data['title'], data['answer'])
    for section in data.get('sections', []):
        render_heading(section['heading'])
        render_text(section.get('description'))
        render_bullets(section.get('points', []))

def render_investigation_details(data):
    render_section('Investigation Summary', data.get('investigation_summary'))
    render_section('Root Cause', data.get('root_cause'))
    if data.get('evidence'):
        with st.expander('Investigation evidence'):
            render_bullets(data['evidence'])

def render_billing_investigation(data):
    render_investigation_details(data)
    if impact := data.get('billing_impact'):
        render_heading('Billing Impact')
        currency = impact['currency']
        render_text('Total Bill: ' + format_currency(impact.get('total_bill'), currency))
        render_table(['Charge','Amount'], [[c['description'],format_currency(c['amount'],currency)] for c in impact.get('charges',[])])
        render_text(impact.get('explanation'))
    if comparison := data.get('comparison'):
        render_heading('Bill Comparison')
        current = Decimal(str(comparison['current_bill']))
        previous = Decimal(str(comparison['previous_bill']))
        currency = comparison['currency']
        for col, label, value in zip(st.columns(3), ['Previous Bill','Current Bill','Difference'], [previous,current,current-previous]):
            with col:
                render_text(label)
                render_heading(format_currency(value,currency))
        render_text(comparison.get('explanation'))
    render_section('Next Action',data.get('next_action'))

def render_complaint_investigation(data):
    render_section('Complaint Category',data.get('category'))
    render_investigation_details(data)
    render_heading('Previous Complaints')
    complaints = data.get('previous_complaints')
    if complaints is None:
        render_text('Complaint history unavailable or not checked.')
    elif not complaints:
        render_text('No previous complaints found.')
    else:
        columns = ['complaint_id','category','status','summary']
        render_table(columns, [[r.get(c) for c in columns] for r in complaints])
    render_heading('Outage Information')
    outage = data.get('outage_information') or {}
    status = outage.get('outage_detected')
    render_text('Outage status unknown.' if status is None else 'Relevant outage identified.' if status else 'No relevant outage identified.')
    for key in ['outage_id','description','estimated_resolution']:
        render_text(outage.get(key))
    if data.get('billing_investigation'):
        render_billing_investigation(data['billing_investigation'])
    render_section('Recommended Action',data.get('recommended_action'))
    if (escalation := data.get('escalation')) and escalation.get('required'):
        render_section('Escalation Recommendation',escalation.get('reason'))
        render_section('Recommended Team',escalation.get('recommended_team'))
        render_text('CSR approval is required.')
    render_section('Suggested Customer Response',data.get('customer_response'))

def render_clarification(data):
    render_text(data['message'])
    render_bullets(data.get('required_information',[]))

def render_error(data):
    render_section('Unable to Complete Request',data['message'])

RESPONSE_RENDERERS = {'GENERAL_KNOWLEDGE':render_general_knowledge,'ENTITY_DETAILS':render_entity_details,'BILLING_INVESTIGATION':render_billing_investigation,'COMPLAINT_INVESTIGATION':render_complaint_investigation,'CLARIFICATION_REQUIRED':render_clarification,'ERROR':render_error}
def render_response(response):
    data = response.get('data') if isinstance(response,dict) else None
    if not isinstance(data,dict):
        render_text('Invalid response received.')
        return
    renderer = RESPONSE_RENDERERS.get(data.get('response_type'))
    if renderer:
        renderer(data)
    else:
        render_text('Unsupported response type.')
