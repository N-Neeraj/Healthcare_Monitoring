from flask import Flask, request, jsonify
from flask_cors import CORS
from pymongo import MongoClient
from datetime import datetime
import os
import json
import logging
from bson import ObjectId

# Initialize Flask app
app = Flask(__name__)
CORS(app)

# ====== CONFIGURATION ======
# OpenAI API Configuration (Optional - will fallback if not working)
OPENAI_API_KEY = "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"

# Try to initialize OpenAI client
openai_client = None
openai_available = False

try:
    from openai import OpenAI
    openai_client = OpenAI(api_key=OPENAI_API_KEY)
    
    # Test the connection
    test_response = openai_client.chat.completions.create(
        model="gpt-3.5-turbo",
        messages=[{"role": "user", "content": "Hello"}],
        max_tokens=10
    )
    openai_available = True
    print(" OpenAI API connected successfully!")
    
except Exception as e:
    print(f" OpenAI API not available: {e}")
    print(" Will use fallback medical responses")
    openai_available = False

# MongoDB Configuration
MONGODB_HOST = "localhost"
MONGODB_PORT = 27017
MONGODB_DATABASE = "medical_chatbot"

# Initialize MongoDB
try:
    mongo_client = MongoClient(host=MONGODB_HOST, port=MONGODB_PORT, serverSelectionTimeoutMS=5000)
    db = mongo_client[MONGODB_DATABASE]
    mongo_client.server_info()
    print(" Local MongoDB connected successfully!")
    
except Exception as e:
    print(f" MongoDB connection failed: {e}")
    print(" Will use in-memory storage")
    db = None

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ====== MONGODB COLLECTIONS ======
if db is not None:
    medical_knowledge_collection = db.medical_knowledge
    chat_history_collection = db.chat_history
    user_session_collection = db.user_sessions
else:
    # Fallback in-memory storage
    medical_knowledge_store = []
    chat_history_store = []
    user_session_store = []

# ====== FALLBACK MEDICAL RESPONSES ======
MEDICAL_RESPONSES = {
    'diabetes': {
        'keywords': ['diabetes', 'blood sugar', 'insulin', 'glucose'],
        'response': """**Diabetes Information:**

Diabetes is a group of metabolic disorders characterized by high blood sugar levels over a prolonged period.

**Types:**
- **Type 1 Diabetes**: The pancreas produces little or no insulin
- **Type 2 Diabetes**: The body becomes resistant to insulin or doesn't produce enough

**Common Symptoms:**
- Increased thirst and frequent urination
- Unexplained weight loss
- Fatigue and weakness
- Blurred vision
- Slow-healing cuts and wounds

**Management:**
- Regular blood sugar monitoring
- Healthy diet and exercise
- Medication as prescribed by your doctor
- Regular medical check-ups

** Important:** Please consult with an endocrinologist or your primary care physician for proper diagnosis, treatment planning, and ongoing management of diabetes."""
    },
    
    'hypertension': {
        'keywords': ['blood pressure', 'hypertension', 'high blood pressure'],
        'response': """**High Blood Pressure (Hypertension) Information:**

Hypertension is when blood pressure consistently measures 130/80 mmHg or higher.

**Risk Factors:**
- Age, family history, obesity
- High sodium intake, stress
- Sedentary lifestyle, smoking
- Excessive alcohol consumption

**Often No Symptoms** (that's why it's called the "silent killer")

**When symptoms occur, they may include:**
- Headaches, dizziness
- Chest pain, shortness of breath

**Management:**
- Regular blood pressure monitoring
- Low-sodium, heart-healthy diet
- Regular exercise
- Stress management
- Medications as prescribed

** Important:** High blood pressure requires ongoing medical supervision. Please consult with a cardiologist or primary care physician for proper evaluation and treatment."""
    },
    
    'depression': {
        'keywords': ['depression', 'sad', 'depressed', 'mental health', 'mood'],
        'response': """**Depression Information:**

Depression is a mental health condition characterized by persistent feelings of sadness and loss of interest in activities.

**Common Symptoms:**
- Persistent sad, anxious, or empty mood
- Loss of interest in activities once enjoyed
- Fatigue and decreased energy
- Difficulty concentrating
- Changes in appetite or weight
- Sleep disturbances
- Feelings of worthlessness or guilt

**Treatment Options:**
- Psychotherapy (counseling)
- Medications (antidepressants)
- Lifestyle modifications
- Support groups
- Combination approaches

** Important:** Depression is a serious medical condition that requires professional treatment. Please reach out to a mental health professional, psychiatrist, or your primary care physician. If you're having thoughts of self-harm, please contact a crisis helpline or emergency services immediately."""
    },
    
    'covid': {
        'keywords': ['covid', 'coronavirus', 'covid-19', 'sars-cov-2'],
        'response': """**COVID-19 Information:**

COVID-19 is an infectious disease caused by the SARS-CoV-2 virus.

**Common Symptoms:**
- Fever or chills
- Cough (usually dry)
- Fatigue
- Body aches
- Headache
- Loss of taste or smell
- Sore throat

**Prevention:**
- Vaccination (most effective)
- Mask wearing in crowded areas
- Hand hygiene
- Physical distancing when appropriate
- Good ventilation

**When to Seek Medical Care:**
- Difficulty breathing
- Persistent chest pain
- Confusion or inability to stay awake
- Bluish lips or face

** Important:** If you suspect you have COVID-19, get tested and consult with a healthcare provider. For severe symptoms, seek immediate medical attention."""
    },
    
    'headache': {
        'keywords': ['headache', 'migraine', 'head pain'],
        'response': """**Headache Information:**

Headaches are very common and can have various causes.

**Types:**
- **Tension Headaches**: Most common, feels like a tight band around the head
- **Migraines**: Intense throbbing pain, often with nausea and light sensitivity
- **Cluster Headaches**: Severe pain around one eye

**Common Triggers:**
- Stress, lack of sleep
- Dehydration, skipped meals
- Certain foods, alcohol
- Hormonal changes
- Eye strain

**Management:**
- Rest in a quiet, dark room
- Stay hydrated
- Over-the-counter pain relievers (as directed)
- Apply cold or warm compress
- Stress management techniques

** Seek immediate medical attention for:**
- Sudden, severe headache
- Headache with fever, stiff neck
- Headache after head injury
- Progressive worsening headaches

** Important:** Consult a healthcare provider for frequent or severe headaches that interfere with daily activities."""
    }
}

