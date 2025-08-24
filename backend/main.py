# main.py
import logging
from fastapi import FastAPI
from pydantic import BaseModel
from sqlalchemy import create_engine, text
from sentence_transformers import SentenceTransformer
from transformers import pipeline
from fastapi.middleware.cors import CORSMiddleware

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# -----------------
# FastAPI app
# -----------------
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# -----------------
# Database setup
# -----------------
# Replace YOUR_PASSWORD with URL-encoded password if it has special characters
DATABASE_URL = "postgresql://postgres:Bisht%4053@localhost:5432/chatApp"
engine = create_engine(DATABASE_URL)

# -----------------
# Load local embedding model
# -----------------
embedding_model = SentenceTransformer('all-MiniLM-L6-v2')  # lightweight, fast

# -----------------
# Load LLM for generating answers
# -----------------
generator = pipeline("text-generation", model="microsoft/DialoGPT-medium")


# -----------------
# Request / Response models
# -----------------


class ChatRequest(BaseModel):
    message: str


class ChatResponse(BaseModel):
    reply: str

# -----------------
# DB helper functions
# -----------------


def add_vector_column_if_missing():
    with engine.connect() as conn:
        # Check if embedding column exists
        result = conn.execute(
            text("SELECT column_name FROM information_schema.columns WHERE table_name='orders' AND column_name='embedding'")
        ).fetchone()
        if not result:
            conn.execute(
                text("ALTER TABLE orders ADD COLUMN embedding vector(384)"))


def generate_embeddings_for_orders():
    with engine.connect() as conn:
        result = conn.execute(
            text("SELECT id, customer_name, product_name, status FROM orders"))
        for row in result:
            order_text = f"{row._mapping['customer_name']} ordered {row._mapping['product_name']} ({row._mapping['status']})"
            embedding = embedding_model.encode([order_text])[0].tolist()
            conn.execute(
                text("UPDATE orders SET embedding = :embedding WHERE id = :id"),
                {"embedding": embedding, "id": row._mapping["id"]}
            )


def get_embedding(text: str):
    return embedding_model.encode([text])[0].tolist()


def semantic_search_orders(user_message: str, top_k: int = 3):
    print(f"\n🔍 SEMANTIC SEARCH DETAILS")
    print("-" * 40)
    print(f"🔍 Input message: '{user_message}'")
    print(f"🔍 Top-k: {top_k}")
    
    # Generate embedding
    print(f"\n🔍 STEP 1: GENERATING EMBEDDING")
    print("-" * 30)
    print(f"🔍 Generating embedding for: '{user_message}'")
    
    embedding = get_embedding(user_message)
    print(f"🔍 Embedding generated successfully!")
    print(f"🔍 Embedding type: {type(embedding)}")
    print(f"🔍 Embedding length: {len(embedding)}")
    print(f"🔍 First 5 values: {embedding[:5]}")
    print(f"🔍 Last 5 values: {embedding[-5:]}")
    
    # Convert to string for database query
    embedding_str = str(embedding).replace('[', '[').replace(']', ']')
    print(f"\n🔍 STEP 2: PREPARING DATABASE QUERY")
    print("-" * 30)
    print(f"🔍 Embedding string length: {len(embedding_str)}")
    print(f"🔍 Embedding string preview: {embedding_str[:100]}...")
    
    # Build query
    query = f"""
        SELECT id, customer_name, product_name, status, total
        FROM orders
        ORDER BY embedding <-> '{embedding_str}'
        LIMIT {top_k}
    """
    print(f"\n🔍 STEP 3: EXECUTING DATABASE QUERY")
    print("-" * 30)
    print(f"🔍 SQL Query:")
    print(f"   {query}")
    
    # Execute query
    with engine.connect() as conn:
        print(f"🔍 Executing query...")
        result = conn.execute(text(query))
        db_results = [dict(row._mapping) for row in result]
        print(f"🔍 Query executed successfully!")
        print(f"🔍 Raw database result: {result}")
        print(f"🔍 Processed results: {db_results}")
    
    return db_results

# -----------------
# LLM helper
# -----------------


