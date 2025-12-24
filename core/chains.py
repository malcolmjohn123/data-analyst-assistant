from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import (
    RunnablePassthrough,
    RunnableParallel,
    RunnableLambda,
)
from operator import itemgetter
from typing import Dict, Any, Optional, Tuple
from .database import get_schema, run_query, validate_query, QueryValidationError, QueryExecutionError, get_snowflake_db
from .embeddings import get_field_descriptions


class ConversationMemory:
    """Manages conversation history for context-aware responses."""

    def __init__(self, max_history: int = 10):
        self.max_history = max_history
        self.history = []

    def add_exchange(self, user_message: str, assistant_response: str, query: Optional[str] = None):
        """Add a user-assistant exchange to history."""
        self.history.append({
            "user": user_message,
            "assistant": assistant_response,
            "query": query
        })
        # Keep only recent history
        if len(self.history) > self.max_history:
            self.history = self.history[-self.max_history:]

    def get_formatted_history(self) -> str:
        """Get formatted conversation history for prompt context."""
        if not self.history:
            return "No previous conversation."

        formatted = []
        for i, exchange in enumerate(self.history[-5:], 1):  # Last 5 exchanges
            formatted.append(f"User: {exchange['user']}")
            formatted.append(f"Assistant: {exchange['assistant'][:200]}...")  # Truncate long responses
            if exchange.get('query'):
                formatted.append(f"(Query used: {exchange['query'][:100]}...)")
        return "\n".join(formatted)

    def get_recent_queries(self) -> list:
        """Get recent SQL queries for context."""
        return [ex['query'] for ex in self.history if ex.get('query')][-3:]

    def clear(self):
        """Clear conversation history."""
        self.history = []