def get_fallback_response(user_query):
    """Generate medical response using fallback system"""
    user_query_lower = user_query.lower()
    
    # Check for medical keywords
    for condition, data in MEDICAL_RESPONSES.items():
        for keyword in data['keywords']:
            if keyword in user_query_lower:
                return data['response']
    
    # Generic medical response
    return """I understand you're looking for medical information. While I have a comprehensive medical knowledge base, I wasn't able to find specific information about your query.

**General Health Guidance:**
- For specific symptoms or health concerns, please consult with a healthcare professional
- For emergencies, contact your local emergency services immediately
- Consider speaking with your primary care physician for personalized medical advice
- Maintain regular check-ups and screenings as recommended by your doctor

**Common Health Resources:**
- Your primary care physician
- Specialist doctors when referred
- Urgent care centers for non-emergency issues
- Emergency rooms for serious concerns

** Important Medical Disclaimer:**
This chatbot provides general medical information for educational purposes only. It is not a substitute for professional medical advice, diagnosis, or treatment. Always seek the advice of qualified healthcare providers with questions about your medical conditions.

Is there a specific medical topic or condition you'd like to know more about?"""

# ====== RAG SYSTEM ======
class RAGSystem:
    def __init__(self):
        self.use_mongodb = db is not None
        
    def add_knowledge(self, content, category, source=None):
        """Add medical knowledge"""
        try:
            knowledge_doc = {
                "content": content,
                "category": category,
                "source": source,
                "created_at": datetime.utcnow()
            }
            
            if self.use_mongodb:
                result = medical_knowledge_collection.insert_one(knowledge_doc)
                logger.info(f"Added knowledge to MongoDB: {category}")
            else:
                knowledge_doc['_id'] = len(medical_knowledge_store)
                medical_knowledge_store.append(knowledge_doc)
                logger.info(f"Added knowledge to memory: {category}")
            
            return True
            
        except Exception as e:
            logger.error(f"Error adding knowledge: {e}")
            return False
    
    def retrieve_relevant_docs(self, query, top_k=5):
        """Retrieve relevant documents"""
        try:
            query_words = [word.lower() for word in query.split() if len(word) > 2]
            
            if self.use_mongodb:
                search_results = []
                
                # Search by category
                category_matches = list(medical_knowledge_collection.find({
                    "category": {"$regex": query, "$options": "i"}
                }))
                search_results.extend(category_matches)
                
                # Search by content
                for word in query_words:
                    content_matches = list(medical_knowledge_collection.find({
                        "content": {"$regex": word, "$options": "i"}
                    }))
                    search_results.extend(content_matches)
                
                # Remove duplicates
                unique_docs = []
                seen_ids = set()
                for doc in search_results:
                    if doc['_id'] not in seen_ids:
                        unique_docs.append(doc)
                        seen_ids.add(doc['_id'])
                        if len(unique_docs) >= top_k:
                            break
                
                return unique_docs[:top_k]
            else:
                # Use in-memory search
                relevant_docs = []
                for doc in medical_knowledge_store:
                    content_lower = doc['content'].lower()
                    category_lower = doc['category'].lower()
                    
                    score = 0
                    for word in query_words:
                        if word in content_lower:
                            score += 1
                        if word in category_lower:
                            score += 2
                    
                    if score > 0:
                        doc['relevance_score'] = score
                        relevant_docs.append(doc)
                
                # Sort by relevance and return top results
                relevant_docs.sort(key=lambda x: x.get('relevance_score', 0), reverse=True)
                return relevant_docs[:top_k]
            
        except Exception as e:
            logger.error(f"Error retrieving documents: {e}")
            return []

