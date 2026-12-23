from typing import Annotated

from fastapi import Depends, FastAPI, Request, Response
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.services import Conflict, NotFound, WorkoutService
from app.schemas import (
    Participant, ParticipantCreate, Registration, RegistrationCreate,
    Workout, WorkoutCreate, WorkoutUpdate,
)

app = FastAPI(title="Спортивные тренировки", description="REST API с PostgreSQL.")


def get_service(session: Annotated[AsyncSession, Depends(get_session)]):
    return WorkoutService(session)


Service = Annotated[WorkoutService, Depends(get_service)]


@app.exception_handler(NotFound)
async def not_found_handler(request: Request, exc: NotFound):
    return JSONResponse(status_code=404, content={"detail": str(exc)})


@app.exception_handler(Conflict)
async def conflict_handler(request: Request, exc: Conflict):
    return JSONResponse(status_code=409, content={"detail": str(exc)})


@app.get("/participants", response_model=list[Participant], tags=["Участники"])
async def list_participants(service: Service):
    return await service.list_participants()


@app.post("/participants", response_model=Participant, status_code=201, tags=["Участники"])
async def create_participant(service: Service, payload: ParticipantCreate):
    return await service.create_participant(payload)


@app.get("/participants/{id}", response_model=Participant, tags=["Участники"])
async def get_participant(service: Service, id: int):
    return await service.get_participant(id)


@app.get("/workouts", response_model=list[Workout], tags=["Тренировки"])
async def list_workouts(service: Service):
    return await service.list_workouts()


@app.post("/workouts", response_model=Workout, status_code=201, tags=["Тренировки"])
async def create_workout(service: Service, payload: WorkoutCreate):
    return await service.create_workout(payload)


@app.get("/workouts/{id}", response_model=Workout, tags=["Тренировки"])
async def get_workout(service: Service, id: int):
    return await service.get_workout(id)


@app.patch("/workouts/{id}", response_model=Workout, tags=["Тренировки"])
async def update_workout(service: Service, id: int, payload: WorkoutUpdate):
    return await service.update_workout(id, payload)


@app.get("/registrations", response_model=list[Registration], tags=["Записи"])
async def list_registrations(service: Service, participant_id: int | None = None, workout_id: int | None = None):
    return await service.list_registrations(participant_id, workout_id)


@app.post("/registrations", response_model=Registration, status_code=201, tags=["Записи"])
async def create_registration(service: Service, payload: RegistrationCreate):
    return await service.create_registration(payload)


@app.delete("/registrations/{id}", status_code=204, tags=["Записи"])
async def delete_registration(service: Service, id: int):
    await service.delete_registration(id)
    return Response(status_code=204)
