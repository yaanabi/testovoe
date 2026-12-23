from unittest.mock import AsyncMock, MagicMock
from datetime import datetime, timezone

import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from app import models, schemas
from app.services import WorkoutService, Conflict, NotFound

pytestmark = pytest.mark.asyncio


@pytest.fixture
def session():
    session = MagicMock(spec=AsyncSession)
    session.scalars.return_value = MagicMock()
    return session


@pytest.fixture
def service(session):
    return WorkoutService(session)


@pytest.fixture
def workout():
    return models.Workout(id=1, title='Yoga', trainer_name='Coach', starts_at=datetime.now(timezone.utc), duration_minutes=60, capacity=2)


async def test_list_participants(service, session):
    session.scalars.return_value.all.return_value = [models.Participant(id=1)]
    assert (await service.list_participants())[0].id == 1


async def test_create_participant(service, session):
    result = await service.create_participant(schemas.ParticipantCreate(name='Anna', email='anna@example.com'))
    assert result.email == 'anna@example.com'
    session.add.assert_called_once_with(result)
    session.commit.assert_awaited_once()


async def test_get_participant(service, session):
    session.get.return_value = models.Participant(id=1)
    assert (await service.get_participant(1)).id == 1


async def test_list_workouts(service, session, workout):
    session.scalars.return_value.all.return_value = [workout]
    assert await service.list_workouts() == [workout]


async def test_create_workout(service, session, workout):
    payload = schemas.WorkoutCreate.model_validate(workout)
    result = await service.create_workout(payload)
    assert result.capacity == 2
    session.add.assert_called_once_with(result)
    session.commit.assert_awaited_once()


async def test_get_workout(service, session, workout):
    session.get.return_value = workout
    assert await service.get_workout(1) is workout


async def test_update_workout(service, session, workout):
    session.get.return_value = workout
    session.scalar.return_value = 1
    assert (await service.update_workout(1, schemas.WorkoutUpdate(capacity=3))).capacity == 3
    session.get.assert_awaited_once_with(models.Workout, 1, with_for_update=True)


async def test_list_registrations(service, session):
    session.scalars.return_value.all.return_value = [models.Registration(id=1)]
    assert (await service.list_registrations(1, 2))[0].id == 1
    query = session.scalars.call_args.args[0]
    assert len(query.whereclause.clauses) == 2


async def test_create_registration(service, session, workout):
    session.get.side_effect = [workout, models.Participant(id=1)]
    session.scalar.side_effect = [None, 1]
    result = await service.create_registration(schemas.RegistrationCreate(participant_id=1, workout_id=1))
    assert result.workout_id == 1
    session.add.assert_called_once_with(result)


async def test_delete_registration(service, session):
    registration = models.Registration(id=1)
    session.get.return_value = registration
    await service.delete_registration(1)
    session.delete.assert_awaited_once_with(registration)


@pytest.mark.parametrize('existing,count', [(1, 0), (None, 2)])
async def test_registration_conflict(service, session, workout, existing, count):
    session.get.side_effect = [workout, models.Participant(id=1)]
    session.scalar.side_effect = [existing, count]
    with pytest.raises(Conflict):
        await service.create_registration(schemas.RegistrationCreate(participant_id=1, workout_id=1))
    session.add.assert_not_called()


async def test_missing_participant(service, session):
    session.get.return_value = None
    with pytest.raises(NotFound):
        await service.get_participant(1)


async def test_capacity_conflict(service, session, workout):
    session.get.return_value = workout
    session.scalar.return_value = 2
    with pytest.raises(Conflict):
        await service.update_workout(1, schemas.WorkoutUpdate(capacity=1))
    assert workout.capacity == 2
