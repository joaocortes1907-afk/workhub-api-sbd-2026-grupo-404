from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.models import Reserva, Sala, StatusReserva, Unidade
from app.schemas import mysql_datetime


router = APIRouter(prefix="/relatorios", tags=["Relatórios"])


@router.get("/utilizacao-salas")
async def relatorio_utilizacao_salas(
    inicio: datetime,
    fim: datetime,
    session: AsyncSession = Depends(get_session),
):
    inicio = mysql_datetime(inicio)
    fim = mysql_datetime(fim)
    if fim <= inicio:
        raise HTTPException(400, "fim deve ser posterior a inicio")
    query = (
        select(
            Sala.id,
            Sala.nome,
            Unidade.nome.label("unidade"),
            func.count(Reserva.id).label("total_reservas_realizadas"),
        )
        .join(Unidade, Unidade.id == Sala.unidade_id)
        .outerjoin(
            Reserva,
            and_(
                Reserva.sala_id == Sala.id,
                Reserva.status == StatusReserva.REALIZADA,
                Reserva.data_inicio >= inicio,
                Reserva.data_fim <= fim,
            ),
        )
        .group_by(Sala.id, Sala.nome, Unidade.nome)
        .order_by(func.count(Reserva.id).desc(), Sala.id)
    )
    rows = (await session.execute(query)).mappings().all()
    return [dict(row) for row in rows]