# Initialize RAG system
rag_system = RAGSystem()

# ====== AI INTEGRATION ======
def generate_response_with_context(user_query, context_docs, chat_history=None):
    """Generate response using OpenAI or fallback"""
    try:
        if openai_available and openai_client:
            # Use OpenAI
            context = "\n\n".join([f"Medical Source ({doc.get('category', 'general')}):\n{doc.get('content', '')}" for doc in context_docs])
            
            system_prompt = f"""You are a knowledgeable medical information assistant. Provide accurate, helpful medical information while always emphasizing professional medical consultation.

MEDICAL KNOWLEDGE BASE:
{context}

GUIDELINES:
- Use the medical knowledge provided to give accurate information
- Always include appropriate medical disclaimers
- Recommend consulting healthcare professionals
- Be empathetic and supportive
- Focus on education, not diagnosis or treatment recommendations"""

            response = openai_client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_query}
                ],
                max_tokens=600,
                temperature=0.7
            )
            
            return response.choices[0].message.content
            
        else:
            # Use fallback system
            logger.info("Using fallback medical response system")
            return get_fallback_response(user_query)
        
    except Exception as e:
        logger.error(f"Error in response generation: {e}")
        logger.error(f"OpenAI available: {openai_available}")
        logger.error(f"Context docs: {len(context_docs) if context_docs else 0}")
        
        # Return fallback response
        return get_fallback_response(user_query)

