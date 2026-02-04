from dotenv import load_dotenv
load_dotenv(".env")

import os
import asyncio

from livekit import agents, rtc
from livekit.agents import AgentSession, Agent
from livekit.plugins import silero, deepgram, openai, sarvam, noise_cancellation
from polly_tts import PollyTTS
from prompts import AGENT_INSTRUCTION

# --------------------------------------------------
# FORCE SINGLE WORKER (GOOD FOR INBOUND)
# --------------------------------------------------
os.environ["LIVEKIT_AGENT_WORKERS"] = "1"


class Assistant(Agent):
    def __init__(self):
        super().__init__(instructions=AGENT_INSTRUCTION)


# --------------------------------------------------
# INBOUND ENTRYPOINT (THIS WAS MISSING)
# --------------------------------------------------
async def entrypoint(ctx: agents.JobContext):

    session = AgentSession(
        stt=deepgram.STT(
            model="nova-3",
            language="hi"
        ),

        llm=openai.LLM(
            model="gpt-4o-mini",
            temperature=0
        ),

        # tts=sarvam.TTS(
        #     target_language_code="hi-IN",
        #     speaker="karun",
        #     model="bulbul:v2",
        #     pitch=0.0,
        #     pace=1.1,
        #     loudness=1.15,
        #     enable_preprocessing=True,
        # ),
        tts=PollyTTS(
        voice_id="Aditi",   # or Arjun / Kajal
        engine="neural"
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

    await session.start(
        room=ctx.room,
        agent=Assistant(),
        room_options=agents.room_io.RoomOptions(
            close_on_disconnect=False,
            audio_input=agents.room_io.AudioInputOptions(
                noise_cancellation=lambda params:
                    noise_cancellation.BVCTelephony()
                    if params.participant.kind
                    == rtc.ParticipantKind.PARTICIPANT_KIND_SIP
                    else noise_cancellation.BVC()
            ),
        ),
    )

    # ---- FIRST GREETING (INBOUND CALL ANSWER) ----
    await session.say(
        "Namaskar ji. Main Police Complaint Board se bol raha hoon..."
        "Aap shaant ho kar apni baat batayiye, main dhyan se sun raha hoon..."
        "Aapki koi bhi shikayat ya ghatna ho — aap pehle poori baat bata sakte hain...",
        allow_interruptions=False,
    )

    try:
        while True:
            await asyncio.sleep(0.5)
    except asyncio.CancelledError:
        pass


# --------------------------------------------------
# MAIN: INBOUND WORKER REGISTRATION
# --------------------------------------------------
if __name__ == "__main__":
    agents.cli.run_app(
        agents.WorkerOptions(entrypoint_fnc=entrypoint)
    )