def ask_llm(user_message: str, db_results: list):
    print(f"\n🤖 LLM PROCESSING DETAILS")
    print("-" * 40)
    print(f"🤖 Input user message: '{user_message}'")
    print(f"🤖 Input database results: {db_results}")
    
    try:
        # Create a more focused and structured prompt
        print(f"\n🤖 STEP 1: CONSTRUCTING PROMPT")
        print("-" * 30)
        
        if db_results:
            context = f"Based on the following order information:\n"
            for order in db_results:
                context += f"- {order['customer_name']} ordered {order['product_name']} (Status: {order['status']}, Total: ${order['total']})\n"
            context += f"\nUser question: {user_message}\n\nPlease provide a helpful, natural response about these orders."
        else:
            context = f"User question: {user_message}\n\nPlease provide a helpful response."
        
        print(f"🤖 Final prompt constructed:")
        print(f"🤖 Prompt length: {len(context)}")
        print(f"🤖 Prompt content:")
        print(f"   {context}")
        
        # Generate response with better parameters
        print(f"\n🤖 STEP 2: GENERATING LLM RESPONSE")
        print("-" * 30)
        print(f"🤖 Calling LLM with parameters:")
        print(f"   - max_new_tokens: 100")
        print(f"   - do_sample: True")
        print(f"🤖   - temperature: 0.7")
        print(f"🤖   - pad_token_id: {generator.tokenizer.eos_token_id}")
        
        result = generator(context, max_new_tokens=100, do_sample=True, temperature=0.7, pad_token_id=generator.tokenizer.eos_token_id)
        
        print(f"🤖 LLM raw response received:")
        print(f"🤖 Response type: {type(result)}")
        print(f"🤖 Response structure: {result}")
        
        # Clean up the response
        print(f"\n🤖 STEP 3: CLEANING RESPONSE")
        print("-" * 30)
        
        response = result[0]["generated_text"]
        print(f"🤖 Raw generated text: '{response}'")
        print(f"🤖 Raw text length: {len(response)}")
        
        # Remove the input context from the response
        if context in response:
            response = response.replace(context, "").strip()
            print(f"🤖 Context removed from response")
        else:
            print(f"🤖 No context found in response to remove")
        
        print(f"🤖 Response after context removal: '{response}'")
        
        # Limit response length and clean up
        response = response[:200].strip()
        print(f"🤖 Response after length limit: '{response}'")
        print(f"🤖 Final response length: {len(response)}")
        
        # If response is too short or repetitive, provide a fallback
        if len(response) < 10 or response.count(response[:20]) > 2:
            print(f"🤖 Response quality check failed - using fallback")
            if db_results:
                response = f"I found {len(db_results)} relevant orders. {db_results[0]['customer_name']} ordered {db_results[0]['product_name']} which is currently {db_results[0]['status']}."
            else:
                response = "I don't have any specific order information to help with your question. How can I assist you?"
            print(f"🤖 Fallback response: '{response}'")
        else:
            print(f"🤖 Response quality check passed")
        
        print(f"🤖 Final response to return: '{response}'")
        return response
        
    except Exception as e:
        print(f"\n❌ LLM ERROR: {str(e)}")
        print(f"❌ Error type: {type(e)}")
        # Fallback response if LLM fails
        if db_results:
            fallback = f"I found {len(db_results)} relevant orders. {db_results[0]['customer_name']} ordered {db_results[0]['product_name']} which is currently {db_results[0]['status']}. How can I help you with this order?"
        else:
            fallback = "I'm having trouble processing your request right now. How can I assist you with your order-related questions?"
        print(f"❌ Returning fallback response: '{fallback}'")
        return fallback

# -----------------
# Startup tasks
# -----------------


@app.on_event("startup")
def startup_event():
    add_vector_column_if_missing()
    generate_embeddings_for_orders()

# -----------------
# API endpoint
# -----------------

@app.get("/health")
def health_check():
    return {"status": "healthy", "message": "Server is running"}

@app.get("/test")
def test_endpoint():
    print("\n🧪 TEST ENDPOINT CALLED")
    print("=" * 50)
    
    # Test embedding
    test_message = "test message"
    print(f"🧪 Testing embedding for: '{test_message}'")
    embedding = get_embedding(test_message)
    print(f"🧪 Embedding generated: {len(embedding)} dimensions")
    
    # Test LLM
    print(f"🧪 Testing LLM with simple prompt")
    test_prompt = "Hello, how are you?"
    result = generator(test_prompt, max_new_tokens=20, do_sample=True)
    print(f"🧪 LLM response: {result[0]['generated_text']}")
    
    return {
        "status": "test completed",
        "embedding_dimensions": len(embedding),
        "llm_working": True
    }

@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    print("=" * 80)
    print("🚀 CHAT REQUEST RECEIVED")
    print("=" * 80)
    print(f"📝 Frontend message: '{request.message}'")
    print(f"📝 Message type: {type(request.message)}")
    print(f"📝 Message length: {len(request.message)}")
    
    try:
        # Get database results
        print("\n🔍 STEP 1: SEARCHING DATABASE")
        print("-" * 40)
        print(f"🔍 User message for semantic search: '{request.message}'")
        
        db_results = semantic_search_orders(request.message)
        print(f"🔍 Database search completed!")
        print(f"🔍 Found {len(db_results)} relevant orders:")
        for i, order in enumerate(db_results):
            print(f"   Order {i+1}: {order}")
        
        # Generate LLM response
        print("\n🤖 STEP 2: GENERATING LLM RESPONSE")
        print("-" * 40)
        print(f"🤖 Sending to LLM:")
        print(f"   - User message: '{request.message}'")
        print(f"   - Database results: {db_results}")
        
        reply = ask_llm(request.message, db_results)
        print(f"🤖 LLM response generated successfully!")
        print(f"🤖 Final reply: '{reply}'")
        
        print("\n✅ RESPONSE SENT TO FRONTEND")
        print("-" * 40)
        print(f"✅ Reply: '{reply}'")
        print(f"✅ Reply type: {type(reply)}")
        print(f"✅ Reply length: {len(reply)}")
        
        return ChatResponse(reply=reply)
    except Exception as e:
        print(f"\n❌ ERROR OCCURRED: {str(e)}")
        logger.error(f"Error in chat endpoint: {str(e)}")
        raise
