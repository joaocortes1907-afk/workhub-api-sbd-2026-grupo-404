from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.models import Reserva, Sala, SituacaoSala, StatusReserva, Unidade
from app.schemas import ReservaOut, SalaCreate, SalaOut, SalaPatch, mysql_datetime, patch_values


router = APIRouter(prefix="/salas", tags=["Salas"])


@router.post("", response_model=SalaOut, status_code=status.HTTP_201_CREATED)
async def criar_sala(payload: SalaCreate, session: AsyncSession = Depends(get_session)):
    if not await session.get(Unidade, payload.unidade_id):
        raise HTTPException(404, "Unidade não encontrada")
    sala = Sala(**payload.model_dump())
    session.add(sala)
    await session.commit()
    await session.refresh(sala)
    return sala


@router.get("", response_model=list[SalaOut])
async def listar_salas(session: AsyncSession = Depends(get_session)):
    return (await session.scalars(select(Sala).order_by(Sala.id))).all()


@router.get("/disponiveis", response_model=list[SalaOut])
async def listar_salas_disponiveis(
    inicio: datetime,
    fim: datetime,
    capacidade: int | None = Query(default=None, gt=0),
    session: AsyncSession = Depends(get_session),
):
    inicio = mysql_datetime(inicio)
    fim = mysql_datetime(fim)
    if fim <= inicio:
        raise HTTPException(400, "fim deve ser posterior a inicio")
    conflito = (
        select(Reserva.id)
        .where(
            Reserva.sala_id == Sala.id,
            Reserva.status.in_([StatusReserva.AGENDADA, StatusReserva.REALIZADA]),
            Reserva.data_inicio < fim,
            Reserva.data_fim > inicio,
        )
        .exists()
    )
    query = (
        select(Sala)
        .join(Unidade, Unidade.id == Sala.unidade_id)
        .where(
            Unidade.ativo.is_(True),
            Sala.situacao == SituacaoSala.DISPONIVEL,
            ~conflito,
        )
    )
    if capacidade is not None:
        query = query.where(Sala.capacidade_maxima >= capacidade)
    return (await session.scalars(query.order_by(Sala.id))).all()


@router.get("/{sala_id}/reservas", response_model=list[ReservaOut])
async def listar_reservas_da_sala(
    sala_id: int,
    inicio: datetime | None = None,
    fim: datetime | None = None,
    session: AsyncSession = Depends(get_session),
):
    if not await session.get(Sala, sala_id):
        raise HTTPException(404, "Sala não encontrada")
    if (inicio is None) != (fim is None):
        raise HTTPException(400, "Informe inicio e fim juntos")
    query = select(Reserva).where(Reserva.sala_id == sala_id)
    if inicio is not None and fim is not None:
        inicio = mysql_datetime(inicio)
        fim = mysql_datetime(fim)
        if fim <= inicio:
            raise HTTPException(400, "fim deve ser posterior a inicio")
        query = query.where(Reserva.data_inicio < fim, Reserva.data_fim > inicio)
    return (await session.scalars(query.order_by(Reserva.data_inicio))).all()


@router.get("/{sala_id}", response_model=SalaOut)
async def obter_sala(sala_id: int, session: AsyncSession = Depends(get_session)):
    sala = await session.get(Sala, sala_id)
    if not sala:
        raise HTTPException(404, "Sala não encontrada")
    return sala


@router.patch("/{sala_id}", response_model=SalaOut)
async def atualizar_sala(sala_id: int, payload: SalaPatch, session: AsyncSession = Depends(get_session)):
    sala = await session.get(Sala, sala_id)
    if not sala:
        raise HTTPException(404, "Sala não encontrada")
    updates = patch_values(payload)
    if "unidade_id" in updates and not await session.get(Unidade, updates["unidade_id"]):
        raise HTTPException(404, "Unidade não encontrada")
    capacity = updates.get("capacidade_maxima", sala.capacidade_maxima)
    if capacity < sala.capacidade_maxima:
        too_large = await session.scalar(
            select(Reserva.id).where(
                Reserva.sala_id == sala_id,
                Reserva.status.in_([StatusReserva.AGENDADA, StatusReserva.REALIZADA]),
                Reserva.qtd_participantes > capacity,
            ).limit(1)
        )
        if too_large:
            raise HTTPException(409, "A nova capacidade é menor que uma reserva ativa existente")
    for field, value in updates.items():
        setattr(sala, field, value)
    await session.commit()
    await session.refresh(sala)
    return sala


@router.delete("/{sala_id}", status_code=status.HTTP_204_NO_CONTENT)
async def excluir_sala(sala_id: int, session: AsyncSession = Depends(get_session)):
    sala = await session.get(Sala, sala_id)
    if not sala:
        raise HTTPException(404, "Sala não encontrada")
    has_reservations = await session.scalar(select(Reserva.id).where(Reserva.sala_id == sala_id).limit(1))
    if has_reservations:
        raise HTTPException(409, "Não é possível excluir sala que possui reservas")
    await session.delete(sala)
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)