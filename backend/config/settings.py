"""
Configuration settings for the Voiceover Generator application.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Base directories — use /tmp on read-only filesystems (e.g. Vercel serverless)
BASE_DIR = Path(__file__).resolve().parent.parent.parent
_writable = os.access(BASE_DIR, os.W_OK)
_data_root = BASE_DIR if _writable else Path("/tmp/voiceover-generator")

OUTPUT_DIR = _data_root / "output"
LOGS_DIR = _data_root / "logs"
TEMPLATES_DIR = BASE_DIR / "input_templates"

# Ensure directories exist
for _d in [
    OUTPUT_DIR,
    LOGS_DIR,
    OUTPUT_DIR / "completed",
    OUTPUT_DIR / "failed",
    OUTPUT_DIR / "needs_review",
]:
    _d.mkdir(parents=True, exist_ok=True)

TEMPLATES_DIR.mkdir(parents=True, exist_ok=True)


class Config:
    """Main configuration class for the application."""

    # ==================== API Settings ====================
    ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY")
    ELEVENLABS_DEFAULT_MODEL = "eleven_v4"  # V4: newest model, default for the whole app

    # Alternative models
    ELEVENLABS_TURBO_MODEL = "eleven_turbo_v2_5"  # Faster, less expressive
    ELEVENLABS_MULTILINGUAL_MODEL = "eleven_multilingual_v2"  # 30+ languages
    ELEVENLABS_V4_MODEL = "eleven_v4"  # Newest flagship: audio tags, 90+ languages

    # Models users can pick in the web UI, mapped to their CSV template.
    # Any other model ID sent by a client falls back to MULTILINGUAL.
    SUPPORTED_MODELS = {
        "eleven_multilingual_v2": "voiceover_template_v2.csv",
        "eleven_v3": "voiceover_template_v3.csv",
        "eleven_v4": "voiceover_template_v4.csv",
        "eleven_turbo_v2_5": "voiceover_template_v2.csv",
    }

    # ==================== Audio Settings ====================
    AUDIO_FORMAT = "mp3"
    SAMPLE_RATE = 44100
    BITRATE = "192k"

    # Silence trimming (applied before duration measurement)
    TRIM_SILENCE = True  # Automatically trim silence from start/end
    SILENCE_THRESHOLD = -50  # dBFS threshold for silence detection (-40 to -50 typical)
    SILENCE_CHUNK_SIZE = 10  # Minimum silence length in ms
    SILENCE_PADDING_MS = 75  # Padding to leave at edges (0.075s) to avoid abrupt cuts

    # Default voice settings
    DEFAULT_STABILITY = 0.5
    DEFAULT_SIMILARITY_BOOST = 0.75
    DEFAULT_STYLE = 0.0
    DEFAULT_SPEED = 1.0
    OPTIMIZE_STREAMING_LATENCY = 0  # No optimization for batch processing

    # ==================== Timing Settings ====================
    DURATION_TOLERANCE = 0.3  # ±0.3 seconds
    SPEED_MIN = 0.7  # Minimum speed multiplier (ElevenLabs constraint)
    SPEED_MAX = 1.2  # Maximum speed multiplier (ElevenLabs constraint)

    # ==================== Quality Check Thresholds ====================
    # Clipping detection
    MAX_CLIPPING_PERCENTAGE = 0.5  # Maximum 0.5% clipped samples
    CLIPPING_THRESHOLD = 0.99  # Amplitude threshold for clipping detection

    # Silence detection (for quality checks on trimmed audio)
    # Note: This checks for excessive silence WITHIN speech (not edges)
    MAX_SILENCE_RATIO = 0.25  # Maximum 25% silence (allows natural pauses)
    SILENCE_THRESHOLD_DB = -50.0  # Silence threshold in dB
    MIN_SILENCE_LEN = 500  # Minimum silence length in ms (ignore short pauses)

    # Distortion detection
    DISTORTION_ZCR_THRESHOLD = 0.8  # Zero-crossing rate threshold

    # ==================== Retry Settings ====================
    MAX_RETRIES = 5  # Maximum retry attempts per voiceover (increased for better timing accuracy)
    RETRY_BASE_DELAY = 1.0  # Base delay in seconds
    RETRY_MAX_DELAY = 30.0  # Maximum delay in seconds

    # Retryable HTTP status codes
    RETRYABLE_STATUS_CODES = [429, 500, 503, 504]

    # ==================== Output Settings ====================
    OUTPUT_DIR = OUTPUT_DIR
    OUTPUT_COMPLETED_DIR = OUTPUT_DIR / "completed"
    OUTPUT_FAILED_DIR = OUTPUT_DIR / "failed"
    OUTPUT_NEEDS_REVIEW_DIR = OUTPUT_DIR / "needs_review"
    LOGS_DIR = LOGS_DIR

    # ==================== Logging Settings ====================
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    LOG_FORMAT = "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
    LOG_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"
    LOG_FILE = LOGS_DIR / "generation.log"

    # ==================== Web Server Settings ====================
    # Use PORT for cloud deployment (Railway, Heroku) or FLASK_PORT for local
    FLASK_PORT = int(os.getenv("PORT", os.getenv("FLASK_PORT", 5000)))
    FLASK_HOST = os.getenv("FLASK_HOST", "0.0.0.0")
    FLASK_DEBUG = os.getenv("FLASK_DEBUG", "False").lower() == "true"

    # Session management
    # An empty value (e.g. docker-compose passing an unset variable) counts as unset
    SECRET_KEY_FROM_ENV = bool(os.getenv("SECRET_KEY"))
    SECRET_KEY = os.getenv("SECRET_KEY") or os.urandom(24).hex()

    # Access control: one shared team password. If APP_PASSWORD is not set,
    # nobody can log in (the app fails closed rather than running unprotected).
    APP_PASSWORD = os.getenv("APP_PASSWORD")
    SESSION_LIFETIME_DAYS = int(os.getenv("SESSION_LIFETIME_DAYS", "30"))
    # Set to "true" when served over HTTPS so the login cookie is never sent over plain HTTP
    SESSION_COOKIE_SECURE = os.getenv("SESSION_COOKIE_SECURE", "false").lower() == "true"
    UPLOAD_FOLDER = _data_root / "uploads"
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB max file size

    # ==================== Batch Processing Settings ====================
    MAX_CONCURRENT_REQUESTS = 5  # Maximum concurrent API requests
    BATCH_CHECKPOINT_INTERVAL = 5  # Save checkpoint every N items

    # ==================== CSV Column Names ====================
    CSV_COLUMNS = {
        "required": ["script_text", "target_duration", "output_filename"],
        "optional": [
            "voice_id",
            "voice_name",
            "stability",
            "similarity_boost",
            "style",
            "speed",
            "notes"
        ]
    }

    @classmethod
    def validate(cls) -> tuple[bool, list[str]]:
        """
        Validate configuration settings.

        Returns:
            Tuple of (is_valid, error_messages)
        """
        errors = []

        # Check API key
        if not cls.ELEVENLABS_API_KEY:
            errors.append("ELEVENLABS_API_KEY is not set in .env file")

        # Check directories
        if not OUTPUT_DIR.exists():
            errors.append(f"Output directory does not exist: {OUTPUT_DIR}")

        if not LOGS_DIR.exists():
            errors.append(f"Logs directory does not exist: {LOGS_DIR}")

        # Check thresholds
        if cls.DURATION_TOLERANCE <= 0:
            errors.append("DURATION_TOLERANCE must be positive")

        if not (0 < cls.SPEED_MIN < cls.SPEED_MAX < 2.0):
            errors.append("Invalid speed range (SPEED_MIN, SPEED_MAX)")

        if not (0 <= cls.MAX_CLIPPING_PERCENTAGE <= 100):
            errors.append("MAX_CLIPPING_PERCENTAGE must be between 0 and 100")

        if not (0 <= cls.MAX_SILENCE_RATIO <= 1.0):
            errors.append("MAX_SILENCE_RATIO must be between 0 and 1")

        if cls.MAX_RETRIES < 1:
            errors.append("MAX_RETRIES must be at least 1")

        return len(errors) == 0, errors

    @classmethod
    def get_summary(cls) -> str:
        """
        Get a human-readable summary of key configuration settings.

        Returns:
            String summary of configuration
        """
        return f"""
Configuration Summary:
=====================
Model: {cls.ELEVENLABS_DEFAULT_MODEL}
Duration Tolerance: ±{cls.DURATION_TOLERANCE}s
Speed Range: {cls.SPEED_MIN}x - {cls.SPEED_MAX}x
Max Retries: {cls.MAX_RETRIES}

Quality Thresholds:
  - Max Clipping: {cls.MAX_CLIPPING_PERCENTAGE}%
  - Max Silence: {cls.MAX_SILENCE_RATIO * 100}%

Output Directory: {OUTPUT_DIR}
Log Level: {cls.LOG_LEVEL}
        """.strip()


# Create a singleton instance
config = Config()
