import streamlit as st
from datetime import datetime
from core.chains import setup_chains, ConversationMemory
from core.database import run_query, QueryValidationError, QueryExecutionError
from langchain_openai import ChatOpenAI
from config.settings import settings


def get_csv_download_button(dataframe, key_prefix: str = ""):
    """Generate a CSV download button for a dataframe."""
    if dataframe is None or dataframe.empty:
        return

    csv_data = dataframe.to_csv(index=False)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"query_results_{timestamp}.csv"

    st.download_button(
        label="Download CSV",
        data=csv_data,
        file_name=filename,
        mime="text/csv",
        key=f"{key_prefix}_download_{timestamp}"
    )


def initialize_session():
    if "llm" not in st.session_state:
        st.session_state.llm = ChatOpenAI(
            api_key=settings.OPENAI_API_KEY,
            model="gpt-4.1-nano"  # Fixed: was gpt-4.1-nano which doesn't exist
        )
    if "memory" not in st.session_state:
        st.session_state.memory = ConversationMemory(max_history=10)
    if "chains" not in st.session_state:
        st.session_state.chains = setup_chains(
            st.session_state.llm,
            st.session_state.memory
        )
    if "preview_mode" not in st.session_state:
        st.session_state.preview_mode = False
    if "pending_query" not in st.session_state:
        st.session_state.pending_query = None

def render_chat():
    st.set_page_config(
        page_title="Snowflake SQL Assistant",
        layout="wide"
    )
    
    if "messages" not in st.session_state:
        st.session_state.messages = []
    
    # Sidebar
    with st.sidebar:
        st.title("Snowflake SQL Assistant")
        st.markdown("""
        ### Natural Language to SQL
        Ask questions about your Snowflake data in plain English.
        """)

        st.divider()

        # Preview Mode Toggle
        st.subheader("Settings")
        st.session_state.preview_mode = st.toggle(
            "Query Preview Mode",
            value=st.session_state.preview_mode,
            help="When enabled, shows the SQL query for approval before executing"
        )

        st.divider()

        # Memory controls
        if st.button("Clear Conversation", help="Clear conversation history"):
            st.session_state.memory.clear()
            st.session_state.messages = []
            st.session_state.pending_query = None
            st.rerun()

        st.divider()

        # Show conversation stats
        st.caption(f"Conversation history: {len(st.session_state.memory.history)} exchanges")
    
    # Main chat area
    st.title("Chat with your Data")
    
    # Display chat history
    for idx, message in enumerate(st.session_state.messages):
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            if message.get("dataframe") is not None:
                st.dataframe(message["dataframe"])
                get_csv_download_button(message["dataframe"], key_prefix=f"history_{idx}")
            if message.get("query"):
                with st.expander("View SQL Query"):
                    st.code(message["query"], language="sql")
    
    # Handle pending query execution (from preview mode)
    if st.session_state.pending_query:
        pending = st.session_state.pending_query
        col1, col2 = st.columns(2)
        with col1:
            if st.button("Execute Query", type="primary"):
                execute_pending_query(pending)
        with col2:
            if st.button("Cancel"):
                st.session_state.pending_query = None
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": "Query cancelled."
                })
                st.rerun()

    # User input
    if prompt := st.chat_input("Ask about your data..."):
        st.session_state.messages.append({"role": "user", "content": prompt})

        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                process_user_input(prompt)


def process_user_input(prompt: str):
    """Process user input and generate response."""
    try:
        (intent_classifier, meta_handler, casual_handler,
         out_of_context_handler, full_chain, preview_chain, memory) = st.session_state.chains

        intent = intent_classifier.invoke({"question": prompt}).strip().lower()

        if intent == "data_query":
            handle_data_query(prompt, full_chain, preview_chain)
        elif intent == "meta":
            handle_simple_response(prompt, meta_handler)
        elif intent == "casual":
            handle_simple_response(prompt, casual_handler)
        else:
            handle_simple_response(prompt, out_of_context_handler)

    except QueryValidationError as e:
        show_error("Query Validation Error", str(e), "warning")
    except QueryExecutionError as e:
        show_error("Query Execution Error", str(e), "error")
    except Exception as e:
        show_error("Unexpected Error", str(e), "error")


