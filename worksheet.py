"""Validate the component worksheet and save it before synchronizing memory."""
import json
import os
import database as db
import memory

FIELDS = ('component', 'specification', 'reading', 'condition', 'notes')
CONDITIONS = ('Not tested', 'Working', 'Suspected issue', 'Faulty')


def blank_rows(count=5):
    return [dict(component='', specification='', reading='', condition='Not tested', notes='') for _ in range(count)]


def normalize(rows):
    cleaned = []
    for raw in rows:
        row = {key: str(raw.get(key) or '').strip() for key in FIELDS}
        row['condition'] = row['condition'] or 'Not tested'
        if not any(row[k] for k in FIELDS if k != 'condition') and row['condition'] == 'Not tested':
            continue
        if not row['component']:
            raise ValueError('Give each filled row a component or item name.')
        if row['condition'] not in CONDITIONS:
            raise ValueError('Choose a condition from the list.')
        if any(len(value) > 4000 for value in row.values()):
            raise ValueError('Keep each cell under 4,000 characters.')
        cleaned.append(row)
    if len(cleaned) > 100:
        raise ValueError('Use at most 100 components per device in this demo.')
    return cleaned


def save(user_id, device_id, rows, notes):
    rows = normalize(rows)
    notes = notes.strip()
    if len(notes) > 10000:
        raise ValueError('Keep additional notes under 10,000 characters.')
    revision = db.save_worksheet(user_id, device_id, rows, notes)
    sheet = db.worksheet(user_id, device_id)
    if sheet['synced_revision'] == revision:
        return 'success', 'Saved. Memory is up to date.'
    if not os.getenv('GENIFFY_API_KEY'):
        return 'info', 'Saved on this computer. Memory sync will be available after setup.'
    payload = json.dumps({'components': rows, 'additional_notes': notes}, ensure_ascii=False)
    try:
        memory.remember(user_id, device_id,
                        f'Current component worksheet, revision {revision}. Conditions are user-reported. {payload}',
                        external_id=f'worksheet_{device_id}')
    except memory.LearningIncomplete:
        return 'warning', 'Saved on this computer and sent to memory. Learning is not complete yet; Save can safely retry.'
    except Exception:
        return 'warning', 'Saved on this computer. Memory sync failed; use Save to retry when connected.'
    db.mark_synced(user_id, device_id, revision)
    return 'success', 'Saved. Memory is up to date.'
