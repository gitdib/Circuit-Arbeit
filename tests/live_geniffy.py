"""Explicit opt-in live test: creates and finally erases a random test space."""
import uuid
import sys
import os
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from dotenv import load_dotenv
import memory

load_dotenv()
if not os.getenv('GENIFFY_API_KEY'):
    sys.exit('Set GENIFFY_API_KEY in the local .env file first. No requests were sent.')
user, device = str(uuid.uuid4()), str(uuid.uuid4())
marker = 'The fictional LED supply measured 5.02 volts and the LED replacement did not fix it.'
try:
    memory.remember(user, device, marker)
    # Rebuild the SDK client to verify retrieval does not depend on a Python cache.
    memory.client().close()
    memory.client.cache_clear()
    result = memory.recall(user, device)
    print('Briefing:', result)
    assert '5.02' in result, 'Measurement not found in briefing; inspect learning status and retry.'
    print('Live save, wait and recall passed.')
finally:
    try:
        memory.forget(user, device)
        print('Test space erased.')
    except Exception:
        print('CLEANUP FAILED. Erase this test space in Geniffy:', memory.space_name(user, device))
        raise
