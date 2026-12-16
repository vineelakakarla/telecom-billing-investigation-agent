from . import billing_data_tool as data

# One registry supplies both the model definitions and execution dispatch.
REGISTRY = {
    'get_customer_details': (data.get_customer_details, 'customer_id', 'Retrieve one customer profile.'),
    'get_customer_accounts': (data.get_customer_accounts, 'customer_id', 'Retrieve ALL accounts for a customer ID; no account ID required.'),
    'get_account_details': (data.get_account_details, 'account_id', 'Retrieve one account profile.'),
    'get_account_products': (data.get_account_products, 'account_id', 'Retrieve ALL products for an account.'),
    'get_product_details': (data.get_product_details, 'product_id', 'Retrieve one product profile.'),
    'get_account_bills': (data.get_account_bills, 'account_id', 'Retrieve ALL bill headers for an account, not just the latest.'),
    'get_customer_bills': (data.get_customer_bills, 'customer_id', 'Retrieve ALL bill headers across a customer’s accounts, not just the latest.'),
    'get_bill_details': (data.get_bill_details, 'bill_id', 'Retrieve one bill header.'),
    'get_bill_items': (data.get_bill_items, 'bill_id', 'Retrieve ALL charges for a bill.'),
    'get_events': (data.get_events, 'bill_item_id', 'Retrieve ALL usage events for a bill item.'),
    'get_billing_information': (data.get_billing_information, 'bill_id', 'Retrieve a bill with its items and events for detailed analysis.'),
    'get_product_billing_information': (data.get_product_billing_information, 'product_id', 'Retrieve product billing evidence.'),
    'get_customer_billing_information': (data.get_customer_billing_information, 'customer_id', 'Retrieve comprehensive customer billing evidence, including accounts, products, bills and events; prefer narrower tools for simple lists.'),
    'search_billing_knowledge': (data.search_billing_knowledge, 'query', 'Search billing knowledge and rules.')
}
LITELLM_TOOLS = [{'type': 'function', 'function': {'name': name, 'description': desc, 'parameters': {'type': 'object', 'properties': {arg: {'type': 'string'}}, 'required': [arg], 'additionalProperties': False}}} for name, (_, arg, desc) in REGISTRY.items()]

def execute_tool(name, arguments):
    if name not in REGISTRY:
        raise ValueError('Unknown tool')
    fn, arg, _ = REGISTRY[name]
    if set(arguments) != {arg} or not isinstance(arguments[arg], str) or not arguments[arg].strip():
        raise ValueError('Invalid tool arguments')
    return fn(**arguments)