def setup_chains(llm, memory: Optional[ConversationMemory] = None):

    system_prompt = """You are a friendly data analyst assistant.
    - If the user asks about your role or capabilities → classify as 'meta'.
    - If the user greets you or makes casual conversation → classify as 'casual'.
    - If the user asks about data or analysis → classify as 'data_query'.
    - If the user asks about unrelated general knowledge → classify as 'out_of_context'.
    """

    intent_classifier_prompt = ChatPromptTemplate.from_messages([
        ("system", system_prompt),
        ("human", "User message: {question}\n\Respond with only one word: meta, casual, data_query, or out_of_context")
    ])

    intent_classifier = (
        RunnablePassthrough.assign(question=lambda x: x["question"])
        | intent_classifier_prompt
        | llm
        | StrOutputParser()
    )

    def get_database_info(_) -> Dict[str, Any]:
        """Fetch and return information about available database tables."""
        try:
            db = get_snowflake_db()
            tables = db.get_usable_table_names()

            if not tables:
                return {
                    "llm_response": (
                        "I am your data analyst assistant. "
                        "I can help you explore your data, run SQL queries, "
                        "and explain insights from your database.\n\n"
                        "However, I couldn't find any tables in the current database. "
                        "Please check your Snowflake connection settings."
                    ),
                    "dataframe": None
                }

            # Build a detailed response with table information
            response_parts = [
                "I am your data analyst assistant. I have access to the following data:\n",
                f"**Database:** Connected to Snowflake\n",
                f"**Available Tables ({len(tables)}):**\n"
            ]

            # Get schema info for each table
            table_details = []
            for table in tables:
                try:
                    table_info = db.get_table_info([table])
                    # Extract column count from schema
                    columns = table_info.count('\n') - 2  # Rough estimate
                    table_details.append(f"- **{table}**")
                except:
                    table_details.append(f"- **{table}**")

            response_parts.extend(table_details)
            response_parts.append("\n\n**What I can help you with:**")
            response_parts.append("- Query and analyze data from these tables")
            response_parts.append("- Generate SQL queries from natural language")
            response_parts.append("- Explain query results and insights")
            response_parts.append("- Export results to CSV")
            response_parts.append("\nTry asking something like: *'Show me the first 10 rows from [table_name]'*")

            return {
                "llm_response": "\n".join(response_parts),
                "dataframe": None
            }
        except Exception as e:
            return {
                "llm_response": (
                    "I am your data analyst assistant. "
                    "I can help you explore your data, run SQL queries, "
                    "and explain insights from your database.\n\n"
                    f"Note: Could not fetch table information: {str(e)}"
                ),
                "dataframe": None
            }

    meta_handler = RunnableLambda(get_database_info)

    casual_handler = RunnableLambda(
    lambda _: {
        "llm_response": "Hello! 👋 I’m here to help you with data analysis. What would you like to explore?",
        "dataframe": None
    }
    )


    out_of_context_handler = RunnableLambda(
        lambda _: {
            "llm_response": (
                "That question is outside my scope. "
                "I can only help you with data analysis tasks."
            ),
            "dataframe": None
        }
    )
    
    generate_sql_prompt = ChatPromptTemplate.from_template("""
    Based on the table schema and field descriptions, generate a Snowflake SQL query that:
    1. Answers the user's question
    2. Explicitly casts all non-string results to STRING
    3. Returns ONLY the SQL query without explanations

    Important Rules:
    - Use ::STRING casting for all numeric/temporal results
    - Maintain original string fields without casting
    - Include all necessary WHERE clauses
    - Use proper JOIN syntax when needed
    - If the user references previous queries or results, use the conversation history for context

    Example Outputs:
    1. For question "Show sales amount by ship date":
        SELECT
            shipment_date,
            SUM(CAST(shipped_qty AS DECIMAL) * CAST(unit_selling_price AS DECIMAL))::STRING AS total_sales_amount
        FROM orders
        GROUP BY shipment_date
        ORDER BY shipment_date;

    2. For question "Show sample for orders":
    SELECT * from orders limit 10;

    Current Schema:
    {schema}

    Relevant Field Descriptions:
    {field_descriptions}

    Previous Conversation Context:
    {conversation_history}

    User Question: {question}
    SQL Query:
    """)

    def get_conversation_history(x):
        """Get conversation history from memory if available."""
        if memory:
            return memory.get_formatted_history()
        return "No previous conversation."

    sql_chain = (
        RunnablePassthrough.assign(
            schema=get_schema,
            field_descriptions=lambda x: get_field_descriptions(x["question"], get_schema(x)),
            conversation_history=get_conversation_history
        )
        | generate_sql_prompt
        | llm.bind(stop=["\nSQL Query:"])
        | StrOutputParser()
    )

    # Preview chain - generates SQL without executing
    def generate_sql_preview(inputs: Dict[str, Any]) -> Dict[str, Any]:
        """Generate SQL query without executing it."""
        try:
            query = sql_chain.invoke(inputs)
            # Clean up the query
            query = query.strip()
            if query.startswith("```sql"):
                query = query[6:]
            if query.startswith("```"):
                query = query[3:]
            if query.endswith("```"):
                query = query[:-3]
            query = query.strip()

            # Validate the query
            is_valid, error_message = validate_query(query)

            return {
                "query": query,
                "is_valid": is_valid,
                "validation_error": error_message,
                "schema": get_schema(inputs),
                "question": inputs["question"]
            }
        except Exception as e:
            return {
                "query": None,
                "is_valid": False,
                "validation_error": str(e),
                "schema": None,
                "question": inputs["question"]
            }

    preview_chain = RunnableLambda(generate_sql_preview)

    final_response_prompt = ChatPromptTemplate.from_template("""
    Given this database schema:
    {schema}

    The user asked: {question}

    We executed this SQL query:
    {query}

    Which returned these results:
    {raw_response}

    - Always respond in English, regardless of the language in the data.
    - Please provide a clear, natural language answer to the user's question based on these results. If the results are numeric, include the number in your response. But do not include the results in your response.
    - Provide the sql query from the query if any you have used to get the results like below.

    SQL Query Executed: {query}
    """)

    def truncate_response(response, max_chars=10000):
        """Truncate response to avoid context length issues."""
        if isinstance(response, str) and len(response) > max_chars:
            return response[:max_chars] + f"\n... [truncated, showing first {max_chars} chars of {len(response)} total]"
        return response

    data_prep_chain = (
        RunnablePassthrough.assign(query=sql_chain)
        .assign(
            schema=get_schema,
            response=lambda vars: run_query(vars["query"])
        )
        .assign(
            raw_response=lambda vars: truncate_response(vars["response"][0] if isinstance(vars["response"], tuple) else vars["response"]),
            dataframe=lambda vars: vars["response"][1] if isinstance(vars["response"], tuple) else None,
            query=lambda vars: vars["response"][2] if isinstance(vars["response"], tuple) else None
        )
    )

    # Main chain that returns both the LLM response and the dataframe
    full_chain = (
        data_prep_chain
        | RunnableParallel(
            llm_response=final_response_prompt | llm | StrOutputParser(),
            dataframe=itemgetter("dataframe")
        )
    )

    return intent_classifier, meta_handler, casual_handler, out_of_context_handler, full_chain, preview_chain, memory