# ====== API ROUTES ======
@app.route('/api/chat', methods=['POST'])
def chat():
    """Main chat endpoint with enhanced debugging"""
    try:
        data = request.get_json()
        user_message = data.get('message', '')
        session_id = data.get('session_id', 'default')
        
        logger.info(f" Received message: '{user_message[:100]}...'")
        logger.info(f" Session ID: {session_id}")
        logger.info(f" OpenAI Available: {openai_available}")
        logger.info(f" MongoDB Available: {db is not None}")
        
        if not user_message:
            return jsonify({'error': 'Message is required'}), 400
        
        # Handle session management
        if db is not None:
            session = user_session_collection.find_one({"session_id": session_id})
            if not session:
                session_doc = {
                    "session_id": session_id,
                    "created_at": datetime.utcnow(),
                    "last_active": datetime.utcnow()
                }
                user_session_collection.insert_one(session_doc)
            else:
                user_session_collection.update_one(
                    {"session_id": session_id},
                    {"$set": {"last_active": datetime.utcnow()}}
                )
        
        # Retrieve relevant documents
        relevant_docs = rag_system.retrieve_relevant_docs(user_message)
        logger.info(f" Found {len(relevant_docs)} relevant documents")
        
        # Get chat history
        chat_history = []
        if db is not None:
            chat_history = list(chat_history_collection.find(
                {"session_id": session_id}
            ).sort("timestamp", 1).limit(5))
        
        # Generate response
        logger.info("Generating response...")
        bot_response = generate_response_with_context(user_message, relevant_docs, chat_history)
        logger.info(f" Response generated successfully (length: {len(bot_response)})")
        
        # Save to chat history
        chat_record = {
            "session_id": session_id,
            "user_message": user_message,
            "bot_response": bot_response,
            "relevant_docs_count": len(relevant_docs),
            "timestamp": datetime.utcnow(),
            "openai_used": openai_available
        }
        
        if db is not None:
            chat_history_collection.insert_one(chat_record)
        else:
            chat_record['_id'] = len(chat_history_store)
            chat_history_store.append(chat_record)
        
        return jsonify({
            'response': bot_response,
            'session_id': session_id,
            'relevant_sources': len(relevant_docs),
            'openai_used': openai_available,
            'mongodb_used': db is not None
        })
        
    except Exception as e:
        logger.error(f"Error in chat endpoint: {e}")
        logger.error(f"Error type: {type(e).__name__}")
        
        # Return a helpful error response
        error_response = f"""I apologize for the technical difficulty. Here's what I can tell you:

**System Status:**
- OpenAI API: {'Connected' if openai_available else 'Not available'}
- Database: {'Connected' if db is not None else 'Using fallback'}
- Error: {str(e)}

**For immediate medical information:**
- Contact your healthcare provider
- For emergencies, call 911 (US) or your local emergency number
- Visit urgent care for non-emergency medical concerns

**Common Medical Resources:**
- WebMD, Mayo Clinic for general information
- Your doctor's office for specific concerns
- Telehealth services for remote consultations

Would you like to try asking your question again? I'll do my best to provide helpful information using my available resources."""

        return jsonify({
            'response': error_response,
            'error_occurred': True,
            'openai_available': openai_available,
            'mongodb_available': db is not None
        })

