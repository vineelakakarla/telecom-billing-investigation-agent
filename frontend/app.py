import streamlit as st
import requests
import os

from uuid import uuid4
from response_formatter import render_response, render_text


# ---------------------------------------------------------
# Backend configuration
# ---------------------------------------------------------

BACKEND_URL = os.getenv(
    "BACKEND_URL",
    "http://127.0.0.1:8001"
).rstrip("/")

REQUEST_TIMEOUT = 180


# ---------------------------------------------------------
# Backend communication
# ---------------------------------------------------------

def create_error_response(message):

    return {
        "schema_version": "1.0",
        "request_id": str(uuid4()),
        "agent_type": "BILLING_AGENT",
        "complaint_context": None,
        "data": {
            "response_type": "ERROR",
            "message": message
        }
    }


def call_backend(user_input):

    try:

        response = requests.post(
            f"{BACKEND_URL}/chat",
            json={
                "message": user_input
            },
            timeout=REQUEST_TIMEOUT
        )

        response.raise_for_status()

        result = response.json()

        if (
            not isinstance(result, dict)
            or not isinstance(result.get("data"), dict)
            or not result["data"].get("response_type")
        ):

            return create_error_response(
                "An invalid response was received "
                "from the billing service."
            )

        return result

    except requests.exceptions.ConnectionError:

        return create_error_response(
            "Unable to connect to the billing service. "
            "Please ensure the backend is running."
        )

    except requests.exceptions.Timeout:

        return create_error_response(
            "The investigation is taking longer than expected. "
            "Please try again later."
        )

    except requests.exceptions.HTTPError:

        return create_error_response(
            "The billing service encountered an error. "
            "Please try again later."
        )

    except (requests.exceptions.RequestException, ValueError):

        return create_error_response(
            "Unable to process the billing service response."
        )


# ---------------------------------------------------------
# Message rendering
# ---------------------------------------------------------

def display_message(message):

    content = message["content"]

    if (
        message["role"] == "assistant"
        and isinstance(content, dict)
    ):

        render_response(content)

    else:

        render_text(content)


# ---------------------------------------------------------
# Application title
# ---------------------------------------------------------

st.title("Telecom Billing Agent")


# ---------------------------------------------------------
# Chat session management
# ---------------------------------------------------------

if "chats" not in st.session_state:

    st.session_state.chats = {
        "chat_1": {
            "title": "New Chat",
            "messages": []
        }
    }


if "active_chat_id" not in st.session_state:

    st.session_state.active_chat_id = "chat_1"


def create_new_chat():

    chat_id = str(uuid4())

    st.session_state.chats[chat_id] = {
        "title": "New Chat",
        "messages": []
    }

    st.session_state.active_chat_id = chat_id


# ---------------------------------------------------------
# Sidebar
# ---------------------------------------------------------

with st.sidebar:

    st.header("Chats")

    if st.button(
        "New Chat",
        width="stretch"
    ):

        create_new_chat()
        st.rerun()

    st.divider()

    for chat_id, chat in st.session_state.chats.items():

        if st.button(
            chat["title"],
            key=f"btn_{chat_id}",
            width="stretch"
        ):

            st.session_state.active_chat_id = chat_id
            st.rerun()


# ---------------------------------------------------------
# Active chat
# ---------------------------------------------------------

active_chat = st.session_state.chats[
    st.session_state.active_chat_id
]


# ---------------------------------------------------------
# Welcome message
# ---------------------------------------------------------

if not active_chat["messages"]:

    active_chat["messages"] = [
        {
            "role": "assistant",
            "content": (
                "Welcome! I am your automated billing assistant. "
                "Please specify your query."
            )
        }
    ]


# ---------------------------------------------------------
# Display conversation
# ---------------------------------------------------------

for message in active_chat["messages"]:

    with st.chat_message(message["role"]):

        display_message(message)


# ---------------------------------------------------------
# User input
# ---------------------------------------------------------

user_input = st.chat_input(
    "Please specify your query"
)


if user_input:

    # Create chat title
    if active_chat["title"] == "New Chat":

        active_chat["title"] = (
            user_input[:20] + "..."
            if len(user_input) > 20
            else user_input
        )

    # Store user message
    active_chat["messages"].append(
        {
            "role": "user",
            "content": user_input
        }
    )

    # Display user message
    with st.chat_message("user"):

        render_text(user_input)

    # Call backend and display assistant response
    with st.chat_message("assistant"):

        with st.spinner("Processing your billing query..."):

            assistant_response = call_backend(
                user_input
            )

        render_response(assistant_response)

    # Store structured assistant response
    active_chat["messages"].append(
        {
            "role": "assistant",
            "content": assistant_response
        }
    )

    st.rerun()