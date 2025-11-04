import sqlite3
import uuid
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Tuple
from pathlib import Path
import threading
import numpy as np

try:
    from sentence_transformers import SentenceTransformer
    SEMANTIC_SEARCH_AVAILABLE = True
except ImportError:
    SEMANTIC_SEARCH_AVAILABLE = False
    print("Install the sentence transformers library with : pip install sentence-transformers")

_thread_local = threading.local()
_embedder = None

DB_PATH = "frontdesk.db"
SCHEMA_PATH = "db/schema.sql"


def get_embedder():
    """Get or create sentence transformer embedder."""
    global _embedder
    if _embedder is None and SEMANTIC_SEARCH_AVAILABLE:
        print("Loading Sentence Transformer model...")
        _embedder = SentenceTransformer('all-MiniLM-L6-v2')
        print("Model loaded")
    return _embedder


def get_connection() -> sqlite3.Connection:
    if not hasattr(_thread_local, 'connection'):
        _thread_local.connection = sqlite3.connect(
            DB_PATH,
            check_same_thread=False,
            timeout=10.0
        )
        _thread_local.connection.row_factory = sqlite3.Row
        _thread_local.connection.execute("PRAGMA foreign_keys = ON")
    return _thread_local.connection


def init_database():
    print("Initializing database...")
    Path("db").mkdir(exist_ok=True)
    
    conn = get_connection()
    
    if not Path(SCHEMA_PATH).exists():
        print(f"Schema file not found at {SCHEMA_PATH}")
        create_tables_manually(conn)
    else:
        with open(SCHEMA_PATH, 'r') as f:
            schema = f.read()
        conn.executescript(schema)
        conn.commit()
        print("Database schema created")
    
    seed_knowledge_base()


def create_tables_manually(conn):
    cursor = conn.cursor()
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            participant_id TEXT UNIQUE NOT NULL,
            phone_number TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_contact TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS knowledge_base (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL CHECK(category IN ('business_info', 'services', 'appointments_policy', 'other')),
            key TEXT NOT NULL,
            value TEXT NOT NULL,
            embedding BLOB,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(category, key)
        )
    """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS help_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            request_uuid TEXT UNIQUE NOT NULL,
            customer_id INTEGER NOT NULL,
            question TEXT NOT NULL,
            context TEXT,
            status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending', 'resolved', 'timeout')),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            resolved_at TIMESTAMP,
            timeout_at TIMESTAMP,
            FOREIGN KEY (customer_id) REFERENCES customers(id) ON DELETE CASCADE
        )
    """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS supervisor_responses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            request_id INTEGER NOT NULL,
            supervisor_name TEXT DEFAULT 'admin',
            answer TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (request_id) REFERENCES help_requests(id) ON DELETE CASCADE
        )
    """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            request_id INTEGER NOT NULL,
            notification_type TEXT NOT NULL CHECK(notification_type IN ('supervisor_alert', 'customer_followup')),
            recipient TEXT NOT NULL,
            message TEXT NOT NULL,
            status TEXT DEFAULT 'pending' CHECK(status IN ('pending', 'sent', 'failed')),
            sent_at TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (request_id) REFERENCES help_requests(id) ON DELETE CASCADE
        )
    """)
    
    conn.commit()
    print("Tables created")


def seed_knowledge_base():
    conn = get_connection()
    cursor = conn.cursor()
    
    initial_kb = [
        ('business_info', 'business_name', 'Luxe Salon'),
        ('business_info', 'hours', '9 AM to 6 PM, Monday to Saturday'),
        ('business_info', 'location', '123 Main Street, San Francisco'),
        ('business_info', 'phone', '+1-555-1234'),
        
        ('services', 'haircut', '$40 - Standard haircut service'),
        ('services', 'coloring', '$70 - Full-head color service'),
        ('services', 'manicure', '$25 - Standard manicure service'),
        ('services', 'facial', '$50 - Facial treatment'),
        ('services', 'massage', '$60 - Relaxation massage'),
        
        ('appointments_policy', 'walk_in_allowed', 'Yes, walk-ins are welcome'),
        ('appointments_policy', 'online_booking', 'No – phone only at +1-555-1234'),
    ]
    
    embedder = get_embedder()
    
    for category, key, value in initial_kb:
        embedding = None
        if embedder:
            embedding_vec = embedder.encode(value, convert_to_tensor=False)
            embedding = embedding_vec.tobytes()
        
        cursor.execute("""
            INSERT OR IGNORE INTO knowledge_base 
            (category, key, value, embedding)
            VALUES (?, ?, ?, ?)
        """, (category, key, value, embedding))
    
    conn.commit()
    print(f"Seeded {len(initial_kb)} knowledge base entries")


