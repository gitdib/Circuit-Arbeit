"""CircuitRecall: devices in the sidebar, one component worksheet per device."""
import copy
import html
import sqlite3
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv
import database as db
import diagnostics
import memory
import worksheet

load_dotenv(Path(__file__).with_name('.env'))
st.set_page_config(page_title='CircuitRecall', page_icon=':material/memory:', layout='wide')
st.html(f'<style>{Path(__file__).with_name("style.css").read_text()}</style>')


def sign_in():
    left, center, right = st.columns([1, 1.3, 1])
    with center:
        st.markdown('<div class="eyebrow">Your repair workspace</div>', unsafe_allow_html=True)
        st.title('CircuitRecall')
        st.write('Pick up exactly where you left off.')
        tab1, tab2 = st.tabs(['Sign in', 'Create account'])
        with tab1, st.form('login'):
            name = st.text_input('Username')
            password = st.text_input('Password', type='password')
            if st.form_submit_button('Sign in', type='primary', width='stretch'):
                user_id = db.authenticate(name, password)
                if user_id:
                    st.session_state.user_id = user_id
                    st.rerun()
                st.error('Invalid username or password.')
        with tab2, st.form('register'):
            name = st.text_input('New username')
            password = st.text_input('New password (10+ characters)', type='password')
            if st.form_submit_button('Create account', width='stretch'):
                try:
                    db.register(name, password)
                    st.success('Account created. You can now sign in.')
                except (ValueError, sqlite3.IntegrityError):
                    st.error('Use a unique username and a password of at least 10 characters.')
        st.caption('Local demo · use fictional, low-voltage examples.')


def reset_editor():
    st.session_state.pop('editing_device', None)
    st.session_state['editor_generation'] = st.session_state.get('editor_generation', 0) + 1


def switch_device(device_id):
    st.session_state.selected_device = device_id


def reading_table(rows):
    labels = ['No.', 'Component', 'Specification', 'Measured reading', 'Condition', 'Notes']
    header = ''.join(f'<th>{label}</th>' for label in labels)
    body = ''
    for number, row in enumerate(rows, 1):
        cells = [str(number)] + [str(row.get(field) or '') for field in worksheet.FIELDS]
        body += '<tr>' + ''.join(f'<td>{html.escape(cell)}</td>' for cell in cells) + '</tr>'
    st.html(f'<div class="sheet-reading"><table><thead><tr>{header}</tr></thead><tbody>{body}</tbody></table></div>')


if 'user_id' not in st.session_state:
    sign_in()
    st.stop()

uid = st.session_state.user_id
drafts = st.session_state.setdefault('drafts', {})
with st.sidebar:
    st.markdown('<div class="brand"><span class="brand-mark">◈</span>CircuitRecall</div>', unsafe_allow_html=True)
    with st.expander('＋ New device', expanded=not db.devices(uid)):
        with st.form('device', clear_on_submit=True):
            new_name = st.text_input('Device name', placeholder='e.g. Aquarium light')
            if st.form_submit_button('Create device', width='stretch'):
                try:
                    st.session_state.selected_device = db.add_device(uid, new_name)
                    st.rerun()
                except ValueError as e:
                    st.error(str(e))
    devices = db.devices(uid)
    selected = st.session_state.get('selected_device')
    if selected not in {device[0] for device in devices} and devices:
        selected = devices[0][0]
        st.session_state.selected_device = selected
    for section, pinned in [('PINNED', True), ('DEVICES', False)]:
        group = [device for device in devices if bool(device[3]) == pinned]
        if group:
            st.caption(section)
            for device_id, device_name, _, _ in group:
                st.button(device_name, key=f'device_{device_id}', width='stretch',
                          type='primary' if device_id == selected else 'secondary',
                          on_click=switch_device, args=(device_id,))
    st.divider()
    st.caption('One workspace. Every detail remembered.')
    if st.button('Sign out', width='stretch'):
        st.session_state.clear()
        st.rerun()

