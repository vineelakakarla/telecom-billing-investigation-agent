import json
import os
from uuid import uuid4
import requests
import streamlit as st
from dotenv import load_dotenv
from response_formatter import render_response, render_text


load_dotenv()

def config_value(name, default=''):
    value = os.getenv(name)
    if value is not None:
        return value
    try:
        return st.secrets.get(name, default)
    except (FileNotFoundError, KeyError):
        return default

BACKEND_URL = config_value('BACKEND_URL', 'http://127.0.0.1:8001').rstrip('/')
BILLING_API_KEY = config_value('BILLING_API_KEY')
REQUEST_TIMEOUT = 180

def create_error_response(message):
    return {'schema_version': '1.0', 'request_id': str(uuid4()), 'agent_type': 'BILLING_AGENT', 'complaint_context': None, 'data': {'response_type': 'ERROR', 'message': message}}

def build_history(messages):
    history = []
    for message in messages:
        content = message['content']
        if isinstance(content, dict):
            content = json.dumps(content.get('data', content), ensure_ascii=False)
        history.append({'role': message['role'], 'content': str(content)})
    return history[-20:]

def call_backend(user_input, history):
    try:
        response = requests.post(f'{BACKEND_URL}/chat', json={'message': user_input, 'history': history}, headers={'X-API-Key': BILLING_API_KEY} if BILLING_API_KEY else {}, timeout=REQUEST_TIMEOUT)
        response.raise_for_status()
        result = response.json()
        if not isinstance(result, dict) or not isinstance(result.get('data'), dict) or not result['data'].get('response_type'):
            return create_error_response('Invalid billing service response.')
        return result
    except requests.exceptions.ConnectionError:
        return create_error_response('Unable to connect to the billing service.')
    except requests.exceptions.Timeout:
        return create_error_response('The request timed out. Please try again.')
    except (requests.exceptions.RequestException, ValueError):
        return create_error_response('Unable to process the billing service response.')

st.set_page_config(page_title='Telecom Billing Agent', layout='wide')
st.html("""<style>
[data-testid="stMainBlockContainer"] {padding-top: 2rem; padding-bottom: 4rem; max-width: 1450px;}
[data-testid="stChatMessage"] [data-testid="stVerticalBlock"] {gap: .45rem;}
[data-testid="stChatMessage"] {padding: .65rem;}
</style>""")
st.title('Telecom Billing Agent')
if 'chats' not in st.session_state:
    st.session_state.chats = {'chat_1': {'title': 'New Chat', 'messages': []}}
if 'active_chat_id' not in st.session_state:
    st.session_state.active_chat_id = 'chat_1'
with st.sidebar:
    st.header('Chats')
    if st.button('New Chat', width='stretch'):
        chat_id = str(uuid4())
        st.session_state.chats[chat_id] = {'title': 'New Chat', 'messages': []}
        st.session_state.active_chat_id = chat_id
        st.rerun()
    for chat_id, chat in st.session_state.chats.items():
        if st.button(chat['title'], key=f'btn_{chat_id}', width='stretch'):
            st.session_state.active_chat_id = chat_id
            st.rerun()
active_chat = st.session_state.chats[st.session_state.active_chat_id]
if not active_chat['messages']:
    with st.chat_message('assistant'):
        render_text('Welcome! I am your automated billing assistant. Please specify your query.')
for message in active_chat['messages']:
    with st.chat_message(message['role']):
        if isinstance(message['content'], dict):
            render_response(message['content'])
        else:
            render_text(message['content'])
if user_input := st.chat_input('Please specify your query'):
    history = build_history(active_chat['messages'])
    if active_chat['title'] == 'New Chat':
        active_chat['title'] = user_input[:20] + ('...' if len(user_input) > 20 else '')
    active_chat['messages'].append({'role': 'user', 'content': user_input})
    with st.chat_message('user'):
        render_text(user_input)
    with st.chat_message('assistant'):
        with st.spinner('Processing your billing query...'):
            result = call_backend(user_input, history)
        render_response(result)
    active_chat['messages'].append({'role': 'assistant', 'content': result})
    st.rerun()