@app.route('/api/add-knowledge', methods=['POST'])
def add_knowledge():
    """Add medical knowledge"""
    try:
        data = request.get_json()
        content = data.get('content', '')
        category = data.get('category', '')
        source = data.get('source', 'User Submitted')
        
        if not content or not category:
            return jsonify({'error': 'Content and category are required'}), 400
        
        success = rag_system.add_knowledge(content, category, source)
        
        if success:
            return jsonify({'message': 'Knowledge added successfully'})
        else:
            return jsonify({'error': 'Failed to add knowledge'}), 500
            
    except Exception as e:
        logger.error(f"Error adding knowledge: {e}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/api/health', methods=['GET'])
def health_check():
    """Comprehensive health check"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.utcnow().isoformat(),
        'version': '1.0.0',
        'openai_available': openai_available,
        'mongodb_connected': db is not None,
        'knowledge_docs': len(medical_knowledge_store) if db is None else medical_knowledge_collection.count_documents({}),
        'system_info': 'Medical chatbot with RAG system'
    })

@app.route('/api/test', methods=['GET'])
def test_endpoint():
    """Test endpoint to verify server is working"""
    return jsonify({
        'message': 'Backend server is working!',
        'timestamp': datetime.utcnow().isoformat()
    })

# ====== INITIALIZATION ======
def initialize_comprehensive_medical_data():
    """Initialize with comprehensive medical knowledge"""
    try:
        # Check if data already exists
        existing_count = 0
        if db is not None:
            existing_count = medical_knowledge_collection.count_documents({})
        else:
            existing_count = len(medical_knowledge_store)
            
        if existing_count == 0:
            comprehensive_knowledge = [
                {
                    "content": "Diabetes mellitus is a group of metabolic disorders characterized by high blood sugar levels. Type 1 diabetes results from the pancreas's inability to produce insulin. Type 2 diabetes is characterized by insulin resistance. Symptoms include increased thirst, frequent urination, fatigue, and weight loss. Management involves blood glucose monitoring, dietary modifications, exercise, and medication as prescribed by healthcare providers.",
                    "category": "endocrinology",
                    "source": "Medical Reference Guide"
                },
                {
                    "content": "Hypertension (high blood pressure) is defined as blood pressure consistently above 130/80 mmHg. It's often asymptomatic but increases risk of heart disease and stroke. Risk factors include age, obesity, high sodium intake, stress, and family history. Management includes lifestyle modifications (diet, exercise, stress reduction) and antihypertensive medications as prescribed.",
                    "category": "cardiology",
                    "source": "Cardiology Guidelines"
                },
                {
                    "content": "Depression is a mental health disorder characterized by persistent sadness, loss of interest in activities, fatigue, sleep disturbances, and feelings of worthlessness. It significantly impacts daily functioning and quality of life. Treatment approaches include psychotherapy (such as cognitive behavioral therapy), antidepressant medications, lifestyle modifications, and social support. Professional mental health care is essential for proper diagnosis and treatment.",
                    "category": "psychiatry",
                    "source": "Mental Health Guidelines"
                },
                {
                    "content": "COVID-19 is an infectious disease caused by SARS-CoV-2 virus. Symptoms range from mild (fever, cough, fatigue, loss of taste/smell) to severe (difficulty breathing, chest pain). Prevention includes vaccination, mask wearing, hand hygiene, and physical distancing. Seek medical attention for severe symptoms or if you're in a high-risk group.",
                    "category": "infectious_disease",
                    "source": "Public Health Guidelines"
                },
                {
                    "content": "Asthma is a chronic respiratory condition causing airway inflammation and bronchospasm. Symptoms include wheezing, coughing, chest tightness, and shortness of breath. Common triggers are allergens, exercise, cold air, and stress. Treatment includes bronchodilators (rescue inhalers) for acute symptoms and anti-inflammatory medications for long-term control.",
                    "category": "pulmonology",
                    "source": "Respiratory Medicine"
                },
                {
                    "content": "Migraine headaches are characterized by intense, throbbing pain usually on one side of the head, often accompanied by nausea, vomiting, and sensitivity to light and sound. Triggers can include stress, certain foods, hormonal changes, and sleep disturbances. Treatment includes pain relief medications, preventive medications for frequent migraines, and lifestyle modifications.",
                    "category": "neurology",
                    "source": "Headache Medicine Guidelines"
                },
                {
                    "content": "Heart attacks (myocardial infarction) occur when blood flow to part of the heart muscle is blocked. Warning signs include chest pain or discomfort, shortness of breath, nausea, cold sweats, and pain in arms, neck, back, or jaw. This is a medical emergency requiring immediate attention. Call emergency services immediately if these symptoms occur.",
                    "category": "cardiology",
                    "source": "Emergency Cardiology"
                }
            ]
            
            for knowledge in comprehensive_knowledge:
                rag_system.add_knowledge(
                    knowledge["content"],
                    knowledge["category"],
                    knowledge["source"]
                )
            
            logger.info(f"Initialized {len(comprehensive_knowledge)} medical knowledge documents")
            return True
            
    except Exception as e:
        logger.error(f"Error initializing medical data: {e}")
        return False

def create_mongodb_indexes():
    """Create indexes for better performance"""
    if db is not None:
        try:
            medical_knowledge_collection.create_index([("category", 1)])
            medical_knowledge_collection.create_index([("content", "text")])
            chat_history_collection.create_index([("session_id", 1)])
            user_session_collection.create_index([("session_id", 1)], unique=True)
            logger.info("MongoDB indexes created")
        except Exception as e:
            logger.error(f"Error creating indexes: {e}")

# ====== ERROR HANDLERS ======
@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Endpoint not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    logger.error(f"Internal server error: {error}")
    return jsonify({'error': 'Internal server error'}), 500

# ====== MAIN ======
if __name__ == '__main__':
    print("Starting Medical Chatbot Backend...")
    print("=" * 60)
    
    # System status
    print(f"OpenAI API: {'Available' if openai_available else 'Not available (using fallback)'}")
    print(f"MongoDB: {'Connected' if db is not None else 'Not connected (using memory)'}")
    
    # Initialize system
    if db is not None:
        create_mongodb_indexes()
    
    init_success = initialize_comprehensive_medical_data()
    if init_success:
        print("Medical knowledge base initialized")
    
    print("Application ready!")
    print(f"Server starting on http://localhost:5000")
    print("Frontend should connect to this URL")
    print("=" * 60)
    
    app.run(debug=True, host='0.0.0.0', port=5000)