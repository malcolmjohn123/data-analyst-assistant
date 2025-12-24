from langchain_core.documents import Document
from langchain_community.vectorstores import FAISS
from langchain_community.embeddings import OpenAIEmbeddings
from .database import get_snowflake_db
import pandas as pd
import os
from config.settings import settings

_vectorstore_cache = None

def initialize_faiss_vectorstore(csv_path: str = "retail_field_descriptions.csv", force_recreate: bool = False) -> FAISS:
    """Initialize or load the FAISS vector store with caching"""
    global _vectorstore_cache
    
    if _vectorstore_cache is not None and not force_recreate:
        return _vectorstore_cache
    
    # Check if we have a saved index
    if os.path.exists("faiss_index") and os.path.isdir("faiss_index") and not force_recreate:
        try:
            _vectorstore_cache = FAISS.load_local(
                "faiss_index", 
                OpenAIEmbeddings(),
                allow_dangerous_deserialization=True
            )
            return _vectorstore_cache
        except Exception as e:
            print(f"Failed to load saved index, creating new one: {e}")
    
    # Create new index from CSV
    df = pd.read_csv(csv_path)
    documents = []
    for _, row in df.iterrows():
        content = f"{row['dataset']}.{row['field_name']}: {row['description']}"
        metadata = {
            "dataset": row["dataset"],
            "field_name": row["field_name"],
            "source": f"{row['dataset']}.{row['field_name']}"
        }
        documents.append(Document(page_content=content, metadata=metadata))
    
    _vectorstore_cache = FAISS.from_documents(documents, OpenAIEmbeddings())
    # Save for future use
    _vectorstore_cache.save_local("faiss_index")
    return _vectorstore_cache

def get_field_descriptions(question: str, table_info: str) -> str:
    """Retrieve relevant field descriptions for the question"""
    try:
        vectorstore = initialize_faiss_vectorstore(settings.FIELD_DESCRIPTIONS_CSV)
        
        relevant_docs = vectorstore.similarity_search(question, k=5)
        db = get_snowflake_db()
        available_tables = db.get_usable_table_names()
        
        filtered_descriptions = []
        for doc in relevant_docs:
            table_name = doc.metadata.get("dataset", "").lower()
            if table_name in [t.lower() for t in available_tables]:
                filtered_descriptions.append(doc.page_content)
        
        return "\n".join(filtered_descriptions)[:2000]  # Limit length
    except Exception as e:
        print(f"Error retrieving field descriptions: {e}")
        return ""