def lookup_knowledge_semantic(question: str, threshold: float = 0.5) -> Optional[str]:
    """Semantic search using sentence embeddings."""
    if not SEMANTIC_SEARCH_AVAILABLE:
        return lookup_knowledge_keyword(question)
    
    try:
        conn = get_connection()
        cursor = conn.cursor()
        embedder = get_embedder()
        
        if not embedder:
            return lookup_knowledge_keyword(question)
        
        question_lower = question.lower()
        if any(word in question_lower for word in ['services', 'offerings', 'what do you offer', 'what do you do', 'menu']):
            cursor.execute("""
                SELECT value FROM knowledge_base 
                WHERE category = 'services'
                ORDER BY key
            """)
            results = cursor.fetchall()
            if results:
                services_list = ", ".join([row['value'] for row in results])
                return f"We offer: {services_list}"
        
        question_embedding = embedder.encode(question, convert_to_tensor=False)
        
        cursor.execute("SELECT id, value, embedding FROM knowledge_base WHERE embedding IS NOT NULL")
        rows = cursor.fetchall()
        
        best_match = None
        best_score = threshold
        
        for row in rows:
            kb_embedding = np.frombuffer(row['embedding'], dtype=np.float32)
            
            similarity = np.dot(question_embedding, kb_embedding) / (
                np.linalg.norm(question_embedding) * np.linalg.norm(kb_embedding)
            )
            
            if similarity > best_score:
                best_score = similarity
                best_match = row['id']
        
        if best_match:
            cursor.execute("SELECT value FROM knowledge_base WHERE id = ?", (best_match,))
            result = cursor.fetchone()
            return result['value'] if result else None
        
        return None
        
    except Exception as e:
        print(f"Semantic search error: {e}")
        return lookup_knowledge_keyword(question)


def lookup_knowledge_keyword(question: str) -> Optional[str]:
    conn = get_connection()
    cursor = conn.cursor()
    
    question_lower = question.lower()
    
    if any(word in question_lower for word in ['services', 'offerings', 'what do you offer', 'what do you do', 'menu']):
        cursor.execute("""
            SELECT value FROM knowledge_base 
            WHERE category = 'services'
            ORDER BY key
        """)
        results = cursor.fetchall()
        if results:
            services_list = ", ".join([row['value'] for row in results])
            return f"We offer: {services_list}"
    
    cursor.execute("""
        SELECT value FROM knowledge_base 
        WHERE LOWER(key) LIKE ? OR LOWER(value) LIKE ?
        LIMIT 1
    """, (f'%{question_lower}%', f'%{question_lower}%'))
    
    result = cursor.fetchone()
    return result['value'] if result else None


