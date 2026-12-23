from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app import models, schemas


class NotFound(Exception):
    pass


class Conflict(Exception):
    pass


class WorkoutService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def list_participants(self):
        return list((await self.session.scalars(select(models.Participant).order_by(models.Participant.id))).all())

    async def create_participant(self, payload: schemas.ParticipantCreate):
        participant = models.Participant(**payload.model_dump())
        self.session.add(participant)
        try:
            await self.session.commit()
        except IntegrityError as exc:
            await self.session.rollback()
            if getattr(exc.orig, 'sqlstate', None) == '23505':
                raise Conflict('Email уже зарегистрирован') from exc
            raise
        return participant

    async def get_participant(self, id: int):
        participant = await self.session.get(models.Participant, id)
        if participant is None:
            raise NotFound('Участник не найден')
        return participant

    async def list_workouts(self):
        return list((await self.session.scalars(select(models.Workout).order_by(models.Workout.id))).all())

    async def create_workout(self, payload: schemas.WorkoutCreate):
        workout = models.Workout(**payload.model_dump())
        self.session.add(workout)
        await self.session.commit()
        return workout

    async def get_workout(self, id: int, *, lock: bool = False):
        workout = await self.session.get(models.Workout, id, with_for_update=lock)
        if workout is None:
            raise NotFound('Тренировка не найдена')
        return workout

    async def registration_count(self, workout_id: int):
        return await self.session.scalar(select(func.count()).select_from(models.Registration).where(models.Registration.workout_id == workout_id))

    async def update_workout(self, id: int, payload: schemas.WorkoutUpdate):
        async with self.session.begin():
            workout = await self.get_workout(id, lock=True)
            changes = payload.model_dump(exclude_unset=True)
            if 'capacity' in changes and changes['capacity'] < await self.registration_count(id):
                raise Conflict('Вместимость меньше количества записанных участников')
            for field, value in changes.items():
                setattr(workout, field, value)
        return workout

    async def list_registrations(self, participant_id=None, workout_id=None):
        query = select(models.Registration).order_by(models.Registration.id)
        if participant_id is not None:
            query = query.where(models.Registration.participant_id == participant_id)
        if workout_id is not None:
            query = query.where(models.Registration.workout_id == workout_id)
        return list((await self.session.scalars(query)).all())

    async def create_registration(self, payload: schemas.RegistrationCreate):
        async with self.session.begin():
            workout = await self.get_workout(payload.workout_id, lock=True)
            await self.get_participant(payload.participant_id)
            existing = await self.session.scalar(select(models.Registration.id).where(models.Registration.participant_id == payload.participant_id, models.Registration.workout_id == payload.workout_id))
            if existing is not None:
                raise Conflict('Участник уже записан на тренировку')
            if await self.registration_count(workout.id) >= workout.capacity:
                raise Conflict('Нет свободных мест')
            registration = models.Registration(**payload.model_dump())
            self.session.add(registration)
        return registration

    async def delete_registration(self, id: int):
        async with self.session.begin():
            registration = await self.session.get(models.Registration, id, with_for_update=True)
            if registration is None:
                raise NotFound('Запись не найдена')
            await self.session.delete(registration)
