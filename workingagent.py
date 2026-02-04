from dotenv import load_dotenv
load_dotenv(".env")

import os
import asyncio

from livekit import agents, rtc
from livekit.agents import AgentServer, AgentSession, Agent, room_io
from livekit.plugins import silero, deepgram, openai, sarvam, noise_cancellation

from mcp_client import MCPServerSse
from mcp_client.agent_tools import MCPToolsIntegration
from prompts import AGENT_INSTRUCTION


# --------------------------------------------------
# FORCE SINGLE WORKER (CRITICAL FOR MCP + LIVEKIT)
# --------------------------------------------------
os.environ["LIVEKIT_AGENT_WORKERS"] = "1"


class Assistant(Agent):
    def __init__(self):
        super().__init__(instructions=AGENT_INSTRUCTION)


# --------------------------------------------------
# AGENT SERVER
# --------------------------------------------------
server = AgentServer()


@server.rtc_session()
async def my_agent(ctx: agents.JobContext):

    # ------------------------------
    # VOICE SESSION CONFIG
    # ------------------------------
    session = AgentSession(
        stt=deepgram.STT(
            model="nova-3",
            language="hi"
        ),

        llm=openai.LLM(
            model="gpt-4o-mini",
            temperature=0
        ),

        tts=sarvam.TTS(
            target_language_code="hi-IN",
            speaker="karun",
            model="bulbul:v2",
            pitch=0.0,
            pace=1.1,
            loudness=1.15,
            enable_preprocessing=True,
        ),

        vad=silero.VAD.load(
            activation_threshold=0.6,
            min_speech_duration=0.12,
            min_silence_duration=0.35,
            prefix_padding_duration=0.3,
        ),

        turn_detection="vad",
        min_endpointing_delay=0.25,
        max_endpointing_delay=7.0,
        allow_interruptions=True,
    )

    # ------------------------------
    # MCP SERVER (n8n)
    # ------------------------------
    mcp_server = MCPServerSse(
        params={
            "url": os.environ.get("N8N_MCP_SERVER_URL")
        },
        cache_tools_list=True,
        name="n8n MCP Server"
    )

    agent = await MCPToolsIntegration.create_agent_with_tools(
        agent_class=Assistant,
        mcp_servers=[mcp_server]
    )

    # ------------------------------
    # START SESSION
    # ------------------------------
    await session.start(
        room=ctx.room,
        agent=agent,
        room_options=room_io.RoomOptions(
            close_on_disconnect=False,
            audio_input=room_io.AudioInputOptions(
                noise_cancellation=lambda params:
                    noise_cancellation.BVCTelephony()
                    if params.participant.kind
                    == rtc.ParticipantKind.PARTICIPANT_KIND_SIP
                    else noise_cancellation.BVC()
            ),
        ),
    )

    # ------------------------------
    # GREETING (FETCH ONLY)
    # ------------------------------
    await session.say(
        "Namaskar ji. Main doctor appointment assistant hoon. "
        "Kripya batayiye, aap kis date ke liye appointment ki availability check karna chahte hain?",
        allow_interruptions=False,
    )

    await asyncio.sleep(1.5)

    await session.say(
        "Aap sirf date ya date ke saath time bhi bata sakte hain. "
        "Main pehle available aur booked slots check karke aapko bataunga.",
        allow_interruptions=True,
    )

    # ------------------------------
    # KEEP SESSION ALIVE
    # ------------------------------
    try:
        while True:
            await asyncio.sleep(0.5)
    except asyncio.CancelledError:
        pass


# --------------------------------------------------
# ENTRY POINT
# --------------------------------------------------
if __name__ == "__main__":
    agents.cli.run_app(server)