def lookup_knowledge(question: str) -> Optional[str]:
    """Main lookup - uses semantic search with smart category handling."""
    
    question_lower = question.lower()
    if any(word in question_lower for word in ['services', 'offerings', 'what do you offer', 'what do you do', 'menu', 'service list']):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT value FROM knowledge_base 
            WHERE category = 'services'
            ORDER BY key
        """)
        results = cursor.fetchall()
        if results:
            services_list = ", ".join([row['value'] for row in results])
            return f"We offer: {services_list}"
    
    result = lookup_knowledge_semantic(question)
    if result:
        return result
    
    return lookup_knowledge_keyword(question)


def get_or_create_customer(participant_id: str, phone_number: Optional[str] = None) -> int:
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT id FROM customers WHERE participant_id = ?", (participant_id,))
    result = cursor.fetchone()
    
    if result:
        cursor.execute("UPDATE customers SET last_contact = CURRENT_TIMESTAMP WHERE id = ?", (result['id'],))
        conn.commit()
        return result['id']
    
    cursor.execute("INSERT INTO customers (participant_id, phone_number) VALUES (?, ?)", 
                   (participant_id, phone_number))
    conn.commit()
    return cursor.lastrowid


def get_all_knowledge() -> str:
    """Get formatted knowledge base for agent prompt."""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT category, key, value FROM knowledge_base ORDER BY category, key")
    rows = cursor.fetchall()
    
    kb_text = "\nLUXE SALON KNOWLEDGE BASE\n\n"
    current_category = None
    
    for row in rows:
        category = row['category'].replace('_', ' ').title()
        if category != current_category:
            kb_text += f"\n{category}:\n"
            current_category = category
        kb_text += f"  - {row['key'].replace('_', ' ').title()}: {row['value']}\n"
    
    return kb_text


def add_to_knowledge_base(category: str, key: str, value: str) -> bool:
    """Add new entry to knowledge base with embedding."""
    conn = get_connection()
    cursor = conn.cursor()
    
    embedding = None
    embedder = get_embedder()
    if embedder:
        embedding_vec = embedder.encode(value, convert_to_tensor=False)
        embedding = embedding_vec.tobytes()
    
    try:
        cursor.execute("""
            INSERT INTO knowledge_base (category, key, value, embedding)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(category, key) DO UPDATE SET
                value = excluded.value,
                embedding = excluded.embedding,
                updated_at = CURRENT_TIMESTAMP
        """, (category, key, value, embedding))
        conn.commit()
        return True
    except Exception as e:
        print(f"Error adding to KB: {e}")
        return False


def get_all_kb_entries() -> List[Dict]:
    """Get all KB entries for display."""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT id, category, key, value, updated_at FROM knowledge_base ORDER BY category, key")
    return [dict(row) for row in cursor.fetchall()]


def create_help_request(
    customer_id: int,
    question: str,
    context: Optional[str] = None,
    timeout_minutes: int = 60
) -> Dict:
    """Create help request when AI escalates."""
    conn = get_connection()
    cursor = conn.cursor()
    
    request_uuid = str(uuid.uuid4())
    timeout_at = datetime.now() + timedelta(minutes=timeout_minutes)
    
    cursor.execute("""
        INSERT INTO help_requests 
        (request_uuid, customer_id, question, context, timeout_at)
        VALUES (?, ?, ?, ?, ?)
    """, (request_uuid, customer_id, question, context, timeout_at))
    
    request_id = cursor.lastrowid
    conn.commit()
    
    print("\n" + "="*70)
    print("ESCALATION: AI REQUESTING SUPERVISOR HELP")
    print("="*70)
    print(f"Request ID: {request_id}")
    print(f"Question: {question}")
    print("="*70 + "\n")
    
    # Create notification (simulated webhook as per assignment)
    cursor.execute("""
        INSERT INTO notifications (request_id, notification_type, recipient, message)
        VALUES (?, ?, ?, ?)
    """, (request_id, 'supervisor_alert', 'supervisor', f"New help request: {question}"))
    conn.commit()
    
    cursor.execute("""
        SELECT hr.*, c.participant_id FROM help_requests hr
        JOIN customers c ON hr.customer_id = c.id
        WHERE hr.id = ?
    """, (request_id,))
    
    return dict(cursor.fetchone())


def list_help_requests(status: Optional[str] = None, limit: int = 100) -> List[Dict]:
    conn = get_connection()
    cursor = conn.cursor()
    
    if status:
        cursor.execute("""
            SELECT hr.*, c.participant_id FROM help_requests hr
            JOIN customers c ON hr.customer_id = c.id
            WHERE hr.status = ?
            ORDER BY hr.created_at DESC
            LIMIT ?
        """, (status, limit))
    else:
        cursor.execute("""
            SELECT hr.*, c.participant_id FROM help_requests hr
            JOIN customers c ON hr.customer_id = c.id
            ORDER BY hr.created_at DESC
            LIMIT ?
        """, (limit,))
    
    return [dict(row) for row in cursor.fetchall()]


def resolve_help_request(
    request_id: int,
    answer: str,
    supervisor_name: str = 'admin',
    integrate_to_kb: bool = False,
    kb_category: Optional[str] = None,
    kb_key: Optional[str] = None
) -> bool:
    """Resolve help request and optionally update KB."""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT hr.*, c.participant_id FROM help_requests hr
        JOIN customers c ON hr.customer_id = c.id
        WHERE hr.id = ?
    """, (request_id,))
    
    request = cursor.fetchone()
    if not request:
        return False
    
    cursor.execute("""
        UPDATE help_requests
        SET status = 'resolved', resolved_at = CURRENT_TIMESTAMP, updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
    """, (request_id,))
    
    cursor.execute("""
        INSERT INTO supervisor_responses (request_id, supervisor_name, answer)
        VALUES (?, ?, ?)
    """, (request_id, supervisor_name, answer))
    
    if integrate_to_kb and kb_category and kb_key:
        add_to_knowledge_base(kb_category, kb_key, answer)
        print(f"Answer added to KB: {kb_category}/{kb_key}")
    
    cursor.execute("""
        INSERT INTO notifications (request_id, notification_type, recipient, message, status)
        VALUES (?, ?, ?, ?, ?)
    """, (request_id, 'customer_followup', request['participant_id'], answer, 'pending'))
    
    conn.commit()
    
    print(f"\nRequest #{request_id} resolved\n")
    return True