if not devices:
    st.markdown('<div class="eyebrow">Workspace / getting started</div>', unsafe_allow_html=True)
    st.title('A place for every repair.')
    st.write('Create a device in the sidebar, then list its components, measurements and observations.')
    st.info('Your table will include component specifications, measured readings, condition and notes.')
    st.stop()

did, name, status, pinned = next(device for device in devices if device[0] == selected)
sheet = db.worksheet(uid, did)
draft = drafts.setdefault(did, {'rows': copy.deepcopy(sheet['rows'] or worksheet.blank_rows()), 'notes': sheet['notes']})
st.markdown('<div class="eyebrow">Workspace / devices</div>', unsafe_allow_html=True)
title_col, pin_col, status_col = st.columns([6, 1.5, 1.7], vertical_alignment='center')
with title_col:
    st.title(name, anchor=False)
with pin_col:
    if st.button('Unpin device' if pinned else 'Pin device', width='stretch'):
        db.set_pinned(uid, did, not pinned)
        st.rerun()
with status_col:
    if st.button('Reopen repair' if status == 'Resolved' else 'Mark resolved', width='stretch'):
        db.set_status(uid, did, 'Unresolved' if status == 'Resolved' else 'Resolved')
        st.rerun()
st.caption(f'{"Resolved" if status == "Resolved" else "In progress"} · Component worksheet')

stats = st.columns(4)

worksheet_tab, diagnosis_tab, memory_tab = st.tabs(['Components', 'Diagnosis', 'Saved memory'])
with worksheet_tab:
    st.subheader('Component worksheet', anchor=False)
    st.caption('Click a cell to edit. Add rows with + at the bottom; select a row to remove it. Save to keep your changes.')
    if st.session_state.get('editing_device') != did:
        st.session_state.editing_device = did
        st.session_state.editor_base = [dict(No=i, **row) for i, row in enumerate(draft['rows'], 1)]
        st.session_state['editor_generation'] = st.session_state.get('editor_generation', 0) + 1
    generation = st.session_state.editor_generation
    edited = st.data_editor(
        st.session_state.editor_base,
        key=f'components_{did}_{generation}', num_rows='dynamic', hide_index=True,
        width='stretch', row_height=44, height='auto', disabled=['No'],
        column_order=('No', *worksheet.FIELDS),
        alt='Editable component worksheet',
        column_config={
            'No': st.column_config.NumberColumn('No.', width=55, help='Rows are numbered on save.'),
            'component': st.column_config.TextColumn('Component', width=140),
            'specification': st.column_config.TextColumn('Specification', width=160),
            'reading': st.column_config.TextColumn('Measured reading', width=145),
            'condition': st.column_config.SelectboxColumn('Condition', options=worksheet.CONDITIONS, default='Not tested', width=140),
            'notes': st.column_config.TextColumn('Notes', width=190),
        },
    )
    draft['rows'] = [{field: row.get(field) for field in worksheet.FIELDS} for row in edited]
    filled = [row for row in draft['rows'] if str(row.get('component') or '').strip()]
    for col, label, value in zip(stats, ['Components', 'Faulty', 'Needs checking', 'Working'],
                               [len(filled), sum(r.get('condition') == 'Faulty' for r in filled),
                                sum(r.get('condition') in ('Not tested', 'Suspected issue', None, '') for r in filled),
                                sum(r.get('condition') == 'Working' for r in filled)]):
        col.metric(label, value)
    draft['notes'] = st.text_area('Additional notes', value=draft['notes'], key=f'notes_{did}_{generation}', height=100,
                                 placeholder='Anything beyond a reading: discolouration near a component, a loose connection, or an attempted repair…')
    save_col, hint_col = st.columns([1, 6], vertical_alignment='center')
    with save_col:
        if st.button('Save', type='primary', width='stretch'):
            try:
                with st.spinner('Saving…'):
                    level, message = worksheet.save(uid, did, draft['rows'], draft['notes'])
                saved = db.worksheet(uid, did)
                drafts[did] = {'rows': saved['rows'] or worksheet.blank_rows(), 'notes': saved['notes']}
                st.session_state[f'notice_{did}'] = (level, message)
                st.session_state.pop(f'diagnosis_{did}', None)
                st.session_state.pop(f'inspection_{did}', None)
                reset_editor()
                st.rerun()
            except ValueError as e:
                st.error(str(e))
    with hint_col:
        try:
            dirty = worksheet.normalize(draft['rows']) != sheet['rows'] or draft['notes'].strip() != sheet['notes']
        except ValueError:
            dirty = True
        if dirty:
            st.caption('Unsaved changes · drafts stay here while you switch devices.')
        elif sheet['revision']:
            st.caption('Saved · memory up to date' if sheet['revision'] == sheet['synced_revision'] else 'Saved locally · memory sync pending')
        else:
            st.caption('Ready for your first entry.')
    if f'notice_{did}' in st.session_state:
        level, message = st.session_state[f'notice_{did}']
        getattr(st, level)(message)
    with st.expander('Read full specifications & notes'):
        st.caption('A wrapped view for longer text. Use the worksheet above to edit.')
        reading_table(draft['rows'])

