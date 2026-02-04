import boto3
from contextlib import asynccontextmanager
from livekit.agents.tts import TTS, TTSCapabilities

class PollyTTS(TTS):
    def __init__(
        self,
        voice_id="Aditi",
        engine="neural",
        sample_rate=16000,
        num_channels=1,
    ):
        super().__init__(
            capabilities=TTSCapabilities(
                streaming=False
            ),
            sample_rate=sample_rate,
            num_channels=num_channels,
        )

        self.polly = boto3.client("polly")
        self.voice_id = voice_id
        self.engine = engine

        print("✅ AWS Polly TTS initialized")

    @asynccontextmanager
    async def synthesize(self, text: str, **kwargs):
        """
        LiveKit expects:
        async with synthesize() as stream:
            async for audio in stream:
                ...
        """

        response = self.polly.synthesize_speech(
            Text=text,
            VoiceId=self.voice_id,
            Engine=self.engine,
            OutputFormat="pcm",
            SampleRate="16000",
        )

        audio_bytes = response["AudioStream"].read()

        async def audio_stream():
            # non-streaming TTS → yield once
            yield audio_bytes

        yield audio_stream()
