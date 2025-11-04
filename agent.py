import database as db
import asyncio
from livekit.agents import (
    AutoSubscribe,
    JobContext,
    WorkerOptions,
    cli,
    llm,
    function_tool,
    RunContext,
)
from livekit.agents import AgentSession, Agent
from livekit.plugins import silero, deepgram, groq
from dotenv import load_dotenv

load_dotenv()


@function_tool()
async def lookup_knowledge(context: RunContext, question: str) -> str:
    """Search knowledge base for answer.
    
    Args:
        question: Question to search for
    """
    result = db.lookup_knowledge(question)
    print(f"\nKB LOOKUP: '{question}' → {result or 'NOT FOUND'}")
    
    if result:
        return f"ANSWER: {result}"
    else:
        return "NOT_FOUND"


@function_tool()
async def escalate_to_supervisor(context: RunContext, question: str) -> str:
    """Escalate unknown question to supervisor.
    
    Args:
        question: Question to escalate
    """
    try:
        participant_id = "caller"
        customer_id = db.get_or_create_customer(participant_id)
        
        request = db.create_help_request(
            customer_id=customer_id,
            question=question,
            context="Voice call",
            timeout_minutes=60
        )
        
        print(f"\nESCALATED TO SUPERVISOR: Request #{request['id']}")
        return f"escalated_successfully_request_{request['id']}"
        
    except Exception as e:
        print(f"\nESCALATION FAILED: {e}")
        return "escalation_failed"


async def poll_for_followup(session: AgentSession, customer_id: int):
    """Poll for supervisor responses."""
    while True:
        try:
            followups = db.check_pending_followups(customer_id)
            
            if followups:
                for followup in followups:
                    message = f"Good news! About your question '{followup['question']}' - {followup['message']}"
                    print(f"\nFOLLOW-UP: {message}")
                    await session.say(message)
                    db.mark_notification_sent(followup['id'])
            
            db.check_timeouts()
            await asyncio.sleep(5)
            
        except Exception as e:
            print(f"Polling error: {e}")
            await asyncio.sleep(5)


async def entrypoint(ctx: JobContext):
    """Main entry point."""
    db.init_database()
    await ctx.connect(auto_subscribe=AutoSubscribe.AUDIO_ONLY)
    
    kb_content = db.get_all_knowledge()
    
    session = AgentSession(
        stt=deepgram.STT(model="nova-2-general"),
        llm=groq.LLM(
            model="llama-3.3-70b-versatile",
            temperature=0.3, 
        ),
        tts=deepgram.TTS(model="aura-asteria-en"),
        vad=silero.VAD.load(),
    )
    
    agent = Agent(
        instructions=f"""You are a helpful receptionist for Luxe Salon.

KNOWLEDGE BASE:
{kb_content}

INSTRUCTIONS:

1. When customer asks a question:
   - Call lookup_knowledge(question)
   - Wait for result
   
2. If result starts with "ANSWER:":
   - Extract the answer
   - Rephrase it naturally and warmly
   - Examples:
     * "$40 - Standard haircut" → "A haircut is $40!"
     * "9 AM to 6 PM, Monday to Saturday" → "We're open 9 to 6, Monday through Saturday!"
   
3. If result is "NOT_FOUND":
   - Call escalate_to_supervisor(question) immediately
   - Say: "Let me check with my supervisor about that!"
   - Do NOT try lookup_knowledge again
   
4. NEVER call the same tool twice for one question

Be warm, friendly, and conversational!
""",
        tools=[lookup_knowledge, escalate_to_supervisor],
    )
    
    await session.start(room=ctx.room, agent=agent)
    await session.say("Hi! Welcome to Luxe Salon. How can I help you?")
    
    try:
        customer_id = db.get_or_create_customer("caller")
        await poll_for_followup(session, customer_id)
    except Exception as e:
        print(f"Error: {e}")


if __name__ == "__main__":
    cli.run_app(WorkerOptions(entrypoint_fnc=entrypoint))
