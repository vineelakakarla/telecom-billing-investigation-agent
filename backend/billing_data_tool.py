import json
import os
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv(Path(__file__).resolve().parent.parent / '.env')
DATA_DIR = Path(__file__).resolve().parent.parent / 'data'

def load_json(filename):
    with (DATA_DIR / filename).open(encoding='utf-8') as f:
        return json.load(f)

def find_record(records, field, value):
    return next((r for r in records if r.get(field) == value), None)

def matching(filename, field, value):
    return [r for r in load_json(filename) if r.get(field) == value]

def get_customer_details(customer_id):
    return find_record(load_json('customers.json'), 'customerId', customer_id)

def get_account_details(account_id):
    return find_record(load_json('accounts.json'), 'accountId', account_id)

def get_product_details(product_id):
    return find_record(load_json('products.json'), 'productId', product_id)

def get_bill_details(bill_id):
    return find_record(load_json('bills.json'), 'billId', bill_id)

def get_customer_accounts(customer_id):
    return matching('accounts.json', 'customerId', customer_id)

def get_account_products(account_id):
    return matching('products.json', 'accountId', account_id)

def get_account_bills(account_id):
    return matching('bills.json', 'accountId', account_id)

def get_customer_bills(customer_id):
    return matching('bills.json', 'customerId', customer_id)

def get_bill_items(bill_id):
    return matching('bill_items.json', 'billId', bill_id)

def get_events(bill_item_id):
    return matching('events.json', 'billItemId', bill_item_id)

def get_billing_information(bill_id):
    bill = get_bill_details(bill_id)
    if bill is None:
        return {'error': f'Bill {bill_id} not found'}
    return {'bill': bill, 'bill_items_with_events': [
        {'billItem': item, 'events': get_events(item['billItemId'])}
        for item in get_bill_items(bill_id)]}

def get_product_billing_information(product_id):
    product = get_product_details(product_id)
    if product is None:
        return {'error': f'Product {product_id} not found'}
    ids = {r['billId'] for r in matching('bill_items.json', 'productId', product_id)}
    ids.update(r['billId'] for r in matching('bills.json', 'productId', product_id))
    return {'product': product, 'bills': [get_billing_information(i) for i in sorted(ids)]}

def get_customer_billing_information(customer_id):
    customer = get_customer_details(customer_id)
    if customer is None:
        return {'error': f'Customer {customer_id} not found'}
    return {'customer': customer, 'accounts': [
        {'account': a, 'products': [{'product': p, 'bills': [get_billing_information(b['billId']) for b in get_account_bills(a['accountId']) if b.get('productId') == p['productId']]} for p in get_account_products(a['accountId'])],
         'bills': [get_billing_information(b['billId']) for b in get_account_bills(a['accountId'])]}
        for a in get_customer_accounts(customer_id)]}

def search_billing_knowledge(query):
    client = OpenAI(api_key=os.environ['OPENAI_API_KEY'])
    response = client.vector_stores.search(vector_store_id=os.environ['VECTOR_STORE_ID'], query=query)
    return {'files': [r.filename for r in response.data], 'results': [item.text for r in response.data for item in r.content if hasattr(item, 'text')]}
