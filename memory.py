"""All app-side Geniffy calls. Spaces are isolated by authenticated user and device."""
from functools import lru_cache
from uuid import UUID


class LearningIncomplete(RuntimeError):
    """The source was saved but has not been successfully learned."""

    def __init__(self, source):
        self.source_id = source.id
        self.status = source.status
        super().__init__(f'Source {source.id}: learning status is {source.status}.')


def _uuid(value):
    return UUID(str(value)).hex


def space_name(user_id, device_id):
    return f"circuitrecall_{_uuid(user_id)}_{_uuid(device_id)}"


@lru_cache(maxsize=1)
def client():
    from geniffy import Geniffy
    return Geniffy()


def space_for(user_id, device_id):
    return client().space(space_name(user_id, device_id))


def remember(user_id, device_id, observation, wait=True, *, external_id=None):
    mem = space_for(user_id, device_id)
    options = {'external_id': external_id} if external_id else {}
    source = mem.memories.add(f"Device ID: {device_id}. User observation: {observation}", **options)
    if wait:
        source = mem.sources.wait(source.id)
        if source.status != 'learned':
            raise LearningIncomplete(source)
    return source


def recall(user_id, device_id):
    return space_for(user_id, device_id).briefing(cue=f"Resume diagnosis for device {device_id}. List observations, measurements and attempted repairs.")


def inspect(user_id, device_id):
    return space_for(user_id, device_id).export()


def forget(user_id, device_id):
    client().forget_space(space_name(user_id, device_id))