def handle_data_query(prompt: str, full_chain, preview_chain):
    """Handle data query with optional preview mode."""
    if st.session_state.preview_mode:
        # Preview mode: generate SQL without executing
        preview_result = preview_chain.invoke({"question": prompt})

        if preview_result["query"]:
            if preview_result["is_valid"]:
                st.session_state.pending_query = {
                    "question": prompt,
                    "query": preview_result["query"]
                }
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": "Generated query for preview. Click 'Execute Query' to run it or 'Cancel' to discard.",
                    "query": preview_result["query"]
                })
                st.rerun()  # Refresh to show Execute/Cancel buttons
            else:
                st.error(f"Query validation failed: {preview_result['validation_error']}")
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": f"Generated query failed validation: {preview_result['validation_error']}"
                })
        else:
            st.error(f"Failed to generate query: {preview_result['validation_error']}")
            st.session_state.messages.append({
                "role": "assistant",
                "content": f"Failed to generate query: {preview_result['validation_error']}"
            })
    else:
        # Direct execution mode
        try:
            response = full_chain.invoke({"question": prompt})
            st.markdown(response["llm_response"])

            if response["dataframe"] is not None:
                st.dataframe(response["dataframe"])
                get_csv_download_button(response["dataframe"], key_prefix="direct")

            if response.get("query"):
                with st.expander("View SQL Query"):
                    st.code(response["query"], language="sql")

            # Update memory
            st.session_state.memory.add_exchange(
                prompt,
                response["llm_response"],
                response.get("query")
            )

            st.session_state.messages.append({
                "role": "assistant",
                "content": response["llm_response"],
                "dataframe": response.get("dataframe"),
                "query": response.get("query")
            })

        except QueryValidationError as e:
            show_error("Query Validation Error", str(e), "warning")
        except QueryExecutionError as e:
            show_error("Query Execution Error", str(e), "error")


def handle_simple_response(prompt: str, handler):
    """Handle simple responses (meta, casual, out of context)."""
    response = handler.invoke({"question": prompt}).get(
        'llm_response',
        "I don't have information about that."
    )
    st.markdown(response)

    # Update memory for context
    st.session_state.memory.add_exchange(prompt, response, None)

    st.session_state.messages.append({
        "role": "assistant",
        "content": response
    })


def execute_pending_query(pending: dict):
    """Execute a pending query from preview mode."""
    try:
        (_, _, _, _, full_chain, _, _) = st.session_state.chains

        with st.spinner("Executing query..."):
            response = full_chain.invoke({"question": pending["question"]})

            # Update memory
            st.session_state.memory.add_exchange(
                pending["question"],
                response["llm_response"],
                response.get("query")
            )

            st.session_state.messages.append({
                "role": "assistant",
                "content": response["llm_response"],
                "dataframe": response.get("dataframe"),
                "query": response.get("query")
            })

            st.session_state.pending_query = None
            st.rerun()

    except (QueryValidationError, QueryExecutionError) as e:
        st.error(f"Query failed: {str(e)}")
        st.session_state.pending_query = None
    except Exception as e:
        st.error(f"Unexpected error: {str(e)}")
        st.session_state.pending_query = None


def show_error(title: str, message: str, error_type: str = "error"):
    """Display error message and add to chat history."""
    full_message = f"**{title}**: {message}"

    if error_type == "warning":
        st.warning(full_message)
    else:
        st.error(full_message)

    # Provide helpful suggestions based on error type
    if "blocked keyword" in message.lower():
        st.info("Only SELECT queries are allowed for safety. Please rephrase your question to retrieve data rather than modify it.")
    elif "connection" in message.lower():
        st.info("There might be a connection issue. Try again in a few moments or check your Snowflake credentials.")
    elif "validation" in message.lower():
        st.info("The generated query had syntax issues. Try rephrasing your question.")

    st.session_state.messages.append({
        "role": "assistant",
        "content": f"Sorry, I encountered an error: {message}"
    })