with diagnosis_tab:
    st.subheader('Continue the investigation', anchor=False)
    st.write('Review what you already know, then choose the next step.')
    enabled = st.toggle('Include saved history', value=True, key=f'use_memory_{did}',
                        help='Turn off to compare the same device without its previous observations.')
    if sheet['revision'] != sheet['synced_revision']:
        st.caption('Recent worksheet changes are saved locally. Sync them with Save before relying on a complete history.')
    if st.button('Suggest next step', type='primary'):
        st.session_state.pop(f'diagnosis_{did}', None)
        try:
            with st.spinner('Reviewing the device…'):
                briefing = memory.recall(uid, did) if enabled else ''
                advice = diagnostics.advise(name, briefing)
                st.session_state[f'diagnosis_{did}'] = (enabled, briefing, advice)
        except Exception:
            st.error('Could not prepare a next step. Check the connection and service setup, then try again.')
    result = st.session_state.get(f'diagnosis_{did}')
    if result and result[0] == enabled:
        with st.container(border=True):
            st.markdown('**What we know**' if enabled else '**Without saved history**')
            st.text(result[1] or ('No learned history returned yet.' if enabled else 'No previous observations were supplied.'))
        with st.container(border=True):
            st.markdown('**Suggested next step**')
            st.write(result[2])
    st.caption('Suggestions are not measurements. Record only observations you actually make. Demo: fictional, low-voltage circuits only.')

with memory_tab:
    st.subheader('What this device remembers', anchor=False)
    st.write('Review the saved context used when you return to a repair.')
    if st.button('Refresh memory'):
        try:
            with st.spinner('Loading saved memory…'):
                st.session_state[f'inspection_{did}'] = (memory.recall(uid, did), memory.inspect(uid, did))
        except Exception:
            st.error('Could not load saved memory. Check the connection and service setup.')
    if f'inspection_{did}' in st.session_state:
        briefing, exported = st.session_state[f'inspection_{did}']
        st.text(briefing or 'No learned history yet.')
        with st.expander('View complete record'):
            st.json(exported)
    with st.expander('Erase device history'):
        st.write('Permanently erase the component worksheet, notes and cloud memory for this device. The device name stays in your sidebar.')
        confirmed = st.checkbox('Erase all history for this device', key=f'confirm_forget_{did}')
        if st.button('Erase history', disabled=not confirmed):
            try:
                memory.forget(uid, did)
                db.clear_worksheet(uid, did)
                drafts.pop(did, None)
                for prefix in ('diagnosis_', 'inspection_', 'notice_'):
                    st.session_state.pop(f'{prefix}{did}', None)
                reset_editor()
                st.session_state[f'notice_{did}'] = ('success', 'Device history erased.')
                st.rerun()
            except Exception:
                st.error('Could not finish erasing cloud memory. Your local worksheet has been kept; try again when connected.')
