import os 
from time import perf_counter
from urllib.parse import quote_plus
from sqlalchemy import create_engine, text
import pandas as pd
from azure.cosmos import CosmosClient,exceptions
from autogen_agentchat.agents import BaseChatAgent
from autogen_agentchat.messages import TextMessage
import re 
from autogen_agentchat.base import Response
from autogen_core import CancellationToken


MYSQL_USER = os.getenv("MYSQL_USER")
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD")
MYSQL_HOST = os.getenv("MYSQL_HOST")
MYSQL_PORT = os.getenv("MYSQL_PORT")
MYSQL_DB = "music"
encoded_password = quote_plus(MYSQL_PASSWORD)
SSL_CA_PATH = os.getenv("SSL_CA_PATH")

COSMOS_ENDPOINT=os.getenv("COSMOS_ENDPOINT")
COSMOS_KEY=os.getenv("COSMOS_KEY")
COSMOS_DATABASE_NAME= os.getenv("COSMOS_DATABASE_NAME")
COSMOS_CONTAINER_NAME = "data_dictionary"

DATABASE_URL = f"mysql+mysqlconnector://{MYSQL_USER}:{encoded_password}@{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DB}?ssl_ca={SSL_CA_PATH}"

def get_sql_alchemy_cursor():
    """
    Establishes a connection to the MySQL database and returns the connection and engine.
    """
    try:
        start = perf_counter()
        engine = create_engine(DATABASE_URL, pool_pre_ping=True, pool_recycle=3600)
        connection = engine.connect()
        end = perf_counter()
        print("DB Connection Time:", end - start)

        return connection, engine  # Ensure engine is returned for disposal

    except Exception as e:
        print(f"An error occurred while connecting to MySQL: {e}")
        return None, None


# Function: Fetch top 3 records for all tables in a schema (Same function name)
def get_top3_records_for_all(schema, tables, connection):
    """
    Fetches top 3 records for all tables in a MySQL schema using a single connection.
    """
    results = {}
    print("***********SCHEMA**************", schema)

    try:
        for table_name in tables:
            query_string = f"SELECT * FROM {schema}.{table_name} LIMIT 3;"
            top_3_query = text(query_string)  # Wrap query in text()
            result = connection.execute(top_3_query)
            top_3_rows = result.fetchall()
            columns_name = result.keys()
        

            # Store results as a DataFrame
            results[table_name] = pd.DataFrame(top_3_rows, columns=columns_name)
            # print(results)
    except Exception as e:
        print(f"Error fetching top 3 records from MySQL: {e}")

    return results


def fetch_cosmos_items():
    """
    Connects to Azure Cosmos DB, queries the specified container, and fetches all items.
    """
    try:
        # Initialize Cosmos client
        client = CosmosClient(COSMOS_ENDPOINT, COSMOS_KEY)

        # Create or get a database
        try:
            database = client.create_database(COSMOS_DATABASE_NAME)
            print(f"Database '{COSMOS_DATABASE_NAME}' created.")
        except exceptions.CosmosResourceExistsError:
            database = client.get_database_client(COSMOS_DATABASE_NAME)
            print(f"Database '{COSMOS_DATABASE_NAME}' already exists.")

        # Get the container
        try:
            container = database.get_container_client(COSMOS_CONTAINER_NAME)
            print(f"Connected to container '{COSMOS_CONTAINER_NAME}'.")
        except exceptions.CosmosResourceNotFoundError:
            print(f"Container '{COSMOS_CONTAINER_NAME}' not found.")
            return []

        # Define query
        query = "SELECT * FROM c WHERE c.comp_id = 'aaac8d60' AND c.con_id ='29'"

        # Query items
        items = list(container.query_items(query=query, enable_cross_partition_query=True))
        return items

    except Exception as e:
        print("Error fetching Cosmos items:", e)
        return []


def generate_data_dictionary():
    """
    Generates the final data dictionary by combining top 3 records and Cosmos items.
    """
    try:
        # Fetch items from Cosmos
        items = fetch_cosmos_items()
        if not items:
            print("No items found in Cosmos.")
            return []
        

        # Extract schema and tables to query top 3 records
        # schema = items[0].get("azure_schema") if items else None
        schema = "music"
        tables = [item["table_name"] for item in items if "table_name" in item]

        if not schema or not tables:
            print("No schema or tables found in items.")
            return items

        # Establish a single connection for all tables
        connection, engine = get_sql_alchemy_cursor()
        if not connection or not engine:
            print("Failed to establish a connection.")
            return items

        try:
            # Fetch top 3 records for all tables
            top_3_results = get_top3_records_for_all(schema, tables, connection)

            # Add top 3 records to the Cosmos DB items
            for item in items:
                table_name = item.get("table_name")
                if table_name in top_3_results and not top_3_results[table_name].empty:
                    item["top_3"] = top_3_results[table_name].to_dict(orient="records")
                else:
                    item["top_3"] = []

        finally:
            # Close the connection (Changed from connection.close() to engine.dispose())
            engine.dispose()
            print("MySQL Connection disposed.")

        return items

    except Exception as e:
        print("Error generating data dictionary:", e)
        return []
    
#==============================================================================================================================================
#sqlexecutor 