def check_pending_followups(customer_id: int) -> List[Dict]:
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT n.*, hr.question
        FROM notifications n
        JOIN help_requests hr ON n.request_id = hr.id
        WHERE hr.customer_id = ? 
        AND n.notification_type = 'customer_followup'
        AND n.status = 'pending'
        ORDER BY n.created_at ASC
    """, (customer_id,))
    
    return [dict(row) for row in cursor.fetchall()]


def mark_notification_sent(notification_id: int):
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        UPDATE notifications
        SET status = 'sent', sent_at = CURRENT_TIMESTAMP
        WHERE id = ?
    """, (notification_id,))
    
    conn.commit()


def check_timeouts():
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        UPDATE help_requests
        SET status = 'timeout', updated_at = CURRENT_TIMESTAMP
        WHERE status = 'pending' AND timeout_at < CURRENT_TIMESTAMP
    """)
    
    timed_out_count = cursor.rowcount
    conn.commit()
    return timed_out_count


def get_system_stats() -> Dict:
    conn = get_connection()
    cursor = conn.cursor()
    
    stats = {}
    
    cursor.execute("SELECT COUNT(*) as total FROM help_requests")
    stats['total_requests'] = cursor.fetchone()['total']
    
    cursor.execute("SELECT COUNT(*) as pending FROM help_requests WHERE status = 'pending'")
    stats['pending_requests'] = cursor.fetchone()['pending']
    
    cursor.execute("SELECT COUNT(*) as resolved FROM help_requests WHERE status = 'resolved'")
    stats['resolved_requests'] = cursor.fetchone()['resolved']
    
    cursor.execute("SELECT COUNT(*) as timeout FROM help_requests WHERE status = 'timeout'")
    stats['timeout_requests'] = cursor.fetchone()['timeout']
    
    cursor.execute("SELECT COUNT(*) as kb_size FROM knowledge_base")
    stats['knowledge_base_size'] = cursor.fetchone()['kb_size']
    
    cursor.execute("SELECT COUNT(*) as customers FROM customers")
    stats['total_customers'] = cursor.fetchone()['customers']
    
    cursor.execute("""
        SELECT AVG(CAST((julianday(resolved_at) - julianday(created_at)) * 86400 AS INTEGER)) as avg_time
        FROM help_requests WHERE status = 'resolved'
    """)
    result = cursor.fetchone()
    stats['avg_response_time_seconds'] = int(result['avg_time']) if result['avg_time'] else 0
    
    return stats


if __name__ == "__main__":
    init_database()
    print("\nDatabase setup complete!")
    stats = get_system_stats()
    print("\nSystem Statistics:")
    for key, value in stats.items():
        print(f"  {key}: {value}")
