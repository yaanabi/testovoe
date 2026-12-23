import pytest

pytestmark = pytest.mark.asyncio
PARTICIPANT = {'name': 'Anna', 'email': 'anna@example.com'}
WORKOUT = {'title': 'Yoga', 'trainer_name': 'Coach', 'starts_at': '2027-01-22T18:00:00+05:00', 'duration_minutes': 60, 'capacity': 2}


async def create(client, path, payload):
    response = await client.post(path, json=payload)
    assert response.status_code == 201, response.text
    return response.json()


async def registration(client):
    p = await create(client, '/participants', PARTICIPANT)
    w = await create(client, '/workouts', WORKOUT)
    return await create(client, '/registrations', {'participant_id': p['id'], 'workout_id': w['id']})


async def test_list_participants(client):
    p = await create(client, '/participants', PARTICIPANT)
    response = await client.get('/participants')
    assert response.status_code == 200 and response.json() == [p]


async def test_create_participant(client):
    p = await create(client, '/participants', PARTICIPANT)
    assert p['email'] == PARTICIPANT['email']
    assert (await client.post('/participants', json=PARTICIPANT)).status_code == 409


async def test_get_participant(client):
    p = await create(client, '/participants', PARTICIPANT)
    assert (await client.get(f"/participants/{p['id']}")).json() == p
    assert (await client.get('/participants/999')).status_code == 404


async def test_list_workouts(client):
    w = await create(client, '/workouts', WORKOUT)
    response = await client.get('/workouts')
    assert response.status_code == 200 and response.json() == [w]


async def test_create_workout(client):
    w = await create(client, '/workouts', WORKOUT)
    assert w['capacity'] == 2


async def test_get_workout(client):
    w = await create(client, '/workouts', WORKOUT)
    assert (await client.get(f"/workouts/{w['id']}")).json() == w


async def test_update_workout(client):
    w = await create(client, '/workouts', WORKOUT)
    response = await client.patch(f"/workouts/{w['id']}", json={'capacity': 5})
    assert response.status_code == 200 and response.json()['capacity'] == 5


async def test_list_registrations(client):
    r = await registration(client)
    response = await client.get('/registrations', params={'participant_id': r['participant_id'], 'workout_id': r['workout_id']})
    assert response.status_code == 200 and response.json() == [r]


async def test_create_registration(client):
    r = await registration(client)
    response = await client.post('/registrations', json={'participant_id': r['participant_id'], 'workout_id': r['workout_id']})
    assert response.status_code == 409


async def test_delete_registration(client):
    r = await registration(client)
    response = await client.delete(f"/registrations/{r['id']}")
    assert response.status_code == 204 and not response.content
    assert (await client.get('/registrations')).json() == []