class SQLExecutorAgent(BaseChatAgent):
    def __init__(self, name, description="Executes SQL queries.", **kwargs):
        super().__init__(name, description, **kwargs)
        self.response = None  
    
    @property
    def produced_message_types(self):
        return (TextMessage,)
    
    @staticmethod
    def extract_sql(text):
        pattern = r'generated_sql_query:(.*?)checklist:'
        match = re.search(pattern, text, re.DOTALL)
        return match.group(1).strip() if match else None
    
    @staticmethod
    def extract_user_question(text):
        """
        Extract the user question from a block of text. The user question is assumed to 
        be between 'user_question:' and 'generated_sql_query:'.

        Parameters:
            text (str): The input text containing the user question.

        Returns:
            str: The extracted user question, or None if the pattern is not found.
        """
        pattern = r'user_question:(.*?)generated_sql_query:'
        match = re.search(pattern, text, re.DOTALL)
        return match.group(1).strip() if match else None


    async def on_messages(self, messages, cancellation_token):
        # Make sure there is a previous message to process
        if len(messages) < 2:
            reply = "Not enough message history to extract SQL."
            return Response(chat_message=TextMessage(content=reply, source=self.name))

        previous_msg = messages[-2].content

        # Extract SQL query and user question
        sql_query_ = self.extract_sql(previous_msg)
        if sql_query_:
            sql_query_ = sql_query_.strip('`').strip('```').lstrip('sql').strip()
        else:
            reply = "No SQL query found in the message."
            return Response(chat_message=TextMessage(content=reply, source=self.name))

        # (Add this method to your class if you haven't yet)
        user_question = self.extract_user_question(previous_msg)
        if user_question:
            user_question = user_question.strip()
        else:
            user_question = ""

        # Run the SQL and get results + flag
        db_results, data_size_flag = self.get_db_results(sql_query_)

        # Compose your response, similar to your v0.2 reply logic
        if db_results is None:
            reply = "SQL execution failed."
        else:
            db_results_json = db_results.to_json(orient="records")
            if data_size_flag == 'within-limit':
                db_results_content = (
                    f"user_question: {user_question}\n"
                    f"generated_sql_query: {sql_query_}\n"
                    f"data_size_flag: {data_size_flag}\n"
                    f"SQL-EXECUTOR-TERMINATED"
                )
            elif data_size_flag == 'zero-limit':
                db_results_content = (
                    f"user_question: {user_question}\n"
                    f"generated_sql_query: {sql_query_}\n"
                    f"data_size_flag: {data_size_flag}\n"
                    f"SQL-EXECUTOR-TERMINATED"
                )
            elif data_size_flag == 'one-limit':
                db_results_content = (
                    f"user_question: {user_question}\n"
                    f"generated_sql_query: {sql_query_}\n"
                    f"data_size_flag: {data_size_flag}\n"
                    f"df: {db_results_json}\n"
                    f"SQL-EXECUTOR-TERMINATED"
                )
            else:
                db_results_content = (
                    f"user_question: {user_question}\n"
                    f"generated_sql_query: {sql_query_}\n"
                    f"db_result: Exceeding limit, please download\n"
                    f"data_size_flag: {data_size_flag}\n"
                    f"SQL-EXECUTOR-TERMINATED"
                )
            reply = db_results_content

        return Response(chat_message=TextMessage(content=reply, source=self.name))

    @staticmethod
    def connect_sql(query: str):
        """
        Executes a SQL query using SQLAlchemy and returns the result as a pandas DataFrame.
        """
        try:
            start = perf_counter()
            engine = create_engine(DATABASE_URL)
            connection = engine.connect()

            print("DB Connection Time:", perf_counter() - start)

            # Execute query and fetch results
            result = connection.execute(text(query))
            fetch = result.fetchall()
            columns = result.keys()

            # Convert results to pandas DataFrame
            df = pd.DataFrame(fetch, columns=columns)
            print("Query Execution Time:", perf_counter() - start)

            # Close connection
            connection.close()
            engine.dispose()
            print("Connection closed.")
            return df

        except Exception as e:
            print("SQL query failed due to:", e)
            return None
        
    def get_db_results(self, generated_sql_query: str):
        """
        Execute the generated SQL query and retrieve the result as a pandas DataFrame. 
        If the result is too large, truncate it to fit within the token limit.
        """
        # Execute the query to get a DataFrame
        df = self.connect_sql(generated_sql_query)
        
        # Check if DataFrame was obtained successfully
        if df is not None and not df.empty:
            print("get_db_results: Successfully obtained DataFrame with shape:", df.shape)
        else:
            print("get_db_results: Failed to obtain DataFrame or it's empty.")

        # Check if data is within limit
        if df is not None and len(df) > 1 and len(df) <= 300:
            print("get_db_results: Data is within limit.")
            return df, 'within-limit'

        elif df is not None and len(df) == 1:
            print("get_db_results: Data one limit; truncating.")
            return df, 'one-limit'

        elif df is None or df.empty:
            print("get_db_results: Data zero limit; truncating.")
            return df, 'zero-limit'

        else:
            print("get_db_results: Data exceeds limit; truncating.")
            return df, 'exceeding-limit'
        
    async def on_reset(self, cancellation_token: CancellationToken) -> None:
        pass
