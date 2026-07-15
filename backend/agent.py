import os
import sqlite3
import json
import traceback
from typing import Dict, Any, List

# Database helper functions
def get_db_path():
    return os.path.join(os.path.dirname(__file__), "data.db")

def get_schema() -> str:
    """Returns the schema description of the SQLite database."""
    conn = sqlite3.connect(get_db_path())
    cursor = conn.cursor()
    
    # Get list of tables
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = [row[0] for row in cursor.fetchall() if not row[0].startswith("sqlite_")]
    
    schema_info = []
    for table in tables:
        cursor.execute(f"PRAGMA table_info({table});")
        columns = cursor.fetchall()
        col_desc = [f"{col[1]} ({col[2]})" for col in columns]
        schema_info.append(f"Table '{table}' columns: {', '.join(col_desc)}")
        
    conn.close()
    return "\n".join(schema_info)

def execute_query(sql_query: str) -> List[Dict[str, Any]]:
    """Executes a SQL query against the SQLite database and returns the result as a list of dicts."""
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    try:
        cursor.execute(sql_query)
        rows = cursor.fetchall()
        result = [dict(row) for row in rows]
        return result
    except Exception as e:
        return [{"error": str(e)}]
    finally:
        conn.close()

# Mock Agent engine when API keys are not provided
def resolve_query_mock(query: str) -> Dict[str, Any]:
    query_lower = query.lower()
    
    if "revenue" in query_lower or "quarterly" in query_lower:
        sql = "SELECT quarter, SUM(revenue_amount) as total_revenue, SUM(cost_amount) as total_cost, SUM(new_users) as total_new_users FROM revenue GROUP BY quarter ORDER BY year, quarter;"
        data = execute_query(sql)
        
        # Build explanation
        explanation = "Based on the database records, our quarterly performance shows strong growth. Total revenue rose from $145,000 in Q1 to $321,000 in Q4. While costs increased to support scaling, they grew at a slower rate than revenue, leading to improved profit margins. New user acquisitions also spiked in Q4, reaching 1,770 new signups."
        
        return {
            "thought": "The user is asking about quarterly revenue growth. I will query the 'revenue' table, group by quarter, and aggregate revenue, cost, and new user counts.",
            "sql": sql,
            "explanation": explanation,
            "visualization": {
                "type": "bar",
                "indexKey": "quarter",
                "keys": ["total_revenue", "total_cost"],
                "data": data
            }
        }
        
    elif "funnel" in query_lower or "onboarding" in query_lower or "flowchart" in query_lower:
        sql = "SELECT step_name, users_completed, description FROM onboarding_steps ORDER BY step_order;"
        data = execute_query(sql)
        
        # Generate Mermaid syntax
        mermaid_lines = ["graph TD"]
        for i in range(len(data) - 1):
            curr_step = data[i]["step_name"]
            next_step = data[i+1]["step_name"]
            curr_count = data[i]["users_completed"]
            next_count = data[i+1]["users_completed"]
            dropoff = curr_count - next_count
            pct_drop = round((dropoff / curr_count) * 100, 1) if curr_count > 0 else 0
            
            # Format Node names cleanly
            curr_node = f"step_{i+1}[\"{curr_step}<br/>({curr_count} users)\"]"
            next_node = f"step_{i+2}[\"{next_step}<br/>({next_count} users)\"]"
            
            mermaid_lines.append(f"  {curr_node} -->|Dropoff: {dropoff} ({pct_drop}%)| {next_node}")
            
        mermaid_code = "\n".join(mermaid_lines)
        
        explanation = "The user onboarding funnel shows typical drop-off rates across stages. The largest relative drop-off happens between **Email Verification** (850 users) and **Profile Customization** (620 users), representing a drop of ~27%. The final upgrade stage has a conversion rate of 12% from the starting signups."
        
        return {
            "thought": "The user is asking to map out the onboarding funnel. I will query the 'onboarding_steps' table and dynamically build a flowchart showing the steps, user volumes, and dropoffs.",
            "sql": sql,
            "explanation": explanation,
            "visualization": {
                "type": "funnel_flowchart",
                "mermaid_code": mermaid_code,
                "data": data
            }
        }
        
    elif "plan" in query_lower or "user distribution" in query_lower or "subscription" in query_lower:
        sql = "SELECT plan, COUNT(*) as count FROM users GROUP BY plan;"
        data = execute_query(sql)
        
        explanation = "Here is the current breakdown of our users by subscription plans. We have a solid base of Free plan users, with Premium and Enterprise representing a healthy segment of high-value clients."
        
        return {
            "thought": "The user is asking about plans or subscription levels. I will count users grouped by plan and return a pie chart representing the division.",
            "sql": sql,
            "explanation": explanation,
            "visualization": {
                "type": "pie",
                "indexKey": "plan",
                "keys": ["count"],
                "data": data
            }
        }
    
    elif "user" in query_lower:
        sql = "SELECT id, username, email, status, plan, created_at FROM users LIMIT 10;"
        data = execute_query(sql)
        
        explanation = "Here are the top users registered in our database, along with their subscription plans, creation dates, and account status."
        
        return {
            "thought": "The user asked a generic query about users. I will retrieve the list of users from the 'users' table.",
            "sql": sql,
            "explanation": explanation,
            "visualization": {
                "type": "table",
                "data": data
            }
        }

    else:
        schema = get_schema()
        return {
            "thought": "I did not find a direct keyword match for the mock agent. I will explain the available schema and guide the user on what queries are supported.",
            "sql": "-- Schema Inspection Run --",
            "explanation": f"Hello! In **Mock Mode** (no LLM API key configured), I can answer queries about quarterly revenue, onboarding funnels, and user lists.\n\nHere is the schema of the database I can query when fully configured:\n\n```\n{schema}\n```\n\n*Try asking: 'Show quarterly revenue growth' or 'Map out the user onboarding funnel'.*",
            "visualization": {
                "type": "none"
            }
        }

# Real LLM Agent Execution using Gemini/OpenAI
def run_agent_llm(query: str, provider: str, api_key: str) -> Dict[str, Any]:
    # Let's inspect schema first
    schema = get_schema()
    
    prompt = f"""
You are a senior data analyst agent with access to an SQLite database.
Your database schema:
{schema}

User query: "{query}"

You must output a single JSON object containing exactly these fields:
1. "thought": Your reasoning about how to answer the question, what tables to query, what SQL query to write, and how to visualize the results.
2. "sql": The exact, valid SQLite query you want to run. If no query is needed, leave it as an empty string.
3. "explanation": A detailed, conversational, and user-friendly explanation of the data insights returned by your query. Highlight trends, drop-offs, or significant statistics.
4. "visualization": A dictionary with:
   - "type": "line" | "bar" | "pie" | "funnel_flowchart" | "table" | "none"
   - "indexKey": The column name to use as labels (usually x-axis). Omit or set null for table/none.
   - "keys": A list of column names containing numeric values to plot. Omit or set empty for table/none.
   - "mermaid_code": (Only if type is "funnel_flowchart") Generate the complete Mermaid flowchart syntax representing the funnel stages. Make sure to compute drop-offs or percentages between nodes and render them in the flowchart arrows, like:
     `step_1["Signup<br/>(1000)"] -->|Drop: 150 (15%)| step_2["Verify<br/>(850)"]`

Follow these guidelines for visualization:
- Use "line" or "bar" for time series or comparisons (e.g. revenue growth).
- Use "pie" for distributions (e.g. user plans, status).
- Use "funnel_flowchart" for linear progress steps (e.g. onboarding stages).
- Use "table" for listings of users or details.
- Always ensure the columns selected in your SQL match the "indexKey" and "keys" exactly.

Before writing the explanation, you need to first think of the SQL, run it in your mind, and simulate the result. To help you, here is what the query returns when we run the SQL.
(Wait, we will first generate the SQL by doing a prompt call, run it, and then generate the final output. Alternatively, to keep it simple and avoid multi-step latency, we can use a double call or structured generation where the backend handles SQL execution and then feeds it back to the model.)
"""
    
    # We will implement a simple 2-step execution loop for the LLM:
    # 1. Ask the LLM to generate the SQL query based on the schema and user query.
    # 2. Execute the query.
    # 3. Pass the query results back to the LLM to generate the explanation and visualization config.
    
    try:
        sql = ""
        # Step 1: SQL Generation
        if provider == "gemini":
            import google.generativeai as genai
            genai.configure(api_key=api_key)
            model = genai.GenerativeModel('gemini-1.5-flash')
            
            sql_prompt = f"""
You are a database expert. Given the database schema below, write ONLY a valid SQLite query (no explanation, no markdown blocks) that answers the user's question.

Schema:
{schema}

Question: {query}
SQL:"""
            response = model.generate_content(sql_prompt)
            sql = response.text.strip().replace("```sql", "").replace("```", "").strip()
        elif provider == "openai":
            from openai import OpenAI
            client = OpenAI(api_key=api_key)
            
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are a database expert. Output only the raw SQL query, no markdown blocks, no explanations."},
                    {"role": "user", "content": f"Schema:\n{schema}\n\nQuestion: {query}"}
                ]
            )
            sql = response.choices[0].message.content.strip().replace("```sql", "").replace("```", "").strip()
        
        # Execute the generated SQL query
        if not sql:
            raise Exception("Failed to generate SQL query")
            
        data = execute_query(sql)
        
        # If execution failed
        if data and "error" in data[0]:
            # Try once to ask LLM to fix the query
            error_msg = data[0]["error"]
            fix_prompt = f"The query: `{sql}` failed with error: `{error_msg}`. Rewrite the query to fix the error. Return ONLY the raw SQL."
            if provider == "gemini":
                response = model.generate_content(fix_prompt)
                sql = response.text.strip().replace("```sql", "").replace("```", "").strip()
            elif provider == "openai":
                response = client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[
                        {"role": "system", "content": "Output only raw SQL query."},
                        {"role": "user", "content": fix_prompt}
                    ]
                )
                sql = response.choices[0].message.content.strip().replace("```sql", "").replace("```", "").strip()
            data = execute_query(sql)
            
        # Step 2: Final response generation (Explanation & Config)
        final_prompt = f"""
You are a senior data analyst. You queried the database using:
`{sql}`

Here is the result returned by the database:
{json.dumps(data, indent=2)}

Original user question: "{query}"

Produce a structured JSON output with the exact keys:
1. "thought": Your reasoning on how to explain these results and choose the best visualization.
2. "explanation": A detailed, conversational explanation of the findings in Markdown. Mention specific numbers and trend insights.
3. "visualization": A dictionary with:
   - "type": "line" | "bar" | "pie" | "funnel_flowchart" | "table" | "none"
   - "indexKey": Column name containing categories/labels (usually x-axis).
   - "keys": List of column names containing numerical values to plot.
   - "mermaid_code": (Only if type is "funnel_flowchart") Generate the complete Mermaid flowchart syntax representing the funnel stages. Must compute drop-offs or percentages between nodes and render them in the flowchart arrows, like:
     `step_1["Signup<br/>(1000)"] -->|Drop: 150 (15%)| step_2["Verify<br/>(850)"]`

Return ONLY the raw JSON string. Do not wrap in ```json markdown codeblocks.
JSON:"""

        if provider == "gemini":
            response = model.generate_content(final_prompt)
            result_text = response.text.strip().replace("```json", "").replace("```", "").strip()
        elif provider == "openai":
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "Output only a raw JSON string."},
                    {"role": "user", "content": final_prompt}
                ]
            )
            result_text = response.choices[0].message.content.strip().replace("```json", "").replace("```", "").strip()
            
        result_json = json.loads(result_text)
        result_json["sql"] = sql
        
        # Ensure data is embedded
        if "visualization" in result_json:
            result_json["visualization"]["data"] = data
        else:
            result_json["visualization"] = {"type": "none", "data": data}
            
        return result_json
        
    except Exception as e:
        print(f"Error in LLM execution: {str(e)}")
        traceback.print_exc()
        return {
            "thought": "An error occurred during LLM agent run. Falling back to explaining the error.",
            "sql": sql if 'sql' in locals() else "",
            "explanation": f"I encountered an error while processing your request: {str(e)}",
            "visualization": {"type": "none"}
        }

def run_agent(query: str) -> Dict[str, Any]:
    # Check for keys in environment
    gemini_key = os.getenv("GEMINI_API_KEY")
    openai_key = os.getenv("OPENAI_API_KEY")
    
    if gemini_key:
        print("Running agent with Gemini API...")
        return run_agent_llm(query, "gemini", gemini_key)
    elif openai_key:
        print("Running agent with OpenAI API...")
        return run_agent_llm(query, "openai", openai_key)
    else:
        print("No API Key detected. Running in Mock Agent mode...")
        return resolve_query_mock(query)